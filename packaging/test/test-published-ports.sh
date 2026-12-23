#!/usr/bin/env bash
# 1.43: the panel image WITHOUT host networking, end to end, on this machine's Docker.
#   bash packaging/test/test-published-ports.sh [IMAGE]
# Starts the panel the way compose.ports.yaml does (its own network, ports 8080 published, one
# volume, the Docker socket), makes a vanilla Java server and checks that it joins the panel's
# network, publishes its game port (and not RCON) on this machine, answers a status ping there,
# answers RCON from the panel over the network, refuses sleep mode, and publishes a changed port
# from its next start. Cleans up after itself.
# Needs: docker (Engine 26 or later), curl, python3, ports 8080, 25565 and 25566 free.
set -euo pipefail
cd "$(dirname "$0")/../.."
IMAGE="${1:-}"
NAME=rp-ports-test
VOL=rp-ports-test
NET=rp-ports-test
B=http://127.0.0.1:8080
CK="$(mktemp)"
pass=0
ok() { pass=$((pass + 1)); echo "ok $pass - $*"; }
fail() { echo "not ok - $*"; docker logs "$NAME" 2>&1 | tail -30; exit 1; }
has() { grep "$@" >/dev/null; }
cleanup() {
    docker rm -f -v "$NAME" minecraft-java >/dev/null 2>&1 || true
    docker volume rm "$VOL" >/dev/null 2>&1 || true
    docker network rm "$NET" >/dev/null 2>&1 || true
    rm -f "$CK"
}
trap cleanup EXIT
cleanup

if [ -z "$IMAGE" ]; then
    IMAGE=redstonepanel:test
    docker build -q -f packaging/docker/Dockerfile --build-arg RP_VERSION=test -t "$IMAGE" . >/dev/null
    ok "image built"
fi

# A Minecraft status ping (handshake + status request) to this machine's published port
ping_mc() {
    python3 - "$1" <<'EOF'
import json, socket, struct, sys
port = int(sys.argv[1])
def varint(n):
    out = b""
    while True:
        b = n & 0x7F
        n >>= 7
        out += bytes([b | (0x80 if n else 0)])
        if not n:
            return out
def packet(data):
    return varint(len(data)) + data
host = b"127.0.0.1"
s = socket.create_connection(("127.0.0.1", port), timeout=10)
s.sendall(packet(b"\x00" + varint(770) + varint(len(host)) + host + struct.pack(">H", port) + varint(1)))
s.sendall(packet(b"\x00"))
buf = b""
while len(buf) < 5 or b"}" not in buf:
    chunk = s.recv(65536)
    if not chunk:
        break
    buf += chunk
start = buf.index(b"{")
print(json.loads(buf[start:buf.rindex(b"}") + 1].decode())["version"]["name"])
EOF
}

docker network create "$NET" >/dev/null
# RP_TEST_DOCKER_ARGS: more `docker run` options for the panel (a proxy in a sandbox)
# shellcheck disable=SC2086
docker run -d --name "$NAME" --network "$NET" -p 8080:8080 -e RP_SELF="$NAME" -e RP_NETWORK="$NET" \
    ${RP_TEST_DOCKER_ARGS:-} -v "$VOL":/var/lib/redstonepanel -v /var/run/docker.sock:/var/run/docker.sock \
    "$IMAGE" >/dev/null
for _ in $(seq 60); do curl -fs -o /dev/null "$B/static/login.html" && break; sleep 1; done
curl -fs -o /dev/null "$B/static/login.html" || fail "the panel answers on its published port 8080"
ok "the panel answers on its published port 8080"

PW="$(docker logs "$NAME" 2>&1 | sed -n 's/.*Password: //p' | head -1)"
curl -fs -c "$CK" -H 'Content-Type: application/json' -d "{\"username\":\"admin\",\"password\":\"$PW\"}" \
    "$B/api/auth/login" >/dev/null || fail "admin signs in"
api() { curl -fsS -b "$CK" -H 'Content-Type: application/json' "$@"; }

api "$B/api/containers" | python3 -c 'import json,sys; d=json.load(sys.stdin); assert d["published_ports"], d' \
    || fail "/api/containers says ports are published"
ok "the panel knows it isn't on the host's network"

api -d '{"edition":"Java","loader":"vanilla","version":"1.21.11","advanced":{"heap":"1G"}}' \
    "$B/api/servers/deploy" -m 900 | has '"name":"minecraft-java"' || fail "a Java server is made"
[ "$(docker inspect minecraft-java --format '{{.HostConfig.NetworkMode}}')" = "$NET" ] || fail "it joins the panel's network"
ports="$(docker inspect minecraft-java --format '{{json .HostConfig.PortBindings}}')"
echo "$ports" | has '"25565/tcp"' || fail "its game port is published ($ports)"
ok "the server joins the panel's network and publishes 25565/tcp"

for _ in $(seq 120); do docker logs minecraft-java 2>&1 | has 'Done (' && break; sleep 2; done
docker logs minecraft-java 2>&1 | has 'Done (' || fail "the server finishes starting"
ver="$(ping_mc 25565)" || fail "a status ping on this machine's port 25565 answers"
ok "a player's status ping reaches it on this machine's port 25565 ($ver)"

api -d '{"message":"/list"}' "$B/api/servers/minecraft-java/chat" >/dev/null || true      # sets RCON up, restarts
for _ in $(seq 60); do
    out="$(api -d '{"message":"/list"}' "$B/api/servers/minecraft-java/chat" || true)"
    echo "$out" | has 'players online' && break; sleep 3
done
echo "$out" | has 'players online' || fail "RCON answers over the panel's network ($out)"
ports="$(docker inspect minecraft-java --format '{{json .HostConfig.PortBindings}}')"
echo "$ports" | has '"25575/tcp"' && fail "RCON isn't published on the machine ($ports)"
ok "RCON answers from the panel over its network, and isn't published"

out="$(curl -sS -b "$CK" -H 'Content-Type: application/json' -X PUT -d '{"enabled":true}' "$B/api/servers/minecraft-java/sleep" || true)"
echo "$out" | has -i "host's network" || fail "sleep mode is refused ($out)"
ok "sleep mode is refused (it needs the host's network)"

api -d '{"properties":{"server-port":"25566"}}' "$B/api/servers/minecraft-java/properties" >/dev/null \
    || fail "the port is changed in the panel"
api -d '{"action":"restart"}' "$B/api/servers/minecraft-java/action" >/dev/null || fail "restart"
for _ in $(seq 60); do
    docker inspect minecraft-java --format '{{json .HostConfig.PortBindings}}' 2>/dev/null | has '"25566/tcp"' && break; sleep 2
done
docker inspect minecraft-java --format '{{json .HostConfig.PortBindings}}' | has '"25566/tcp"' \
    || fail "a changed port is published from the next start"
for _ in $(seq 120); do ping_mc 25566 >/dev/null 2>&1 && break; sleep 2; done
ping_mc 25566 >/dev/null || fail "the new port answers"
ok "a changed port is published from the next start and answers"

echo "All $pass passed."
