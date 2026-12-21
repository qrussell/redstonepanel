#!/usr/bin/env bash
# 1.42: a Bedrock server in a Docker and a Podman container on a Linux panel (the .deb). Run as root
# on a test machine (or the systemd test container) where the panel, screen and the runtimes are
# installed and running:
#   bash packaging/test/test-bedrock-containers.sh docker podman
# The Bedrock server is a stand-in (a bash script named bedrock_server) that answers typed commands
# and only saves its world on `stop`, like Bedrock Dedicated Server, so nothing is downloaded but the
# panel's pinned container image. A real Bedrock server is tested by hand. The test makes panel user
# bc-admin. Changes the machine: only the server it imports and removes again, and the image.
set -euo pipefail
RUNTIMES=("${@:-docker}")
B=http://127.0.0.1:8080
J="Content-Type: application/json"
O="Origin: $B"
CK="$(mktemp)"
SRV=minecraft-bedrock
D=/opt/$SRV
pass=0
ok() { pass=$((pass + 1)); echo "ok $pass - $*"; }
fail() { echo "not ok - $*"; tail -20 /var/log/redstonepanel/panel.log 2>/dev/null || true; exit 1; }
api() { curl -fsS -b "$CK" -H "$J" -H "$O" "$@"; }
cleanup() {
    curl -s -b "$CK" -H "$O" -X DELETE "$B/api/servers/$SRV?keep_world=false" >/dev/null 2>&1 || true
    rm -rf /tmp/bc-srv /tmp/bc-srv.zip "$CK"
}
trap cleanup EXIT
saves() { cat "$D/worlds/Home/db/SAVES" 2>/dev/null || echo 0; }
logged() { tr -d '\r' < "$D/server.log" 2>/dev/null | grep -c -- "$1" || true; }
wait_for() { for _ in $(seq "$2"); do eval "$1" && return 0; sleep 1; done; return 1; }

echo 'Bedrock-containers-pw-1' | redstonepanel add-user bc-admin --role admin >/dev/null 2>&1 || true
curl -fs -c "$CK" -H "$J" -H "$O" -d '{"username":"bc-admin","password":"Bedrock-containers-pw-1"}' "$B/api/auth/login" >/dev/null \
    || fail "sign in"

# --- a stand-in Bedrock server: answers each line on its console, saves (SAVES + 1) and logs
# "Quit correctly" only on `stop`; a signal ends it without saving, like the real one
rm -rf /tmp/bc-srv && mkdir -p /tmp/bc-srv/worlds/Home/db
cat > /tmp/bc-srv/bedrock_server <<'EOF'
#!/bin/bash
echo "[INFO] Version: 1.0.0.1"
echo "[INFO] Running as uid $(id -u), libraries from ${LD_LIBRARY_PATH:-nowhere}"
echo "[INFO] Server started."
while read -r line; do
    echo "console: $line"
    if [ "$line" = stop ]; then
        echo "[INFO] Server stop requested."
        sleep 2
        n=$(cat worlds/Home/db/SAVES 2>/dev/null || echo 0)
        echo $((n + 1)) > worlds/Home/db/SAVES
        echo "Quit correctly"
        exit 0
    fi
done
sleep infinity
EOF
(cd /tmp/bc-srv && chmod +x bedrock_server && printf 'server-port=19150\nserver-portv6=19151\nlevel-name=Home\nserver-name=Island\n' > server.properties \
    && printf '[]' > permissions.json && zip -qr /tmp/bc-srv.zip .)
name="$(curl -fsS -b "$CK" -H "$O" -F file=@/tmp/bc-srv.zip "$B/api/servers/import" | python3 -c 'import json,sys; print(json.load(sys.stdin)["server"])')"
[ "$name" = "$SRV" ] || fail "import ($name)"
api -d '{"action":"start"}' "$B/api/servers/$SRV/action" >/dev/null
wait_for '[ "$(logged "Server started")" -ge 1 ]' 40 || fail "the imported stand-in starts as a service"
ok "a stand-in Bedrock server runs as a service"

before_starts=1
for rt in "${RUNTIMES[@]}"; do
    out="$(curl -sS -b "$CK" -H "$J" -H "$O" -d "{\"run_as\":\"$rt\"}" "$B/api/servers/$SRV/run-as")"
    echo "$out" | grep -q "\"run_as\":\"$rt\"" || fail "switch to $rt: $out"
    saved=$(saves)
    [ "$saved" -ge 1 ] || fail "the switch stopped it with its own stop (saved $saved times)"
    grep -q "start -ai $SRV\|$rt run --rm --replace" /etc/systemd/system/$SRV.service || fail "the unit runs the container under screen"
    before_starts=$((before_starts + 1))
    wait_for "[ \"\$(logged 'Server started')\" -ge $before_starts ]" 90 || { tail -5 "$D/server.log"; journalctl -u $SRV -n 20 --no-pager; fail "it starts in $rt"; }
    [ "$($rt inspect $SRV --format '{{.State.Running}}')" = true ] || fail "its $rt container runs"
    tr -d '\r' < "$D/server.log" | grep -q "Running as uid $(id -u minecraft), libraries from \." || fail "it runs as the minecraft account with LD_LIBRARY_PATH=."
    systemctl is-active -q $SRV || fail "its unit is active"
    ok "$rt: switched on Maintenance > Run as; saved on the way; runs in its container as minecraft"

    api -d '{"message":"/say hello from the panel"}' "$B/api/servers/$SRV/chat" >/dev/null || true
    wait_for '[ "$(logged "console: say hello from the panel")" -ge 1 ]' 15 || fail "a console command reaches it"
    ok "$rt: console commands reach it (root's screen session around the container's stdin)"

    s=$(saves)
    api -d '{"action":"stop"}' "$B/api/servers/$SRV/action" >/dev/null
    wait_for '! systemctl is-active -q '$SRV 120 || fail "Stop stops it"
    [ "$(saves)" = $((s + 1)) ] || fail "Stop saves the world first (saves $s -> $(saves))"
    [ "$(logged "Quit correctly")" -ge 1 ] || fail "Quit correctly in its log"
    ok "$rt: Stop types stop, the world is saved, the container ends"

    api -d '{"action":"start"}' "$B/api/servers/$SRV/action" >/dev/null
    before_starts=$((before_starts + 1))
    wait_for "[ \"\$(logged 'Server started')\" -ge $before_starts ]" 90 || fail "Start starts it again"
    s=$(saves)
    systemctl restart $SRV
    before_starts=$((before_starts + 1))
    wait_for "[ \"\$(logged 'Server started')\" -ge $before_starts ]" 90 || fail "it starts after systemctl restart"
    [ "$(saves)" = $((s + 1)) ] || fail "systemctl restart (backups, updates, shutdown) saves too"
    ok "$rt: Start, and a restart by systemd also saves first"

    api "$B/api/servers" | python3 -c '
import json, sys
d = json.load(sys.stdin)
d = d if isinstance(d, list) else d["servers"]
s = {x["name"]: x for x in d}["'$SRV'"]
assert s["run_as"] == "'$rt'" and s["edition"] == "Bedrock" and s["status"] == "online", s' || fail "the dashboard shows it"
    ok "$rt: the dashboard shows it online, Bedrock, in $rt"
done

out="$(curl -sS -b "$CK" -H "$J" -H "$O" -d '{"run_as":"service"}' "$B/api/servers/$SRV/run-as")"
echo "$out" | grep -q '"run_as":"service"' || fail "back to a service: $out"
before_starts=$((before_starts + 1))
wait_for "[ \"\$(logged 'Server started')\" -ge $before_starts ]" 60 || fail "it starts as a service again"
grep -q "^User=minecraft" /etc/systemd/system/$SRV.service || fail "its unit is a service again"
[ "$(stat -c %U "$D/server.log")" = minecraft ] || fail "its folder belongs to minecraft again"
api -d '{"message":"/say back home"}' "$B/api/servers/$SRV/chat" >/dev/null || true
wait_for '[ "$(logged "console: say back home")" -ge 1 ]' 15 || fail "console as a service"
for rt in "${RUNTIMES[@]}"; do
    ! "$rt" inspect $SRV >/dev/null 2>&1 || fail "no $rt container is left"
done
ok "back to a service: the folder is the minecraft account's, its console works, no container left"
echo "PASS: $pass checks"
