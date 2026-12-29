#!/bin/bash
# 1.40: a Java server made in a Docker container on a Linux panel (the .deb), end to end
# (docs/design/docker.md, Tests). Run as root on a test machine (or the systemd test container)
# where the panel and Docker are installed and running; CI runs it through
#   bash packaging/test/test-in-systemd.sh containers
# Downloads a real vanilla 1.21.11 server from Mojang and the panel's pinned Java image, and
# installs openjdk-21-jre-headless for the switch to a service. The test makes panel user ct-admin.
# Changes the machine: only the server it makes and removes again, the image and the JRE.
#   1. New server, Run as Docker: the unit runs a hardened container (no capabilities, read-only,
#      no-new-privileges, the minecraft account, a digest-pinned image); a status ping answers.
#   2. A console command over RCON reaches it.
#   3. Stop saves every dimension and the container ends cleanly (exit 0).
#   4. A container killed by hand is started again by systemd (Restart=on-failure).
#   5. Maintenance > Run as: to a service and back to Docker, the world kept.
#   6. Delete: the container and unit are gone.
set -euo pipefail
B=http://127.0.0.1:8080
J="Content-Type: application/json"
O="Origin: $B"
CK="$(mktemp)"
PORT=25610
SRV=minecraft-ct
D=""
pass=0
ok() { pass=$((pass + 1)); echo "ok $pass - $*"; }
fail() { echo "not ok - $*"; [ -n "$D" ] && tail -20 "$D/logs/latest.log" 2>/dev/null; journalctl -u "$SRV" -n 30 --no-pager 2>/dev/null || true; exit 1; }
api() { curl -fsS -b "$CK" -H "$J" -H "$O" "$@"; }
cleanup() {
    curl -s -b "$CK" -H "$O" -X DELETE "$B/api/servers/$SRV?keep_world=false" >/dev/null 2>&1 || true
    rm -f "$CK"
}
trap cleanup EXIT
wait_for() { for _ in $(seq "$2"); do eval "$1" && return 0; sleep 1; done; return 1; }
logged() { local n; n=$(grep -c -- "$1" "$D/logs/latest.log" 2>/dev/null || true); echo "${n:-0}"; }
state() { docker inspect "$SRV" --format "$1" 2>/dev/null; }
status() {
    api "$B/api/servers" | python3 -c '
import json, sys
d = json.load(sys.stdin)
d = d if isinstance(d, list) else d["servers"]
s = {x["name"]: x for x in d}.get("'$SRV'") or {}
print(s.get("status"), s.get("run_as") or "service")'
}
ping() {
    python3 - "$PORT" 2>/dev/null <<'EOF'
import socket, struct, sys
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
while b"}" not in buf:
    chunk = s.recv(65536)
    if not chunk:
        break
    buf += chunk
sys.exit(0 if b'"1.21.11"' in buf else 1)
EOF
}

echo 'Containers-test-pw-1' | redstonepanel add-user ct-admin --role admin >/dev/null 2>&1 || true
curl -fs -c "$CK" -H "$J" -H "$O" -d '{"username":"ct-admin","password":"Containers-test-pw-1"}' "$B/api/auth/login" >/dev/null \
    || fail "sign in"

# 1. New server in a Docker container
out="$(api -d "{\"edition\":\"java\",\"version\":\"1.21.11\",\"advanced\":{\"name\":\"ct\",\"port\":$PORT,\"run_as\":\"docker\"}}" \
    "$B/api/servers/deploy")" || fail "deploy: $out"
echo "$out" | grep -q "\"name\":\"$SRV\"" || fail "deploy: $out"
D=$(systemctl show -p WorkingDirectory --value "$SRV" 2>/dev/null || true)
[ -n "$D" ] || D="/opt/$SRV"
wait_for "ping" 240 || fail "a status ping answers on $PORT"
unit=$(systemctl cat "$SRV")
for want in "--cap-drop ALL" "--read-only" "--security-opt no-new-privileges" "--user $(id -u minecraft):$(id -g minecraft)" \
            "eclipse-temurin:21-jre@sha256:" "--label redstonepanel.server=$SRV"; do
    echo "$unit" | grep -q -- "$want" || fail "the unit's container has $want"
done
[ "$(state '{{.HostConfig.Privileged}}')" = false ] || fail "not privileged"
[ "$(state '{{.State.Running}}')" = true ] || fail "its container runs"
wait_for '[ "$(status)" = "online docker" ]' 60 || fail "the dashboard shows it online in docker ($(status))"
ok "Run as Docker: a hardened, digest-pinned container as minecraft; a status ping answers; online in docker"

# 2. Console over RCON
api -d '{"message":"/say hello from the panel"}' "$B/api/servers/$SRV/chat" >/dev/null || true
wait_for '[ "$(logged "hello from the panel")" -ge 1 ]' 30 || fail "a console command reaches it"
ok "a console command reaches it"

# 3. Stop saves
api -d '{"action":"stop"}' "$B/api/servers/$SRV/action" >/dev/null
wait_for '! systemctl is-active -q '$SRV 120 || fail "Stop stops it"
[ "$(logged "All dimensions are saved")" -ge 1 ] || fail "Stop saves every dimension first"
[ "$(state '{{.State.Running}}')" = false ] && [ "$(state '{{.State.ExitCode}}')" = 0 ] || fail "the container ends with 0 ($(state '{{.State.ExitCode}}'))"
ok "Stop saves every dimension and the container ends with 0"

# 4. Killed by hand: systemd starts it again
api -d '{"action":"start"}' "$B/api/servers/$SRV/action" >/dev/null
wait_for "ping" 180 || fail "Start starts it again"
docker kill "$SRV" >/dev/null
sleep 5
wait_for "ping" 180 || fail "a killed container is started again by systemd"
ok "a container killed by hand is started again by systemd"

# 5. To a service and back
echo "level-seed-marker" > "$D/world/rp-ct-marker"
DEBIAN_FRONTEND=noninteractive apt-get install -y -qq --no-install-recommends openjdk-21-jre-headless >/dev/null 2>&1 \
    || fail "install openjdk-21-jre-headless"
out="$(api -d '{"run_as":"service"}' "$B/api/servers/$SRV/run-as")" || fail "switch to a service: $out"
echo "$out" | grep -q '"run_as":"service"' || fail "switch to a service: $out"
wait_for "ping" 180 || fail "it runs as a service"
systemctl cat "$SRV" | grep -q "docker" && fail "the service unit has no container"
docker inspect "$SRV" >/dev/null 2>&1 && fail "no container is left"
out="$(api -d '{"run_as":"docker"}' "$B/api/servers/$SRV/run-as")" || fail "switch back to Docker: $out"
wait_for "ping" 180 || fail "it runs in Docker again"
[ -f "$D/world/rp-ct-marker" ] || fail "the world is kept"
ok "Run as: to a service and back to Docker, the world kept"

# 6. Delete
api -X DELETE "$B/api/servers/$SRV?keep_world=false" >/dev/null || fail "delete"
wait_for '! docker inspect '$SRV' >/dev/null 2>&1' 60 || fail "the container is removed"
[ ! -f "/etc/systemd/system/$SRV.service" ] || fail "the unit is removed"
ok "Delete removes the container and the unit"
echo "All $pass checks passed."
