#!/usr/bin/env bash
# 1.42 and 1.43 on a Linux panel (the .deb) with Docker: import a Minecraft container, and manage
# another in place, then Undo. Run as root on a test machine (or the systemd test container) where
# the panel is installed and Docker runs:
#   bash packaging/test/test-takeover.sh SERVER_JAR IMAGE
# SERVER_JAR: a vanilla server.jar (1.21.11). IMAGE: a Java 21 image whose name says "minecraft"
# (it stands in for itzg/minecraft-server; e.g. eclipse-temurin:21-jre tagged
# rp-stand/minecraft-server:java21). The stand-ins run real vanilla servers as user 1000 from a
# volume, with RCON, published on 25570 and 25571. The test makes panel user tk-admin.
# Changes the machine: only test containers, volumes and servers it removes again.
set -euo pipefail
JAR="${1:?server.jar}"
IMAGE="${2:?image}"
B=http://127.0.0.1:8080
J="Content-Type: application/json"
O="Origin: $B"
CK="$(mktemp)"
pass=0
ok() { pass=$((pass + 1)); echo "ok $pass - $*"; }
fail() { echo "not ok - $*"; tail -20 /var/log/redstonepanel/panel.log 2>/dev/null || true; exit 1; }
api() { curl -fsS -b "$CK" -H "$J" -H "$O" "$@"; }
cleanup() {
    for s in minecraft-survival minecraft-creative; do
        curl -s -b "$CK" -H "$O" -X DELETE "$B/api/servers/$s?keep_world=true" >/dev/null 2>&1 || true
    done
    docker rm -f survival creative >/dev/null 2>&1 || true
    docker volume rm mc-survival mc-creative >/dev/null 2>&1 || true
    rm -f "$CK"
}
trap cleanup EXIT
cleanup
id -u 1000 >/dev/null 2>&1 || useradd -u 1000 -m tkuser

stand_in() {   # name volume host-port
    docker volume create "$2" >/dev/null
    local d; d="$(docker volume inspect "$2" --format '{{.Mountpoint}}')"
    cp "$JAR" "$d/server.jar"
    printf 'eula=true\n' > "$d/eula.txt"
    printf 'server-port=25565\nenable-rcon=true\nrcon.port=25575\nrcon.password=tk-%s-rcon\nmotd=%s\nonline-mode=false\nlevel-name=world\n' "$1" "$1" > "$d/server.properties"
    chown -R 1000:1000 "$d"
    docker run -d --name "$1" --restart unless-stopped -p "$3:25565" -v "$2:/data" -w /data --user 1000:1000 \
        --label com.docker.compose.project=tk --label "com.docker.compose.service=$1" \
        -e EULA=TRUE -e TYPE=VANILLA -e VERSION=1.21.11 "$IMAGE" java -Xmx768M -jar server.jar nogui >/dev/null
}
stand_in survival mc-survival 25570
stand_in creative mc-creative 25571
for _ in $(seq 120); do docker logs creative 2>&1 | grep 'Done (' >/dev/null && docker logs survival 2>&1 | grep 'Done (' >/dev/null && break; sleep 2; done
docker logs survival 2>&1 | grep 'Done (' >/dev/null || { docker logs survival | tail; fail "the stand-ins start"; }
ok "two stand-in Minecraft containers run (vanilla 1.21.11, user 1000, ports 25570 and 25571)"

echo 'Takeover-test-pw-1' | redstonepanel add-user tk-admin >/dev/null 2>&1 || true
curl -fs -c "$CK" -H "$J" -H "$O" -d '{"username":"tk-admin","password":"Takeover-test-pw-1"}' "$B/api/auth/login" >/dev/null \
    || fail "sign in"
ok "signed in"

found="$(api "$B/api/containers/found")"
read -r SID CID < <(echo "$found" | python3 -c '
import json, sys
d = json.load(sys.stdin)
rows = {c["name"]: c for c in d["containers"]}
for n, port in (("survival", 25570), ("creative", 25571)):
    c = rows[n]
    assert (c["type"], c["version"], c["port"], c["can_import"], c["can_manage"]) == ("Vanilla", "1.21.11", port, True, True), c
    assert c["compose"]["project"] == "tk", c
print(rows["survival"]["id"], rows["creative"]["id"])') || fail "found: $found"
ok "Found lists both, with type, version, published port, Compose project, Import and Manage in place"

# --- 1.43: manage survival in place -----------------------------------------------------------
out="$(curl -sS -b "$CK" -H "$J" -H "$O" -d "{\"runtime\":\"docker\",\"id\":\"$SID\"}" "$B/api/containers/found/manage")"
echo "$out" | grep -q '"name":"minecraft-survival"' || fail "manage: $out"
systemctl is-active -q minecraft-survival || fail "its unit runs"
[ "$(docker inspect survival --format '{{.State.Running}} {{.HostConfig.RestartPolicy.Name}}')" = "true no" ] \
    || fail "the container runs under the unit, restart policy no"
mountpoint -q /opt/minecraft-survival || fail "its data is mounted at /opt/minecraft-survival"
[ "$(stat -c %u /opt/minecraft-survival/server.properties)" = 1000 ] || fail "its files keep their owner"
ok "managed in place: unit runs the same container, restart no, data bind-mounted, owner kept"

SINCE="$(docker inspect survival --format '{{.State.StartedAt}}')"
for _ in $(seq 90); do docker logs --since "$SINCE" survival 2>&1 | grep 'Done (' >/dev/null && break; sleep 2; done
(cd /usr/share/redstonepanel && python3 -c 'from core import takeover; print("rcon host:", takeover.rcon_host("/opt/minecraft-survival"))')
reply="$(api -d '{"message":"/list"}' "$B/api/servers/minecraft-survival/chat" || true)"
echo "$reply" | grep -qi "players online" || fail "RCON at the container's address: $reply"
ok "console command over RCON at the container's address"

api "$B/api/servers" | python3 -c '
import json, sys
d = json.load(sys.stdin)
d = d if isinstance(d, list) else d["servers"]
s = {x["name"]: x for x in d}["minecraft-survival"]
assert s["run_as"] == "adopted" and s["adopted"]["container"] == "survival" and s["status"] == "online", s' \
    || fail "the dashboard shows it"
ok "the dashboard shows it online, managed in place"

code="$(curl -s -o /tmp/tk-body -w '%{http_code}' -b "$CK" -H "$J" -H "$O" -d '{"loader":"paper"}' "$B/api/servers/minecraft-survival/update")"
[ "$code" = 400 ] && grep -q "TYPE or VERSION" /tmp/tk-body || fail "update refused ($code $(cat /tmp/tk-body))"
ok "Update is refused: the image decides"

api -X POST "$B/api/servers/minecraft-survival/backups" >/dev/null || fail "Back up now"
for _ in $(seq 60); do ls /var/backups/redstonepanel/minecraft-survival/*.tar.gz >/dev/null 2>&1 && break; sleep 2; done
ls /var/backups/redstonepanel/minecraft-survival/*.tar.gz >/dev/null 2>&1 || fail "a backup is made"
ok "a backup of it is made"

api -d '{"action":"stop"}' "$B/api/servers/minecraft-survival/action" >/dev/null || fail "Stop"
for _ in $(seq 60); do [ "$(docker inspect survival --format '{{.State.Running}}')" = false ] && break; sleep 2; done
[ "$(docker inspect survival --format '{{.State.Running}}')" = false ] || fail "Stop stops the container"
systemctl start minecraft-survival
for _ in $(seq 30); do [ "$(docker inspect survival --format '{{.State.Running}}')" = true ] && break; sleep 1; done
[ "$(docker inspect survival --format '{{.State.Running}}')" = true ] || fail "Start starts it"
ok "Stop and Start act on the container"

# Compose replaced it: same data volume, new container
docker rm -f survival >/dev/null
docker run -d --name survival --restart unless-stopped -p 25570:25565 -v mc-survival:/data -w /data --user 1000:1000 \
    --label com.docker.compose.project=tk --label com.docker.compose.service=survival \
    -e EULA=TRUE -e TYPE=VANILLA -e VERSION=1.21.11 "$IMAGE" java -Xmx768M -jar server.jar nogui >/dev/null
NEW="$(docker inspect survival --format '{{.Id}}')"
(cd /usr/share/redstonepanel && python3 -c 'from core import takeover; print(takeover.watch())') >/dev/null
grep -q "start -a $NEW" /etc/systemd/system/minecraft-survival.service || fail "re-attached to the replaced container"
[ "$(docker inspect survival --format '{{.HostConfig.RestartPolicy.Name}}')" = no ] || fail "its restart policy set again"
ok "a replaced container (Compose up) is attached to again, restart policy no again"

out="$(api -X POST "$B/api/containers/adopted/minecraft-survival/undo")" || fail "undo"
! systemctl cat minecraft-survival >/dev/null 2>&1 || fail "the unit is gone"
mountpoint -q /opt/minecraft-survival && fail "the mount is gone"
[ -e /opt/minecraft-survival ] && fail "the empty mount point is gone"
[ "$(docker inspect survival --format '{{.HostConfig.RestartPolicy.Name}}')" = unless-stopped ] || fail "restart policy back"
docker volume inspect mc-survival >/dev/null && [ -f "$(docker volume inspect mc-survival --format '{{.Mountpoint}}')/server.jar" ] \
    || fail "its data untouched"
ok "Undo: unit and mount gone, restart policy back, the container and its data untouched"

# --- 1.42: import creative ------------------------------------------------------------------
api -d "{\"runtime\":\"docker\",\"id\":\"$CID\",\"run_as\":\"docker\"}" "$B/api/containers/found/import" >/dev/null || fail "import"
for _ in $(seq 300); do
    st="$(api "$B/api/containers/found/job" | python3 -c 'import json,sys; print((json.load(sys.stdin)["job"] or {}).get("state"))')"
    [ "$st" != running ] && break; sleep 2
done
api "$B/api/containers/found/job" | python3 -c '
import json, sys
j = json.load(sys.stdin)["job"]
assert j["state"] == "done" and j["server"] == "minecraft-creative", j' || fail "import: $(api "$B/api/containers/found/job")"
grep -q "motd=creative" /opt/minecraft-creative/server.properties || fail "settings copied"
grep -q "server-port=25571" /opt/minecraft-creative/server.properties || fail "on the published port"
[ "$(stat -c %U /opt/minecraft-creative/server.properties)" = minecraft ] || fail "given to the game account"
[ "$(docker inspect creative --format '{{.State.Running}} {{.HostConfig.RestartPolicy.Name}}')" = "false no" ] \
    || fail "old container stopped, restart no"
for _ in $(seq 60); do systemctl is-active -q minecraft-creative && break; sleep 2; done
systemctl is-active -q minecraft-creative || fail "the imported server runs"
ok "Import (as a Docker server of the panel's): copied, on port 25571, minecraft's, running; the old one stopped, restart no"

echo "All $pass checks passed."
