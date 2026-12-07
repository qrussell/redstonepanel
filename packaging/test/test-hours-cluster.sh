#!/bin/bash
# End-to-end test of opening hours (1.39) on a cluster node, with sleep mode: the master sets the
# hours of a server on the node, the node runs them with the master switched off, and sleep mode's
# listener says "closed" outside the hours and doesn't wake the server.
# Two throwaway systemd containers (master hcm, node hcn) installing the .deb from dist/. The
# server is a stand-in Bedrock server (a bedrock_server script that sleeps) using RakNet, so the
# panel's listener answers Bedrock's server list ping; nothing is downloaded. Takes about 8 minutes.
# Run from the repository root on a machine with Docker, after building the .deb:
#   docker run --rm -v "$PWD:/src:ro" -v "$PWD/dist:/out" ubuntu:24.04 bash /src/packaging/build-deb.sh
#   bash packaging/test/test-hours-cluster.sh      (KEEP=1 leaves the containers running)
set -uo pipefail
export MSYS_NO_PATHCONV=1
HOST_PWD=$(pwd -W 2>/dev/null || pwd)
FAILS=0
NET=rp-hours-net
IMG=rp-systemd:24.04
ALL="hcm hcn"
PASS_ADMIN='hours-test-admin-1'        # a throwaway account inside the test containers only
PORT=19140
ok()   { echo "PASS  $1"; }
bad()  { echo "FAIL  $1"; FAILS=$((FAILS + 1)); }
dx()   { docker exec "$1" bash -c "$2"; }
check(){ local name=$1; shift; if "$@" >/dev/null 2>&1; then ok "$name"; else bad "$name"; fi; }
wait_https() { for _ in $(seq 1 60); do dx "$1" "curl -skf https://127.0.0.1:8443/api/health" >/dev/null 2>&1 && return 0; sleep 1; done; return 1; }
api()  { dx hcm "curl -sk -b /tmp/jar -X $1 'https://127.0.0.1:8443$2' ${3:+-H 'Content-Type: application/json' -d '$3'}"; }
login(){ dx hcm "curl -sk -c /tmp/jar -H 'Content-Type: application/json' -d '{\"username\":\"admin\",\"password\":\"$PASS_ADMIN\"}' https://127.0.0.1:8443/api/auth/login" >/dev/null; }
PY=python3; $PY -c 'import json' 2>/dev/null || PY=python
json() { $PY -c "import json,sys; d=json.load(sys.stdin); print($1)"; }
active() { [ "$(dx hcn "systemctl is-active $SRV.service" 2>/dev/null)" = active ]; }
wait_state() { for _ in $(seq 1 "$2"); do if [ "$1" = active ]; then active && return 0; else active || return 0; fi; sleep 1; done; return 1; }
# The server's RakNet answer on the node: the MOTD fields of an unconnected pong
pong() {
    dx hcn "python3 -c \"
import os, socket, struct, time
M = bytes.fromhex('00ffff00fefefefefdfdfdfd12345678')
s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); s.settimeout(3)
s.sendto(b'\\x01' + struct.pack('>Q', int(time.time() * 1000)) + M + os.urandom(8), ('127.0.0.1', $PORT))
d = s.recv(2048); i = d.index(M) + len(M); n = struct.unpack('>H', d[i:i + 2])[0]
print(d[i + 2:i + 2 + n].decode())
\""
}
# Someone joining over RakNet: Open Connection Request 1
join_raknet() {
    dx hcn "python3 -c \"
import socket
M = bytes.fromhex('00ffff00fefefefefdfdfdfd12345678')
s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
s.sendto(b'\\x05' + M + b'\\x0b' + b'\\x00' * 1000, ('127.0.0.1', $PORT))
\""
}
hours_json() {   # OPEN_IN_MIN CLOSE_IN_MIN WARN
    dx hcn "python3 -c \"
import json, time
now = time.time()
def hm(m):
    t = time.localtime(now + m * 60)
    return t.tm_wday, '%02d:%02d' % (t.tm_hour, t.tm_min)
d1, start = hm($1); d2, stop = hm($2)
print(json.dumps({'enabled': True, 'rows': [{'days': [d1], 'start': start, 'stop': stop}], 'warn': $3, 'show': True}))
\""
}

cleanup() {
    [ "${KEEP:-}" = 1 ] && { echo "Containers kept: $ALL (docker rm -f $ALL; docker network rm $NET)"; return; }
    docker rm -f $ALL >/dev/null 2>&1
    docker network rm "$NET" >/dev/null 2>&1
}
trap cleanup EXIT

DEB=${DEB:-$(ls dist/redstonepanel_*_all.deb 2>/dev/null | sort -V | tail -1)}
[ -n "$DEB" ] || { echo "No dist/redstonepanel_*_all.deb: build it first (see the top of this file)."; exit 1; }
echo "=== Opening hours on a cluster node with $(basename "$DEB")"
docker build -q -t "$IMG" packaging/test >/dev/null
docker rm -f $ALL >/dev/null 2>&1
docker network rm "$NET" >/dev/null 2>&1
docker network create --subnet 172.30.83.0/24 "$NET" >/dev/null
for c in $ALL; do
    docker run -d --privileged --cgroupns=private --name "$c" --hostname "$c" --network "$NET" \
        -v "$HOST_PWD/dist:/dist:ro" "$IMG" >/dev/null
done
sleep 3
for c in $ALL; do
    ( dx "$c" "apt-get update -qq && DEBIAN_FRONTEND=noninteractive apt-get install -y -qq --no-install-recommends /dist/$(basename "$DEB") zip screen curl >/tmp/install.log 2>&1" \
        || { echo "install failed on $c"; dx "$c" "tail -20 /tmp/install.log"; } ) &
done
wait
for c in $ALL; do check "$c: panel installed and running" dx "$c" "systemctl is-active --quiet redstonepanel"; done

dx hcm "echo '$PASS_ADMIN' | redstonepanel add-user admin --role admin" >/dev/null
dx hcm "redstonepanel set-name Main && redstonepanel cluster create Home" >/dev/null
wait_https hcm || bad "hcm: master serves HTTPS"
join=$(dx hcm "redstonepanel cluster join-code" | grep '^rpjoin1:')
out=$(dx hcn "redstonepanel set-name Basement && redstonepanel join '$join'" 2>&1)
echo "$out" | grep -q "Joined cluster 'Home'" && ok "hcn joined as Basement" || { bad "hcn joined"; echo "$out"; }
wait_https hcn || bad "hcn: back up on HTTPS"
login
N1=$(api GET /api/cluster/overview | json "[n['id'] for n in d['nodes'] if n['name']=='Basement'][0]")
P="/api/cluster/nodes/$N1/proxy"

# --- a stand-in Bedrock server on the node using RakNet, imported through the master
dx hcm "rm -rf /tmp/srv && mkdir -p /tmp/srv/worlds/Home/db && cd /tmp/srv && printf '#!/bin/sh\nexec sleep infinity\n' > bedrock_server && chmod +x bedrock_server \
    && printf 'server-name=Kids\nserver-port=$PORT\nserver-portv6=19141\nlevel-name=Home\ntransport=raknet\n' > server.properties \
    && printf '[]' > permissions.json && zip -qr /tmp/srv.zip ."
SRV=$(dx hcm "curl -sk -b /tmp/jar -F file=@/tmp/srv.zip https://127.0.0.1:8443$P/api/servers/import" | json "d['server']")
[ -n "$SRV" ] && ok "stand-in server on the node: $SRV" || { bad "import on the node"; exit 1; }
dx hcn "systemctl stop $SRV" >/dev/null 2>&1
PORT=$(dx hcn "sed -n 's/^server-port=//p' /opt/$SRV/server.properties")      # the import picks a free port

# --- the master sets the node server's hours (open in 3 minutes, close 3 minutes later) and sleep mode
H=$(hours_json 3 6 1)
R=$(api PUT "$P/api/servers/$SRV/hours" "$H")
[ "$(echo "$R" | json "d['hours']['enabled']")" = True ] && ok "the master set the node server's hours: $(echo "$R" | json "d['text']")" || bad "set through the master: $R"
check "the timer is on the node" dx hcn "systemctl is-enabled redstonepanel-hours@$SRV.timer | grep -qx enabled"
api GET "$P/api/servers/$SRV/hours" | json "d['closed']" | grep -q "^Closed, opens" && ok "the master reads it back: closed now" || bad "read back"
api GET /api/cluster/overview | json "[s for n in d['nodes'] for s in (n.get('servers') or []) if s['name']=='$SRV'][0]['hours']['closed']" | grep -q "^Closed" \
    && ok "the master's server list shows it closed" || bad "master list: $(api GET /api/cluster/overview | head -c 300)"
api PUT "$P/api/servers/$SRV/sleep" '{"enabled":true,"minutes":15}' >/dev/null
api POST "$P/api/servers/$SRV/sleep/now" >/dev/null
sleep 5
pong | grep -q "closed, opens" && ok "Bedrock's server list says it is closed: $(pong | cut -d';' -f2)" || bad "pong outside the hours: $(pong)"
join_raknet; sleep 10
check "joining outside the hours doesn't wake it" bash -c "! docker exec hcn systemctl is-active $SRV.service | grep -qx active"

# --- the master goes away; the node keeps the hours
docker stop hcm >/dev/null && ok "master switched off"
echo "... waiting for the opening time (about 3 minutes)"
for _ in $(seq 1 240); do pong 2>/dev/null | grep -q "sleeping, join to start" && break; sleep 2; done
pong | grep -q "sleeping, join to start" && ok "at the opening time it is asleep and says join to start" || bad "pong inside the hours: $(pong)"
join_raknet
check "joining inside the hours wakes it (master off)" wait_state active 60

echo "... waiting for the closing time (about 3 minutes)"
check "players warned before closing" bash -c "for _ in \$(seq 1 300); do docker exec hcn grep -q 'Warning $SRV.s players: closing in 1 min' /var/log/redstonepanel/panel.log && exit 0; sleep 1; done; exit 1"
check "the node stopped it at the closing time" wait_state inactive 120
for _ in $(seq 1 60); do pong 2>/dev/null | grep -q "closed, opens" && break; sleep 2; done
pong | grep -q "closed, opens" && ok "after closing it is asleep and says closed again" || bad "pong after closing: $(pong)"

echo
[ "$FAILS" = 0 ] && echo "ALL PASSED" || echo "$FAILS FAILED"
exit $((FAILS > 0))
