#!/bin/bash
# End-to-end test of opening hours (1.39): a server that starts and stops by itself on a weekly
# schedule. One throwaway systemd container installing the .deb from dist/. The server is a
# stand-in Bedrock server (a bedrock_server script that sleeps), so nothing is downloaded.
# The hours are set a couple of minutes ahead, so the test waits for the real timer to start and
# stop the server (about 6 minutes), then restarts the container outside and inside the hours.
# Run from the repository root on a machine with Docker, after building the .deb:
#   docker run --rm -v "$PWD:/src:ro" -v "$PWD/dist:/out" ubuntu:24.04 bash /src/packaging/build-deb.sh
#   bash packaging/test/test-hours.sh      (KEEP=1 leaves the container running)
set -uo pipefail
export MSYS_NO_PATHCONV=1
HOST_PWD=$(pwd -W 2>/dev/null || pwd)
FAILS=0
C=rp-hours
IMG=rp-systemd:24.04
PASS_ADMIN='hours-test-admin-1'        # a throwaway account inside the test container only
ok()   { echo "PASS  $1"; }
bad()  { echo "FAIL  $1"; FAILS=$((FAILS + 1)); }
dx()   { docker exec "$C" bash -c "$1"; }
check(){ local name=$1; shift; if "$@" >/dev/null 2>&1; then ok "$name"; else bad "$name"; fi; }
wait_http() { for _ in $(seq 1 90); do dx "curl -sf http://127.0.0.1:8080/api/health" >/dev/null 2>&1 && return 0; sleep 1; done; return 1; }
api()  { dx "curl -s -b /tmp/jar -X $1 'http://127.0.0.1:8080$2' ${3:+-H 'Content-Type: application/json' -d '$3'}"; }
login(){ dx "curl -s -c /tmp/jar -H 'Content-Type: application/json' -d '{\"username\":\"admin\",\"password\":\"$PASS_ADMIN\"}' http://127.0.0.1:8080/api/auth/login" >/dev/null; }
PY=python3; $PY -c 'import json' 2>/dev/null || PY=python
json() { $PY -c "import json,sys; d=json.load(sys.stdin); print($1)"; }
active() { [ "$(dx "systemctl is-active $SRV.service" 2>/dev/null)" = active ]; }
wait_state() {   # wait_state active|inactive SECONDS
    for _ in $(seq 1 "$2"); do
        if [ "$1" = active ]; then active && return 0; else active || return 0; fi
        sleep 1
    done
    return 1
}
# Hours JSON for today: open at now+$1 min, close at now+$2 min (container clock), warning $3 min
hours_json() {
    dx "python3 -c \"
import json, time
now = time.time()
def hm(m):
    t = time.localtime(now + m * 60)
    return t.tm_wday, '%02d:%02d' % (t.tm_hour, t.tm_min)
d1, start = hm($1); d2, stop = hm($2)
print(json.dumps({'enabled': True, 'rows': [{'days': [d1], 'start': start, 'stop': stop}], 'warn': $3,
                  'show': True, 'backup': ${4:-False}}))
\""
}

cleanup() {
    [ "${KEEP:-}" = 1 ] && { echo "Container kept: $C (docker rm -f $C)"; return; }
    docker rm -f "$C" >/dev/null 2>&1
}
trap cleanup EXIT

DEB=${DEB:-$(ls dist/redstonepanel_*_all.deb 2>/dev/null | sort -V | tail -1)}
[ -n "$DEB" ] || { echo "No dist/redstonepanel_*_all.deb: build it first (see the top of this file)."; exit 1; }
echo "=== Opening hours test with $(basename "$DEB")"
docker build -q -t "$IMG" packaging/test >/dev/null
docker rm -f "$C" >/dev/null 2>&1
docker run -d --privileged --cgroupns=private --name "$C" -v "$HOST_PWD/dist:/dist:ro" "$IMG" >/dev/null
sleep 3
dx "apt-get update -qq && DEBIAN_FRONTEND=noninteractive apt-get install -y -qq --no-install-recommends /dist/$(basename "$DEB") zip screen curl iproute2 >/tmp/install.log 2>&1" \
    || { echo "install failed"; dx "tail -20 /tmp/install.log"; exit 1; }
check "panel installed and running" wait_http
dx "echo '$PASS_ADMIN' | redstonepanel add-user admin --role admin" >/dev/null
login

# --- a stand-in Bedrock server
dx "rm -rf /tmp/srv && mkdir -p /tmp/srv/worlds/Home/db && cd /tmp/srv && printf '#!/bin/sh\nexec sleep infinity\n' > bedrock_server && chmod +x bedrock_server \
    && printf 'server-name=Kids\nserver-port=19132\nserver-portv6=19133\nlevel-name=Home\n' > server.properties \
    && printf '[]' > permissions.json && zip -qr /tmp/srv.zip ."
SRV=$(dx "curl -s -b /tmp/jar -F file=@/tmp/srv.zip http://127.0.0.1:8080/api/servers/import" | json "d['server']")
[ -n "$SRV" ] && ok "imported the stand-in server: $SRV" || { bad "import"; exit 1; }
api POST "/api/servers/$SRV/action" '{"action":"stop"}' >/dev/null
check "it is stopped" wait_state inactive 30

# --- bad hours are refused
R=$(api PUT "/api/servers/$SRV/hours" '{"enabled":true,"rows":[{"days":[0],"start":"10:00","stop":"12:00"},{"days":[0],"start":"11:00","stop":"13:00"}],"warn":5}')
echo "$R" | grep -q "overlap" && ok "overlapping rows are refused" || bad "overlap: $R"

# --- hours that open in 2 minutes and close 3 minutes later, warning 1 minute before
H=$(hours_json 2 5 1)
R=$(api PUT "/api/servers/$SRV/hours" "$H")
[ "$(echo "$R" | json "d['hours']['enabled']")" = True ] && ok "hours saved: $(echo "$R" | json "d['text']")" || bad "save: $R"
check "the timer exists and is on" dx "systemctl is-enabled redstonepanel-hours@$SRV.timer | grep -qx enabled"
check "the timer has a start and a stop line" dx "[ \$(grep -c ^OnCalendar= /etc/systemd/system/redstonepanel-hours@$SRV.timer) = 2 ]"
check "the server's unit is disabled (the panel starts it after boot)" dx "! systemctl is-enabled $SRV.service | grep -qx enabled"
[ "$(api GET "/api/servers" | json "[s for s in d if s['name']=='$SRV'][0]['hours']['closed'] or ''")" != "" ] \
    && ok "the server list says it is closed" || bad "server list hours: $(api GET /api/servers | json "[s for s in d if s['name']=='$SRV'][0].get('hours')")"
dx "redstonepanel hours $SRV show" | grep -q "Closed, opens " && ok "redstonepanel hours show: closed, opens soon" \
    || bad "hours show: $(dx "redstonepanel hours $SRV show")"

echo "... waiting for the opening time (about 2 minutes)"
check "the timer started it at the opening time" wait_state active 200
dx "grep -q '\[HOURS\] Starting $SRV (opening hours)' /var/log/redstonepanel/panel.log" && ok "logged the start" || bad "start not logged"
check "the list says it is open" dx "redstonepanel hours $SRV show | grep -q 'Open now'"

echo "... waiting for the closing time (about 3 minutes)"
check "players warned 1 minute before closing" bash -c "for _ in \$(seq 1 240); do docker exec $C grep -q 'Warning $SRV.s players: closing in 1 min' /var/log/redstonepanel/panel.log && exit 0; sleep 1; done; exit 1"
check "the timer stopped it at the closing time" wait_state inactive 120
dx "grep -q '\[HOURS\] Stopping $SRV (opening hours ended)' /var/log/redstonepanel/panel.log" && ok "logged the stop" || bad "stop not logged"

# --- Start by hand outside the hours works
api POST "/api/servers/$SRV/action" '{"action":"start"}' >/dev/null
check "Start by hand outside the hours starts it" wait_state active 30
api POST "/api/servers/$SRV/action" '{"action":"stop"}' >/dev/null
wait_state inactive 30

# --- the machine starts outside the hours: it stays stopped
docker restart "$C" >/dev/null
wait_http; login; sleep 15
check "after a reboot outside the hours it stays stopped" bash -c "! docker exec $C systemctl is-active $SRV.service | grep -qx active"

# --- the machine starts inside the hours: the panel starts it
H=$(hours_json -10 60 5)
api PUT "/api/servers/$SRV/hours" "$H" >/dev/null
docker restart "$C" >/dev/null
wait_http; login
check "after a reboot inside the hours the panel starts it" wait_state active 60
dx "grep -q 'The machine started inside $SRV.s opening hours' /var/log/redstonepanel/panel.log" && ok "logged the start after boot" || bad "boot start not logged"

# --- off: the unit starts at boot again, the timer is gone
R=$(api PUT "/api/servers/$SRV/hours" "$(echo "$H" | $PY -c 'import json,sys; d=json.load(sys.stdin); d["enabled"]=False; print(json.dumps(d))')")
check "turning hours off removes the timer" dx "[ ! -e /etc/systemd/system/redstonepanel-hours@$SRV.timer ]"
check "turning hours off enables the unit again (Start at boot)" dx "systemctl is-enabled $SRV.service | grep -qx enabled"

echo
[ "$FAILS" = 0 ] && echo "ALL PASSED" || echo "$FAILS FAILED"
exit $((FAILS > 0))
