#!/bin/bash
# End-to-end test of the security checks (core/security.py, 1.33), in a throwaway systemd container
# with ufw that installs the .deb from dist/. A stand-in Java server has its whitelist off, a weak
# RCON password and RCON's port open in ufw. Checks: the Security card lists all three with the
# right levels; Needs attention shows them; a user account can read the card but not accept or fix;
# Accept risk hides one from Needs attention and it comes back when the setting changes; Close it
# takes RCON's port out of ufw; New password writes a long random password; Turn the whitelist on
# adds the ops first and turns the list on. Nothing is downloaded. Run from the repository root on
# a machine with Docker, after building the .deb:
#   docker run --rm -v "$PWD:/src:ro" -v "$PWD/dist:/out" ubuntu:24.04 bash /src/packaging/build-deb.sh
#   bash packaging/test/test-security.sh          (KEEP=1 leaves the container running)
set -uo pipefail
export MSYS_NO_PATHCONV=1
HOST_PWD=$(pwd -W 2>/dev/null || pwd)
FAILS=0
C=rp-security-test
IMG=rp-systemd:24.04
PASS_ADMIN='security-test-admin-1'       # throwaway accounts inside the test container only
PASS_USER='security-test-user-1'
A=minecraft-sec-a
ok()   { echo "PASS  $1"; }
bad()  { echo "FAIL  $1"; FAILS=$((FAILS + 1)); }
skip() { echo "SKIP  $1"; }
dx()   { docker exec "$C" bash -c "$1"; }
check(){ local name=$1; shift; if "$@" >/dev/null 2>&1; then ok "$name"; else bad "$name"; fi; }
api()  { dx "curl -s -b /tmp/jar -X $1 'http://127.0.0.1:8080$2' ${3:+-H 'Content-Type: application/json' -d '$3'}"; }
apic() { dx "curl -s -o /dev/null -w '%{http_code}' -b ${JAR:-/tmp/jar} -X $1 'http://127.0.0.1:8080$2' ${3:+-H 'Content-Type: application/json' -d '$3'}"; }
PY=python3; $PY -c 'import json' 2>/dev/null || PY=python
json() { $PY -c "import json,sys; d=json.load(sys.stdin); print($1)"; }
prop() { dx "sed -n 's/^$2=//p' /opt/$1/server.properties"; }
login(){ dx "curl -s -c ${3:-/tmp/jar} -H 'Content-Type: application/json' -d '{\"username\":\"$1\",\"password\":\"$2\"}' http://127.0.0.1:8080/api/auth/login" >/dev/null; }
level(){ api GET /api/servers/$A/security | json "next((i['level'] + ('/accepted' if i.get('accepted') else '') for i in d['items'] if i['id']=='$1'), 'none')"; }
attn() { api GET /api/host | json "sorted(a['text'] for a in d['attention'] if a.get('where')=='security')"; }

cleanup() {
    [ "${KEEP:-}" = 1 ] && { echo "Container kept: $C (docker rm -f $C)"; return; }
    docker rm -f "$C" >/dev/null 2>&1
}
trap cleanup EXIT

DEB=${DEB:-$(ls dist/redstonepanel_*_all.deb 2>/dev/null | sort -V | tail -1)}
[ -n "$DEB" ] || { echo "No dist/redstonepanel_*_all.deb: build it first (see the top of this file)."; exit 1; }
echo "=== security test with $(basename "$DEB")"
docker build -q -t "$IMG" packaging/test >/dev/null
docker rm -f "$C" >/dev/null 2>&1
docker run -d --privileged --cgroupns=private --name "$C" --hostname "$C" \
    -v "$HOST_PWD/dist:/dist:ro" "$IMG" >/dev/null
sleep 3
dx "apt-get update -qq && DEBIAN_FRONTEND=noninteractive apt-get install -y -qq --no-install-recommends /dist/$(basename "$DEB") ufw python3 iproute2 >/tmp/install.log 2>&1" \
    || { echo "install failed"; dx "tail -20 /tmp/install.log"; exit 1; }
check "panel installed and running" dx "systemctl is-active --quiet redstonepanel"
dx "ufw allow 8080/tcp >/dev/null; ufw --force enable" >/dev/null 2>&1 && ok "ufw is on" || skip "ufw can't be turned on in this container"
dx "echo '$PASS_ADMIN' | redstonepanel add-user admin --role admin" >/dev/null
dx "echo '$PASS_USER' | redstonepanel add-user alex --role user" >/dev/null

# --- a stopped stand-in Java server: whitelist off, weak RCON password, RCON open in ufw
dx "systemctl stop redstonepanel"
dx "mkdir -p /opt/$A/logs && cd /opt/$A && printf 'server-port=25601\nwhite-list=false\nonline-mode=true\nenable-rcon=true\nrcon.port=25575\nrcon.password=minecraft\n' > server.properties \
    && echo '[{\"uuid\":\"069a79f4-44e9-4726-a5be-fca90e38aaf5\",\"name\":\"Notch\",\"level\":4,\"bypassesPlayerLimit\":false}]' > ops.json \
    && echo '[{\"name\":\"Notch\",\"uuid\":\"069a79f4-44e9-4726-a5be-fca90e38aaf5\",\"expiresOn\":\"2099-01-01 00:00:00 +0000\"}]' > usercache.json \
    && touch server.jar && chown -R minecraft:minecraft /opt/$A && cat > /etc/systemd/system/$A.service <<UNIT
[Unit]
Description=Minecraft Server ($A)
[Service]
User=minecraft
WorkingDirectory=/opt/$A
ExecStart=/usr/bin/java -Xms256M -Xmx512M -jar server.jar nogui
Restart=on-failure
[Install]
WantedBy=multi-user.target
UNIT
systemctl daemon-reload"
dx "ufw allow 25575/tcp" >/dev/null
dx "systemctl start redstonepanel"
for _ in $(seq 1 30); do dx "curl -sf http://127.0.0.1:8080/api/health" >/dev/null 2>&1 && break; sleep 1; done
login admin "$PASS_ADMIN"
login alex "$PASS_USER" /tmp/jar-alex

# 1. What the card shows
R=$(api GET /api/servers/$A/security)
echo "$R" | json "d['exposure']" | grep -qx home && ok "a container with a private address counts as home" || bad "exposure: $R"
[ "$(level whitelist)" = info ] && ok "whitelist off at home is a note" || bad "whitelist: $(level whitelist)"
[ "$(level rcon_password)" = error ] && ok "weak RCON password with its port open is an error" || bad "rcon_password: $(level rcon_password)"
[ "$(level rcon_open)" = warn ] && ok "RCON's port open in ufw is flagged" || bad "rcon_open: $(level rcon_open)"
[ "$(level ops)" = info ] && echo "$R" | grep -q Notch && ok "the ops are listed" || bad "ops: $R"
echo "$R" | json "d['level']" | grep -qx error && ok "the card's level is error" || bad "card level: $R"

# 2. Needs attention, and what a user account may do
A1=$(attn)
echo "$A1" | grep -q "RCON password is weak" && ok "Needs attention shows the weak password" || bad "attention: $A1"
echo "$A1" | grep -q "whitelist is off" && bad "a home-network note shouldn't be in Needs attention" || ok "notes stay off Needs attention"
CODE=$(JAR=/tmp/jar-alex apic GET /api/servers/$A/security)
[ "$CODE" = 403 ] && ok "a user without View on the server can't read the card" || bad "user read: $CODE"
CODE=$(JAR=/tmp/jar-alex apic POST /api/servers/$A/security/accept '{"check":"rcon_open"}')
[ "$CODE" = 403 ] && ok "a user can't accept a risk" || bad "user accept: $CODE"
CODE=$(JAR=/tmp/jar-alex apic POST /api/servers/$A/security/fix '{"fix":"rcon_close"}')
[ "$CODE" = 403 ] && ok "a user can't press a fix" || bad "user fix: $CODE"

# 3. Accept risk, and it coming back when the setting changes
R=$(api POST /api/servers/$A/security/accept '{"check":"rcon_open","note":"only my LAN"}')
[ "$(level rcon_open)" = warn/accepted ] && ok "Accept risk marks it accepted" || bad "accept: $R"
attn | grep -q "lets other machines reach RCON" && bad "an accepted risk is still in Needs attention" || ok "  and it leaves Needs attention"
dx "grep -q 'admin accepted the risk' /var/log/redstonepanel/panel.log" && ok "  and the activity log says who" || bad "  log"
dx "sed -i 's/^rcon.port=25575/rcon.port=25576/' /opt/$A/server.properties; ufw allow 25576/tcp >/dev/null"
sleep 62                                  # the firewall's rules are read again after a minute
[ "$(level rcon_open)" = warn ] && ok "a changed port shows the risk again" || bad "re-raise: $(level rcon_open)"
dx "sed -i 's/^rcon.port=25576/rcon.port=25575/' /opt/$A/server.properties; ufw delete allow 25576/tcp >/dev/null"
R=$(api DELETE /api/servers/$A/security/accept/rcon_open)
echo "$R" | grep -q '"accepted": *null\|"accepted":null' && ok "Take back works" || bad "take back: $R"

# 4. The fixes
R=$(api POST /api/servers/$A/security/fix '{"fix":"rcon_close"}')
dx "ufw status" | grep -q "^25575/tcp" && bad "Close it left 25575/tcp in ufw: $R" || ok "Close it removes RCON's port from ufw"
[ "$(level rcon_open)" = none ] && ok "  and the check clears" || bad "  rcon_open: $(level rcon_open)"
R=$(api POST /api/servers/$A/security/fix '{"fix":"rcon_password"}')
PW=$(prop $A rcon.password)
[ ${#PW} -ge 24 ] && [ "$PW" != minecraft ] && ok "New password writes a long random password" || bad "password: $PW $R"
[ "$(level rcon_password)" = ok ] && ok "  and the check clears" || bad "  rcon_password: $(level rcon_password)"
R=$(api POST /api/servers/$A/security/fix '{"fix":"whitelist_on"}')
[ "$(prop $A white-list)" = true ] && ok "Turn the whitelist on sets white-list=true" || bad "white-list: $(prop $A white-list) $R"
dx "grep -q Notch /opt/$A/whitelist.json" && ok "  after adding the op" || bad "  whitelist.json: $(dx "cat /opt/$A/whitelist.json")"
[ "$(level whitelist)" = ok ] && ok "  and the check clears" || bad "  whitelist: $(level whitelist)"
dx "stat -c %U /opt/$A/whitelist.json" | grep -qx minecraft && ok "  whitelist.json belongs to the game account" || bad "  owner"
CODE=$(apic POST /api/servers/$A/security/fix '{"fix":"nonsense"}')
[ "$CODE" = 400 ] && ok "an unknown fix is refused" || bad "unknown fix: $CODE"
sleep 31
[ -z "$(attn | tr -d '[]')" ] && ok "Needs attention is clear" || bad "attention left: $(attn)"
dx "stat -c %a /var/lib/redstonepanel/security.json" | grep -qx 600 && ok "security.json is 0600" || bad "state mode"
dx "journalctl -u redstonepanel --no-pager | grep -q Traceback" && bad "the panel logged a Traceback" || ok "no Traceback in the panel's journal"

echo
[ $FAILS -eq 0 ] && echo "=== all security checks passed" || echo "=== $FAILS check(s) failed"
exit $FAILS
