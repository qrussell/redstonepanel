#!/usr/bin/env bash
# 1.41: the panel image, end to end, on this machine's Docker.
#   bash packaging/test/test-image.sh [IMAGE]
# Builds the image from this checkout (unless IMAGE is given), starts the panel the way the
# Linux Compose file does (host network, one volume, the Docker socket), signs in with the first
# account it prints, makes a vanilla Java server (its own container), talks to it over RCON, backs
# it up, restarts the panel (the server keeps running), stops the server, then checks the Mac
# socket filter refuses a container that mounts a folder of the machine. Cleans up after itself.
# Needs: docker (Engine 26 or later), curl, python3, ports 8080 and 25565-25575 free.
set -euo pipefail
cd "$(dirname "$0")/../.."
IMAGE="${1:-}"
NAME=rp-image-test
VOL=rp-image-test
FILTER_DIR="$(mktemp -d)"
B=http://127.0.0.1:8080
CK="$(mktemp)"
pass=0
ok() { pass=$((pass + 1)); echo "ok $pass - $*"; }
fail() { echo "not ok - $*"; docker logs "$NAME" 2>&1 | tail -30; exit 1; }
cleanup() {
    docker rm -f "$NAME" rp-image-filter minecraft-java >/dev/null 2>&1 || true
    docker volume rm "$VOL" >/dev/null 2>&1 || true
    rm -rf "$FILTER_DIR" "$CK"
}
trap cleanup EXIT
cleanup

if [ -z "$IMAGE" ]; then
    IMAGE=redstonepanel:test
    docker build -q -f packaging/docker/Dockerfile --build-arg RP_VERSION=test -t "$IMAGE" . >/dev/null
    ok "image built"
fi

# RP_TEST_DOCKER_ARGS: more `docker run` options for the panel (a proxy in a sandbox)
# shellcheck disable=SC2086
docker run -d --name "$NAME" --network host -e RP_SELF="$NAME" ${RP_TEST_DOCKER_ARGS:-} \
    -v "$VOL":/var/lib/redstonepanel -v /var/run/docker.sock:/var/run/docker.sock "$IMAGE" >/dev/null
for _ in $(seq 60); do curl -fs -o /dev/null "$B/static/login.html" && break; sleep 1; done
curl -fs -o /dev/null "$B/static/login.html" || fail "the panel answers on 8080"
ok "the panel answers on 8080"

PW="$(docker logs "$NAME" 2>&1 | sed -n 's/.*Password: //p' | head -1)"
[ -n "$PW" ] || fail "the first start prints the admin password"
docker logs "$NAME" 2>&1 | grep -q "login.html#first=" || fail "the first start prints a choose-your-password link"
ok "first start: account admin, password and link in the log"
curl -fs -c "$CK" -H 'Content-Type: application/json' -d "{\"username\":\"admin\",\"password\":\"$PW\"}" \
    "$B/api/auth/login" >/dev/null || fail "admin signs in"
ok "admin signs in"
api() { curl -fsS -b "$CK" -H 'Content-Type: application/json' "$@"; }

info="$(api "$B/api/containers")"
echo "$info" | python3 -c 'import json,sys; d=json.load(sys.stdin); assert d["image_only"] and d["docker"]["usable"] and not d["podman"]["usable"], d' \
    || fail "/api/containers says Docker only"
ok "/api/containers: the image runs servers in Docker only"

api -d '{"edition":"Java","loader":"vanilla","version":"1.21.11","advanced":{"heap":"1G"}}' \
    "$B/api/servers/deploy" -m 900 | grep -q '"name":"minecraft-java"' || fail "a Java server is made"
ok "a vanilla Java server is made"
mount="$(docker inspect minecraft-java --format '{{json .HostConfig.Mounts}}')"
echo "$mount" | grep -q '"Subpath":"servers/minecraft-java"' || fail "its folder is a sub-path of the panel's volume ($mount)"
[ "$(docker inspect minecraft-java --format '{{.Config.User}}')" = "25565:25565" ] || fail "it runs as the game account"
ok "its container mounts only its own folder, as the game account"

for _ in $(seq 120); do docker logs minecraft-java 2>&1 | grep -q 'Done (' && break; sleep 2; done
docker logs minecraft-java 2>&1 | grep -q 'Done (' || fail "the server finishes starting"
state="$(api "$B/api/servers" | python3 -c 'import json,sys; d=json.load(sys.stdin); d=d if isinstance(d,list) else d["servers"]; print([s["status"] for s in d if s["name"]=="minecraft-java"][0])')"
[ "$state" = online ] || fail "the panel shows it online ($state)"
ok "the server is online"

api -d '{"message":"/list"}' "$B/api/servers/minecraft-java/chat" >/dev/null || true      # sets RCON up, restarts
for _ in $(seq 60); do
    out="$(api -d '{"message":"/list"}' "$B/api/servers/minecraft-java/chat" || true)"
    echo "$out" | grep -q 'players online' && break; sleep 3
done
echo "$out" | grep -q 'players online' || fail "RCON answers ($out)"
ok "RCON answers from the panel"

api -X POST -d '{}' "$B/api/servers/minecraft-java/backups" -m 300 | grep -q 'manual.tar.gz' || fail "a backup is made"
ok "a backup is made"

started="$(docker inspect minecraft-java --format '{{.State.StartedAt}}')"
docker restart "$NAME" >/dev/null
sleep 2
for _ in $(seq 60); do curl -fs -o /dev/null "$B/static/login.html" && break; sleep 1; done
[ "$(docker inspect minecraft-java --format '{{.State.StartedAt}}')" = "$started" ] || fail "the server kept running"
docker logs "$NAME" 2>&1 | tail -5 | grep -q "Password:" && fail "no second admin on a restart"
ok "the panel restarts; the server keeps running"

curl -fs -c "$CK" -H 'Content-Type: application/json' -d "{\"username\":\"admin\",\"password\":\"$PW\"}" "$B/api/auth/login" >/dev/null
api -d '{"action":"stop"}' "$B/api/servers/minecraft-java/action" >/dev/null || fail "stop"
[ "$(docker inspect minecraft-java --format '{{.State.Running}}')" = false ] || fail "the container stopped"
docker logs minecraft-java 2>&1 | grep -q 'Saving chunks\|ThreadedAnvilChunkStorage' || fail "the world was saved on stop"
ok "stop saves the world and stops the container"

docker run -d --name rp-image-filter --network none -v /var/run/docker.sock:/var/run/docker.sock \
    -v "$FILTER_DIR":/run/rp-docker "$IMAGE" socket-filter >/dev/null
for _ in $(seq 20); do [ -S "$FILTER_DIR/docker.sock" ] && break; sleep 0.5; done
export DOCKER_HOST="unix://$FILTER_DIR/docker.sock"
docker ps -q >/dev/null || fail "the filter passes docker ps"
{ docker create -v /etc:/x "$IMAGE" true 2>&1 || true; } | grep -q "socket filter" || fail "the filter refuses a folder mount"
{ docker create --privileged "$IMAGE" true 2>&1 || true; } | grep -q "socket filter" || fail "the filter refuses --privileged"
{ docker exec rp-image-filter true 2>&1 || true; } | grep -q "socket filter" || fail "the filter refuses exec"
unset DOCKER_HOST
ok "the Mac socket filter passes the panel's calls and refuses the rest"

echo "All $pass passed."
