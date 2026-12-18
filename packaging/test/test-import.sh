#!/usr/bin/env bash
# 1.42: importing a Minecraft container the panel didn't make, end to end, with the panel image on
# this machine's Docker.
#   bash packaging/test/test-import.sh [IMAGE]
# Starts the panel the way the Linux Compose file does, makes a stand-in for a Minecraft container
# (a volume with server.properties, a world and a link out of it; TYPE/VERSION like the
# itzg/minecraft-server image; port 25566 published; restart unless-stopped), checks the panel
# finds it, imports it (stop, copy, the panel's own vanilla jar, start on 25566, restart policy
# no), and checks a container it can't import (unknown TYPE) is started again with nothing left.
# Needs: docker (Engine 26 or later), curl, python3, ports 8080, 25566 and 25575 free.
set -euo pipefail
cd "$(dirname "$0")/../.."
IMAGE="${1:-}"
NAME=rp-import-test
VOL=rp-import-test
SRC=rp-import-src
SRC2=rp-import-src2
FAKE=rp-test/minecraft-server:import-test
B=http://127.0.0.1:8080
CK="$(mktemp)"
pass=0
ok() { pass=$((pass + 1)); echo "ok $pass - $*"; }
fail() { echo "not ok - $*"; docker logs "$NAME" 2>&1 | tail -30; exit 1; }
cleanup() {
    docker rm -f -v "$NAME" rp-import-mc rp-import-odd minecraft-rp-import-mc >/dev/null 2>&1 || true
    docker volume rm "$VOL" "$SRC" "$SRC2" >/dev/null 2>&1 || true
    docker rmi "$FAKE" >/dev/null 2>&1 || true
    rm -f "$CK"
}
trap cleanup EXIT
cleanup

if [ -z "$IMAGE" ]; then
    IMAGE=redstonepanel:test
    docker build -q -f packaging/docker/Dockerfile --build-arg RP_VERSION=test -t "$IMAGE" . >/dev/null
    ok "image built"
fi

# The stand-in: the panel's image under a Minecraft-looking name, sleeping; its data on a volume
docker tag "$IMAGE" "$FAKE"
for v in "$SRC" "$SRC2"; do
    docker run --rm --entrypoint sh -v "$v":/data "$IMAGE" -c '
        mkdir -p /data/world && printf "server-port=25565\nlevel-name=world\nmotd=imported\n" > /data/server.properties
        head -c 4096 /dev/urandom > /data/world/level.dat && ln -s /etc/passwd /data/escape
        ln -s world/level.dat /data/inside && chown -R 1000:1000 /data' >/dev/null
done
docker run -d --name rp-import-mc --restart unless-stopped -p 25566:25565 -v "$SRC":/data \
    -e EULA=TRUE -e TYPE=VANILLA -e VERSION=1.21.11 --entrypoint sleep "$FAKE" infinity >/dev/null
docker run -d --name rp-import-odd --restart unless-stopped -v "$SRC2":/data \
    -e EULA=TRUE -e TYPE=MOHIST -e VERSION=1.20.1 --entrypoint sleep "$FAKE" infinity >/dev/null
ok "two Minecraft-looking containers running"

# shellcheck disable=SC2086
docker run -d --name "$NAME" --network host -e RP_SELF="$NAME" ${RP_TEST_DOCKER_ARGS:-} \
    -v "$VOL":/var/lib/redstonepanel -v /var/run/docker.sock:/var/run/docker.sock "$IMAGE" >/dev/null
for _ in $(seq 60); do curl -fs -o /dev/null "$B/static/login.html" && break; sleep 1; done
curl -fs -o /dev/null "$B/static/login.html" || fail "the panel answers on 8080"
PW="$(docker logs "$NAME" 2>&1 | sed -n 's/.*Password: //p' | head -1)"
curl -fs -c "$CK" -H 'Content-Type: application/json' -d "{\"username\":\"admin\",\"password\":\"$PW\"}" \
    "$B/api/auth/login" >/dev/null || fail "admin signs in"
ok "the panel is up and admin signs in"
api() { curl -fsS -b "$CK" -H 'Content-Type: application/json' "$@"; }

found="$(api "$B/api/containers/found")"
ID="$(echo "$found" | python3 -c '
import json, sys
d = json.load(sys.stdin)
rows = {c["name"]: c for c in d["containers"]}
c = rows["rp-import-mc"]
assert (c["type"], c["version"], c["port"], c["running"], c["can_import"]) == ("Vanilla", "1.21.11", 25566, True, True), c
assert c["data"]["volume"] == "rp-import-src" and c["restart"] == "unless-stopped", c
assert "rp-import-test" not in rows, "the panel lists itself"
print(c["id"])')" || fail "found: $found"
ODD="$(echo "$found" | python3 -c 'import json,sys; print([c["id"] for c in json.load(sys.stdin)["containers"] if c["name"] == "rp-import-odd"][0])')"
ok "Found lists the container: Vanilla 1.21.11 on its published port 25566"

api -d "{\"runtime\":\"docker\",\"id\":\"$ID\"}" "$B/api/containers/found/preview" | python3 -c '
import json, sys
d = json.load(sys.stdin)
assert d["size"] and d["size"] >= 4096 and d["free"] and d["enough"], d' || fail "preview"
ok "preview: size and free space"

wait_job() {
    for _ in $(seq 450); do
        job="$(api "$B/api/containers/found/job")"
        state="$(echo "$job" | python3 -c 'import json,sys; print((json.load(sys.stdin)["job"] or {}).get("state"))')"
        [ "$state" != "running" ] && break
        sleep 2
    done
    echo "$job"
}

api -d "{\"runtime\":\"docker\",\"id\":\"$ID\",\"run_as\":\"service\"}" "$B/api/containers/found/import" >/dev/null \
    || fail "import starts"
job="$(wait_job)"
echo "$job" | python3 -c '
import json, sys
j = json.load(sys.stdin)["job"]
assert j["state"] == "done" and j["server"] == "minecraft-rp-import-mc", j' || fail "import: $job"
ok "imported as minecraft-rp-import-mc"

for _ in $(seq 90); do
    api "$B/api/servers" | python3 -c '
import json, sys
d = json.load(sys.stdin)
d = d if isinstance(d, list) else d["servers"]
s = {x["name"]: x for x in d}["minecraft-rp-import-mc"]
assert s["status"] == "online" and str(s["port"]) == "25566", s' 2>/dev/null && break
    sleep 2
done
api "$B/api/servers" | python3 -c '
import json, sys
d = json.load(sys.stdin)
d = d if isinstance(d, list) else d["servers"]
s = {x["name"]: x for x in d}["minecraft-rp-import-mc"]
assert s["status"] == "online" and str(s["port"]) == "25566", s' || fail "the new server runs on 25566"
ok "the new server runs, on port 25566"

D=/var/lib/redstonepanel/servers/minecraft-rp-import-mc
docker exec "$NAME" sh -c "test -f $D/server.jar && test -f $D/world/level.dat && test -L $D/inside \
    && ! test -e $D/escape && ! test -L $D/escape && grep -q motd=imported $D/server.properties \
    && [ \"\$(stat -c %u $D/world/level.dat)\" = 25565 ]" || fail "the copy"
ok "the copy: world and settings kept, the panel's server.jar, the link out of it dropped, owned by the game account"

# Podman before 5.1 has no `update --restart`: the container keeps its policy (the result says so)
old_podman="$(docker version --format '{{.Server.Version}} {{json .Server.Components}}' 2>/dev/null \
    | python3 -c 'import sys; v, _, c = sys.stdin.read().partition(" "); n = [int(x) for x in v.split(".")[:2] if x.isdigit()]; print("yes" if "Podman" in c and n < [5, 1] else "")')"
want="false no"; [ -n "$old_podman" ] && want="false unless-stopped"
[ "$(docker inspect rp-import-mc --format '{{.State.Running}} {{.HostConfig.RestartPolicy.Name}}')" = "$want" ] \
    || fail "the old container is stopped with restart policy no ($want on Podman before 5.1)"
docker volume inspect "$SRC" >/dev/null || fail "its volume is kept"
ok "the old container is stopped, restart policy no, kept with its volume"

api "$B/api/containers/found" | python3 -c '
import json, sys
d = json.load(sys.stdin)
assert "rp-import-mc" not in [c["name"] for c in d["containers"]]
assert d["imported"][0]["server"] == "minecraft-rp-import-mc"' || fail "it moves to the imported list"
ok "it moves to the imported list"

api -d "{\"runtime\":\"docker\",\"id\":\"$ODD\"}" "$B/api/containers/found/import" >/dev/null || fail "second import starts"
job="$(wait_job)"
echo "$job" | python3 -c '
import json, sys
j = json.load(sys.stdin)["job"]
assert j["state"] == "failed" and "MOHIST" in j["error"], j' || fail "unknown type: $job"
[ "$(docker inspect rp-import-odd --format '{{.State.Running}} {{.HostConfig.RestartPolicy.Name}}')" = "true unless-stopped" ] \
    || fail "the container is running again, as it was"
docker exec "$NAME" sh -c 'ls -A /var/lib/redstonepanel/servers' | grep '^\.rp-import-' >/dev/null && fail "nothing is left behind"
ok "a type the panel can't install: refused, the container running again as it was, nothing left behind"

echo "All $pass checks passed."
