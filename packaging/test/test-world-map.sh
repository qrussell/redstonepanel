#!/bin/bash
# 1.30: a world map end to end (docs/design/world-map.md, Tests). Run as root on a test machine (or
# the systemd test container) where the panel is installed and running; CI runs it through
#   bash packaging/test/test-in-systemd.sh world-map
# Downloads a real Paper 1.21.11 server and squaremap from Modrinth (Add a map), and installs
# openjdk-21-jre-headless. The test makes panel user wm-admin and turns the join site on (8444).
# Changes the machine: only the server it makes and removes again, the JRE, and the join site.
#   1. Add a map installs squaremap; after the restart its web server listens on 127.0.0.1 only,
#      on a port of its own (not the panel's 8080).
#   2. A ticket from the panel opens the map on the join site (its own origin), never on the
#      panel's port; without the ticket's cookie it is refused; only GET and HEAD reach it.
#   3. A join page that shows the map: anonymous visitors see it, without players' positions.
#   4. The server stopped: the map is still served, from its files, and the server stays stopped.
#   5. The cluster half (a node's map through the master's join site) is covered by
#      tests/test_worldmap.py and tests/test_cluster.py.
set -euo pipefail
B=http://127.0.0.1:8080
JS=http://127.0.0.1:8444
J="Content-Type: application/json"
O="Origin: $B"
CK="$(mktemp)"
MJ="$(mktemp)"
PORT=25620
SRV=minecraft-wm
D=/opt/$SRV
pass=0
ok() { pass=$((pass + 1)); echo "ok $pass - $*"; }
fail() { echo "not ok - $*"; tail -20 "$D/logs/latest.log" 2>/dev/null || true; tail -20 /var/log/redstonepanel/panel.log 2>/dev/null || true; exit 1; }
api() { curl -fsS -b "$CK" -H "$J" -H "$O" "$@"; }
code() { curl -s -o /tmp/wm-body -w '%{http_code}' "$@"; }
cleanup() {
    curl -s -b "$CK" -H "$O" -X DELETE "$B/api/servers/$SRV?keep_world=false" >/dev/null 2>&1 || true
    curl -s -b "$CK" -H "$J" -H "$O" -X PUT -d '{"enabled":false}' "$B/api/settings/join" >/dev/null 2>&1 || true
    rm -f "$CK" "$MJ" /tmp/wm-body
}
trap cleanup EXIT
wait_for() { for _ in $(seq "$2"); do eval "$1" && return 0; sleep 1; done; return 1; }
logged() { local n; n=$(grep -c -- "$1" "$D/logs/latest.log" 2>/dev/null || true); echo "${n:-0}"; }
view() { api "$B/api/servers/$SRV/map" | python3 -c "import json,sys; d=json.load(sys.stdin); m=d.get('map') or {}; print($1)"; }
listening() { ss -Hltn "sport = :$1" | awk '{print $4}' | sort -u | tr '\n' ' '; }

DEBIAN_FRONTEND=noninteractive apt-get install -y -qq --no-install-recommends openjdk-21-jre-headless >/dev/null 2>&1 \
    || fail "install openjdk-21-jre-headless"
echo 'World-map-test-pw-1' | redstonepanel add-user wm-admin --role admin >/dev/null 2>&1 || true
curl -fs -c "$CK" -H "$J" -H "$O" -d '{"username":"wm-admin","password":"World-map-test-pw-1"}' "$B/api/auth/login" >/dev/null \
    || fail "sign in"

out="$(api -d "{\"edition\":\"java\",\"loader\":\"paper\",\"version\":\"1.21.11\",\"advanced\":{\"name\":\"wm\",\"port\":$PORT}}" \
    "$B/api/servers/deploy")" || fail "deploy Paper: $out"
wait_for '[ "$(logged "Done (")" -ge 1 ]' 300 || fail "Paper starts"

# 1. Add a map
out="$(api -d '{"tool":"squaremap"}' "$B/api/servers/$SRV/map/add")" || fail "Add a map: $out"
ls "$D"/plugins/squaremap*.jar >/dev/null 2>&1 || fail "squaremap's jar is in plugins"
api -d '{"action":"restart"}' "$B/api/servers/$SRV/action" >/dev/null
wait_for '[ -f "$D/plugins/squaremap/config.yml" ] && [ "$(view "m.get(\"id\")")" = squaremap ]' 300 || fail "the map is found after the restart"
wait_for '[ "$(view "str(m.get(\"local\"))")" = True ]' 120 || fail "the panel keeps its web server on 127.0.0.1 ($(view "m.get('bind')"))"
api -d '{"action":"restart"}' "$B/api/servers/$SRV/action" >/dev/null 2>&1 || true
sleep 20                                  # latest.log starts again with each start
wait_for '[ "$(logged "Done (")" -ge 1 ]' 300 || fail "Paper starts again with squaremap"
MP=$(view "m.get('port')")
[ "$MP" != 8080 ] || fail "squaremap doesn't keep port 8080, the panel's ($(grep -i 'squaremap\|8080' "$D/logs/latest.log" | tail -3))"
wait_for "[ \"\$(listening $MP)\" = '127.0.0.1:$MP ' ]" 120 || fail "squaremap listens on 127.0.0.1:$MP only (it listens on: $(listening "$MP"))"
wait_for '[ -f "$D/plugins/squaremap/web/index.html" ]' 120 || fail "squaremap wrote its web files"
ok "Add a map: squaremap installed, its web server on 127.0.0.1:$MP only, not the panel's port"

# 2. Opened from the panel, on the join site
api -X PUT -d '{"enabled":true,"port":8444}' "$B/api/settings/join" >/dev/null || fail "join site on"
wait_for "curl -s -o /dev/null $JS/" 30 || fail "the join site answers"
path=$(api -X POST "$B/api/servers/$SRV/map/ticket" | python3 -c 'import json,sys; print(json.load(sys.stdin)["path"])')
base="/map/local/$SRV/"
[ "$(code "$JS$base")" = 403 ] || fail "without a ticket the map is refused"
[ "$(code -c "$MJ" -L "$JS$path")" = 200 ] && grep -qi squaremap /tmp/wm-body || fail "the ticket opens squaremap's page"
[ "$(code -b "$MJ" "$JS${base}index.html")" = 200 ] || fail "the map's own files load with the cookie"
[ "$(code -b "$MJ" -X POST "$JS$base")" = 405 ] || fail "a POST never reaches the map"
[ "$(code -b "$MJ" "$B$base")" = 404 ] || [ "$(cat /tmp/wm-body | head -c 200 | grep -ci squaremap)" = 0 ] || fail "the map isn't served on the panel's port"
ok "a ticket opens it on the join site; refused without it; GET only; not on the panel's port"

# 3. A join page that shows the map
out="$(api -X PUT -d "{\"server\":\"$SRV\",\"enabled\":true,\"show_map\":true,\"map_players\":false}" "$B/api/join-pages/page")" \
    || fail "join page: $out"
link=$(echo "$out" | python3 -c 'import json,sys; print(json.load(sys.stdin)["path"])')
[ "$(code -L "$JS/join/$link/map/")" = 200 ] && grep -qi squaremap /tmp/wm-body || fail "anonymous visitors see the map"
c=$(code "$JS/join/$link/map/tiles/players.json")
if [ "$c" = 200 ]; then
    python3 -c 'import json; d=json.load(open("/tmp/wm-body")); assert not d.get("players"), d' || fail "players are left out"
fi
ok "a join page shows the map to anyone, without players' positions"

# 4. Stopped: served from files, and nothing starts it
api -d '{"action":"stop"}' "$B/api/servers/$SRV/action" >/dev/null
wait_for '! systemctl is-active -q '$SRV 120 || fail "Stop stops it"
[ "$(code -L "$JS/join/$link/map/")" = 200 ] && grep -qi squaremap /tmp/wm-body || fail "the map is served from its files"
[ "$(code -b "$MJ" "$JS${base}index.html")" = 200 ] || fail "and to the panel's signed-in viewer"
sleep 3
! systemctl is-active -q $SRV || fail "opening the map didn't start the server"
ok "stopped: the map is served from its files and the server stays stopped"
echo "All $pass checks passed."
