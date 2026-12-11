#!/bin/bash
# End-to-end upgrade test: the last release, in use, upgraded to the new .deb. One throwaway
# systemd container: installs the newest GitHub release older than the .deb in dist/, sets it up
# the way a person would (two accounts, a running stand-in Bedrock server with a backup, a backup
# schedule, a changed setting), then installs the new .deb over it and checks that nothing was
# lost: the same accounts sign in, the server kept running (an upgrade never restarts game
# servers), its files still belong to the game account, its backup restores, its schedule and
# setting are kept, and the panel logged no errors while upgrading.
# The stand-in server is a bedrock_server script that sleeps, so nothing big is downloaded.
# Run from the repository root on a machine with Docker, after building the .deb:
#   docker run --rm -v "$PWD:/src:ro" -v "$PWD/dist:/out" ubuntu:24.04 bash /src/packaging/build-deb.sh
#   bash packaging/test/test-upgrade.sh      (KEEP=1 leaves the container running;
#                                            PREV_DEB=path/to/old.deb skips the download)
set -uo pipefail
export MSYS_NO_PATHCONV=1
HOST_PWD=$(pwd -W 2>/dev/null || pwd)
FAILS=0
C=rp-upgrade
IMG=${IMG:-rp-systemd:24.04}
REPO=qrussell/redstonepanel
PASS_ADMIN='upgrade-test-admin-1'      # throwaway accounts inside the test container only
PASS_USER='upgrade-test-user-1'
ok()   { echo "PASS  $1"; }
bad()  { echo "FAIL  $1"; FAILS=$((FAILS + 1)); }
dx()   { docker exec "$C" bash -c "$1"; }
check(){ local name=$1; shift; if "$@" >/dev/null 2>&1; then ok "$name"; else bad "$name"; fi; }
wait_http() { for _ in $(seq 1 90); do dx "curl -sf http://127.0.0.1:8080/api/health" >/dev/null 2>&1 && return 0; sleep 1; done; return 1; }
api()  { dx "curl -s -b /tmp/jar -H 'Origin: http://127.0.0.1:8080' -X $1 'http://127.0.0.1:8080$2' ${3:+-H 'Content-Type: application/json' -d '$3'}"; }
code() { dx "curl -s -o /dev/null -w '%{http_code}' -c /tmp/jar -H 'Content-Type: application/json' -d '{\"username\":\"$1\",\"password\":\"$2\"}' http://127.0.0.1:8080/api/auth/login"; }
PY=python3; $PY -c 'import json' 2>/dev/null || PY=python
json() { $PY -c "import json,sys; d=json.load(sys.stdin); print($1)"; }
pid()  { dx "systemctl show -p MainPID --value $SRV.service"; }

cleanup() {
    [ "${KEEP:-}" = 1 ] && { echo "Container kept: $C (docker rm -f $C)"; return; }
    docker rm -f "$C" >/dev/null 2>&1
    [ -n "${TMPD:-}" ] && rm -rf "$TMPD"
}
trap cleanup EXIT

DEB=${DEB:-$(ls dist/redstonepanel_*_all.deb 2>/dev/null | sort -V | tail -1)}
[ -n "$DEB" ] || { echo "No dist/redstonepanel_*_all.deb: build it first (see the top of this file)."; exit 1; }
NEW=$(basename "$DEB" | sed -E 's/^redstonepanel_(.+)_all\.deb$/\1/')

# --- the release before it: the newest GitHub release whose version sorts below the new one
if [ -z "${PREV_DEB:-}" ]; then
    TMPD=$(mktemp -d)
    AUTH=(); [ -n "${GITHUB_TOKEN:-}" ] && AUTH=(-H "Authorization: Bearer $GITHUB_TOKEN")
    PREV=$(curl -fsS "${AUTH[@]}" "https://api.github.com/repos/$REPO/releases?per_page=30" | NEW="$NEW" $PY -c "
import json, os, re, sys
def key(v):
    return [int(x) for x in re.findall(r'\d+', v.split('~')[0])] + [0 if '~' in v else 1]
new = os.environ['NEW']
tags = [r['tag_name'][1:] for r in json.load(sys.stdin) if not r['draft'] and not r['prerelease']
        and any(a['name'].endswith('_all.deb') for a in r['assets'])]
older = sorted((t for t in tags if key(t) < key(new)), key=key)
print(older[-1] if older else '')")
    [ -n "$PREV" ] || { echo "No GitHub release older than $NEW"; exit 1; }
    PREV_DEB="$TMPD/redstonepanel_${PREV}_all.deb"
    curl -fsSL -o "$PREV_DEB" "https://github.com/$REPO/releases/download/v$PREV/redstonepanel_${PREV}_all.deb" \
        || { echo "Couldn't download the $PREV release"; exit 1; }
fi
PREV=$(basename "$PREV_DEB" | sed -E 's/^redstonepanel_(.+)_all\.deb$/\1/')
echo "=== Upgrade test: $PREV -> $NEW"

docker build -q -t "$IMG" packaging/test >/dev/null
docker rm -f "$C" >/dev/null 2>&1
docker run -d --privileged --cgroupns=private --name "$C" -v "$HOST_PWD/dist:/dist:ro" "$IMG" >/dev/null
sleep 3
docker cp "$PREV_DEB" "$C:/tmp/prev.deb"

# --- the last release, in use
dx "apt-get update -qq && apt-get install -y -qq --no-install-recommends /tmp/prev.deb zip screen curl iproute2 >/tmp/install.log 2>&1" \
    || { echo "installing $PREV failed"; dx "tail -20 /tmp/install.log"; exit 1; }
check "$PREV installed and running" wait_http
dx "echo '$PASS_ADMIN' | redstonepanel add-user admin --role admin" >/dev/null
dx "echo '$PASS_USER' | redstonepanel add-user alex --role user" >/dev/null
[ "$(code admin "$PASS_ADMIN")" = 200 ] && ok "admin signs in on $PREV" || bad "admin sign-in on $PREV"

dx "rm -rf /tmp/srv && mkdir -p /tmp/srv/worlds/Home/db && cd /tmp/srv && printf '#!/bin/sh\nexec sleep infinity\n' > bedrock_server && chmod +x bedrock_server \
    && printf 'server-name=Kids\nserver-port=19132\nserver-portv6=19133\nlevel-name=Home\n' > server.properties \
    && printf '[]' > permissions.json && echo 'before the backup' > worlds/Home/db/marker.txt && zip -qr /tmp/srv.zip ."
SRV=$(dx "curl -s -b /tmp/jar -H 'Origin: http://127.0.0.1:8080' -F file=@/tmp/srv.zip http://127.0.0.1:8080/api/servers/import" | json "d['server']")
[ -n "$SRV" ] && ok "a stand-in Bedrock server: $SRV" || { bad "import"; exit 1; }
api POST "/api/servers/$SRV/action" '{"action":"start"}' >/dev/null
for _ in $(seq 1 30); do [ "$(dx "systemctl is-active $SRV.service")" = active ] && break; sleep 1; done
check "it runs" dx "systemctl is-active -q $SRV.service"
BACKUP=$(api POST "/api/servers/$SRV/backups" | json "d.get('file') or ''")
[ -n "$BACKUP" ] && ok "a backup: $BACKUP" || bad "backup on $PREV"
dx "echo 'after the backup' > /opt/$SRV/worlds/Home/db/marker.txt"
R=$(api PUT "/api/servers/$SRV/backups/schedule" '{"enabled":true,"frequency":"daily","time":"04:00","keep":3}')
check "a daily backup schedule" dx "systemctl is-enabled redstonepanel-backup@$SRV.timer | grep -qx enabled"
R=$(api PUT "/api/servers/$SRV/restarts" '{"enabled":true,"frequency":"weekly","time":"05:00","warn":5}')
BEFORE_PID=$(pid)
BEFORE_LOG=$(dx "wc -l < /var/log/redstonepanel/panel.log")
echo "    server pid $BEFORE_PID, panel.log at line $BEFORE_LOG"

# --- the upgrade
dx "apt-get install -y -qq /dist/$(basename "$DEB") >/tmp/upgrade.log 2>&1" && ok "apt upgrades $PREV -> $NEW" \
    || { bad "upgrade"; dx "tail -30 /tmp/upgrade.log"; exit 1; }
[ "$(dx "dpkg-query -W -f='\${Version}' redstonepanel")" = "$NEW" ] && ok "the package is now $NEW" || bad "version after upgrade"
check "the panel is running again" wait_http
check "redstonepanel status works" dx "redstonepanel status | grep -q admin"
[ "$(code alex "$PASS_USER")" = 200 ] && ok "the other account still signs in" || bad "alex sign-in after upgrade"
[ "$(code admin "$PASS_ADMIN")" = 200 ] && ok "admin still signs in (same password, no new account)" || bad "admin sign-in after upgrade"
[ "$(api GET /api/servers | json "len([s for s in d if s['name']=='$SRV'])")" = 1 ] && ok "the server is still listed" \
    || bad "server list after upgrade"
[ "$(pid)" = "$BEFORE_PID" ] && ok "the server kept running through the upgrade (same process)" \
    || bad "the server was restarted: pid $BEFORE_PID -> $(pid)"
check "its files still belong to the game account" dx "[ -z \"\$(find /opt/$SRV ! -user minecraft -print -quit)\" ]"
check "its backup schedule is still on" dx "systemctl is-enabled redstonepanel-backup@$SRV.timer | grep -qx enabled"
[ "$(api GET "/api/servers/$SRV/restarts" | json "d['schedule']['enabled']")" = True ] && ok "its restart schedule is kept" \
    || bad "restart schedule after upgrade: $(api GET "/api/servers/$SRV/restarts")"
[ "$(api GET "/api/servers/$SRV/backups" | json "len([b for b in d.get('backups', []) if (b.get('file') or b.get('name')) == '$BACKUP'])")" = 1 ] \
    && ok "its backup is still listed" || bad "backup list after upgrade"
api POST "/api/servers/$SRV/backups/$BACKUP/restore" >/dev/null
check "the old backup restores" dx "grep -qx 'before the backup' /opt/$SRV/worlds/Home/db/marker.txt"
for _ in $(seq 1 30); do [ "$(dx "systemctl is-active $SRV.service")" = active ] && break; sleep 1; done
check "the server runs after the restore" dx "systemctl is-active -q $SRV.service"
api POST "/api/servers/$SRV/action" '{"action":"stop"}' >/dev/null
for _ in $(seq 1 30); do [ "$(dx "systemctl is-active $SRV.service")" != active ] && break; sleep 1; done
check "Stop works" dx "! systemctl is-active -q $SRV.service"
api POST "/api/servers/$SRV/action" '{"action":"start"}' >/dev/null
for _ in $(seq 1 30); do [ "$(dx "systemctl is-active $SRV.service")" = active ] && break; sleep 1; done
check "Start works" dx "systemctl is-active -q $SRV.service"
check "no RedstonePanel unit failed" dx "[ -z \"\$(systemctl list-units --failed --plain --no-legend 'redstonepanel*')\" ]"
ERRS=$(dx "tail -n +$((BEFORE_LOG + 1)) /var/log/redstonepanel/panel.log | grep -E 'Traceback|\\[ERROR\\]' | head -5")
[ -z "$ERRS" ] && ok "the panel logged no errors since the upgrade" || bad "errors in panel.log: $ERRS"
check "the panel's own output has no traceback" dx "! journalctl -u redstonepanel --no-pager | grep -q Traceback"

echo
[ "$FAILS" = 0 ] && echo "=== all passed ($PREV -> $NEW)" || { echo "=== $FAILS failed"; dx "journalctl -u redstonepanel --no-pager -n 60"; }
exit "$FAILS"
