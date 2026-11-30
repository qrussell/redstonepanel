#!/bin/bash
# End-to-end test of the world library (1.31): a master (wlm) and a node (wln1), throwaway
# systemd containers on one Docker network, both installing the .deb from dist/. Game servers
# are stand-in Bedrock servers (a bedrock_server script that sleeps), kept stopped; nothing is
# downloaded. Run from the repository root on a machine with Docker, after building the .deb:
#   docker run --rm -v "$PWD:/src:ro" -v "$PWD/dist:/out" ubuntu:24.04 bash /src/packaging/build-deb.sh
#   bash packaging/test/test-world-library.sh          (KEEP=1 leaves the containers running)
set -uo pipefail
export MSYS_NO_PATHCONV=1
HOST_PWD=$(pwd -W 2>/dev/null || pwd)
FAILS=0
NET=rp-worlds-test
IMG=rp-systemd:24.04
ALL="wlm wln1"
PASS_ADMIN='worlds-test-admin-1'        # throwaway accounts inside the test containers only
PASS_USER='worlds-test-user-1'
LIB=/var/backups/redstonepanel/library
ok()   { echo "PASS  $1"; }
bad()  { echo "FAIL  $1"; FAILS=$((FAILS + 1)); }
dx()   { docker exec "$1" bash -c "$2"; }
check(){ local name=$1; shift; if "$@" >/dev/null 2>&1; then ok "$name"; else bad "$name"; fi; }
wait_https() { for _ in $(seq 1 60); do dx "$1" "curl -skf https://127.0.0.1:8443/api/health" >/dev/null 2>&1 && return 0; sleep 1; done; return 1; }
api()  { dx wlm "curl -sk -b /tmp/$1 -X $2 'https://127.0.0.1:8443$3' ${4:+-H 'Content-Type: application/json' -d '$4'}"; }
code() { dx wlm "curl -sk -o /dev/null -w '%{http_code}' -b /tmp/$1 -X $2 'https://127.0.0.1:8443$3' ${4:+-H 'Content-Type: application/json' -d '$4'}"; }
login(){ dx wlm "curl -sk -c /tmp/$1 -H 'Content-Type: application/json' -d '{\"username\":\"$2\",\"password\":\"$3\"}' https://127.0.0.1:8443/api/auth/login" >/dev/null; }
PY=python3; $PY -c 'import json' 2>/dev/null || PY=python
json() { $PY -c "import json,sys; d=json.load(sys.stdin); print($1)"; }

cleanup() {
    [ "${KEEP:-}" = 1 ] && { echo "Containers kept: $ALL (docker rm -f $ALL; docker network rm $NET)"; return; }
    docker rm -f $ALL >/dev/null 2>&1
    docker network rm "$NET" >/dev/null 2>&1
}
trap cleanup EXIT

DEB=${DEB:-$(ls dist/redstonepanel_*_all.deb 2>/dev/null | sort -V | tail -1)}
[ -n "$DEB" ] || { echo "No dist/redstonepanel_*_all.deb: build it first (see the top of this file)."; exit 1; }
echo "=== world library test with $(basename "$DEB")"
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
    ( dx "$c" "apt-get update -qq && DEBIAN_FRONTEND=noninteractive apt-get install -y -qq --no-install-recommends /dist/$(basename "$DEB") zip unzip >/tmp/install.log 2>&1" \
        || { echo "install failed on $c"; dx "$c" "tail -20 /tmp/install.log"; } ) &
done
wait
for c in $ALL; do check "$c: panel installed and running" dx "$c" "systemctl is-active --quiet redstonepanel"; done

dx wlm "echo '$PASS_ADMIN' | redstonepanel add-user admin --role admin && echo '$PASS_USER' | redstonepanel add-user alex --role user" >/dev/null
dx wlm "redstonepanel set-name Main && redstonepanel cluster create Home" >/dev/null
wait_https wlm || bad "wlm: master serves HTTPS"
join=$(dx wlm "redstonepanel cluster join-code" | grep '^rpjoin1:')
out=$(dx wln1 "redstonepanel set-name Basement && redstonepanel join '$join'" 2>&1)
echo "$out" | grep -q "Joined cluster 'Home'" && ok "wln1 joined as Basement" || { bad "wln1 joined"; echo "$out"; }
wait_https wln1 || bad "wln1: back up on HTTPS"
login jar admin "$PASS_ADMIN"
login ujar alex "$PASS_USER"
N1=$(api jar GET /api/cluster/overview | json "[n['id'] for n in d['nodes'] if n['name']=='Basement'][0]")

# --- stand-in Bedrock servers: two on the master (different worlds), one on Basement
mkzip() {   # CONTAINER WORLD-BYTES PORT
    dx "$1" "rm -rf /tmp/srv && mkdir -p /tmp/srv/worlds/Home/db && cd /tmp/srv && printf '#!/bin/sh\nexec sleep infinity\n' > bedrock_server && chmod +x bedrock_server \
        && printf 'server-port=$3\nserver-portv6=$(( $3 + 1 ))\nlevel-name=Home\nserver-name=Island\n' > server.properties \
        && printf '[]' > permissions.json && head -c $2 /dev/urandom > worlds/Home/db/000005.ldb && head -c 300 /dev/urandom > worlds/Home/level.dat \
        && rm -f /tmp/srv.zip && zip -qr /tmp/srv.zip ."
}
import_on() {   # PATH-PREFIX
    dx wlm "curl -sk -b /tmp/jar -F file=@/tmp/srv.zip https://127.0.0.1:8443$1/api/servers/import" | json "d['server']"
}
mkzip wlm 2000000 19140; A=$(import_on "")
mkzip wlm 1000000 19150; B=$(import_on "")
mkzip wlm 1500000 19160; NS=$(import_on "/api/cluster/nodes/$N1/proxy")
[ -n "$A" ] && [ -n "$B" ] && [ -n "$NS" ] && ok "stand-in servers: $A, $B, and $NS on Basement" || bad "stand-in servers ($A $B $NS)"
dx wlm "systemctl stop $A $B"; dx wln1 "systemctl stop $NS"
AWORLD=$(dx wlm "sha256sum < /opt/$A/worlds/Home/db/000005.ldb")
BWORLD=$(dx wlm "sha256sum < /opt/$B/worlds/Home/db/000005.ldb")

# --- who may
[ "$(code ujar GET /api/library)" = 403 ] && ok "a user account can't see the library" || bad "user refused"
[ "$(code ujar POST "/api/servers/$A/library" '{}')" = 403 ] && ok "a user account can't save a world" || bad "user can't save"
[ "$(code jar PUT "/api/cluster/world-library/in/w-0000000000000000?size=1&sha256=$(printf '0%.0s' $(seq 64))")" = 403 ] \
    && ok "browsers never reach the receiving end" || bad "receiving end closed to browsers"
[ "$(dx wln1 "curl -sk -o /dev/null -w '%{http_code}' https://127.0.0.1:8443/api/library")" = 401 ] \
    && ok "a node's library needs a sign-in or the master's token" || bad "node library closed"

# --- Save to library
W1=$(api jar POST "/api/servers/$A/library" '{"name":"Island A","note":"first season"}' | json "d['id']")
[ -n "$W1" ] && ok "saved $A's world to the library ($W1)" || bad "save to library"
check "the archive is root-only" dx wlm "[ \$(stat -c %a $LIB/$W1.tar.gz) = 600 ] && [ \$(stat -c %a /var/backups/redstonepanel) = 700 ]"
[ "$(dx wlm "cd /tmp && rm -rf x && mkdir x && tar -xzf $LIB/$W1.tar.gz -C x && sha256sum < x/world/db/000005.ldb")" = "$AWORLD" ] \
    && ok "the library holds the same world" || bad "library world identical"
api jar GET /api/library | json "[w['name'] for w in d['worlds']] == ['Island A'] and d['worlds'][0]['edition'] == 'bedrock'" | grep -qx True \
    && ok "the Worlds page lists it" || bad "listed"
api jar GET /api/host | json "d['library']['count']" | grep -qx 1 && ok "the dashboard counts it" || bad "dashboard count"

# --- Upload a world (.mcworld)
dx wlm "rm -rf /tmp/mc && mkdir -p /tmp/mc/db && cd /tmp/mc && head -c 300 /dev/urandom > level.dat && head -c 50000 /dev/urandom > db/000007.ldb && rm -f /tmp/Lake.mcworld && zip -qr /tmp/Lake.mcworld ."
W2=$(dx wlm "curl -sk -b /tmp/jar -F file=@/tmp/Lake.mcworld -F note=uploaded https://127.0.0.1:8443/api/library/upload" | json "d['name'] + ' ' + d['id']")
[ "${W2%% *}" = Lake ] && ok "uploaded an .mcworld (named from the file)" || bad "upload ($W2)"
dx wlm "cd /tmp && echo hi > readme.txt && rm -f bad.zip && zip -q bad.zip readme.txt"
[ "$(dx wlm "curl -sk -o /dev/null -w '%{http_code}' -b /tmp/jar -F file=@/tmp/bad.zip https://127.0.0.1:8443/api/library/upload")" = 400 ] \
    && ok "an upload without level.dat is refused" || bad "no level.dat refused"

# --- Download as .mcworld
dx wlm "curl -sk -b /tmp/jar -o /tmp/dl.mcworld https://127.0.0.1:8443/api/library/$W1/zip"
check "Download gives an .mcworld with level.dat at the top" dx wlm "unzip -l /tmp/dl.mcworld | grep -q ' level.dat$'"

# --- Switch world: A's world into B
OUT=$(api jar POST "/api/library/$W1/load" "{\"server\":\"$B\"}")
[ "$(dx wlm "sha256sum < /opt/$B/worlds/Home/db/000005.ldb")" = "$AWORLD" ] && ok "$B now has Island A" || { bad "switch world"; echo "$OUT"; }
PRE=$(echo "$OUT" | json "d['pre_backup']")
check "a backup of $B was taken first" dx wlm "test -f /var/backups/redstonepanel/$B/$PRE"
SAVED=$(echo "$OUT" | json "d['saved']['id']")
[ "$(dx wlm "cd /tmp && rm -rf y && mkdir y && tar -xzf $LIB/$SAVED.tar.gz -C y && sha256sum < y/world/db/000005.ldb")" = "$BWORLD" ] \
    && ok "$B's old world went into the library" || bad "old world kept"
check "the swapped-in world belongs to the game account" dx wlm "[ \$(stat -c %U /opt/$B/worlds/Home/db/000005.ldb) = minecraft ]"
check "$B starts with it" dx wlm "systemctl start $B && sleep 2 && systemctl is-active --quiet $B && systemctl stop $B"

# --- Clusters: copy to Basement, load into Basement's server through the proxy
C=$(api jar POST /api/cluster/world-library/copy "{\"from_member\":\"local\",\"id\":\"$W1\",\"to_member\":\"$N1\"}")
echo "$C" | json "d['to_name']" | grep -qx Basement && ok "copied Island A to Basement" || { bad "copy to node"; echo "$C"; }
[ "$(dx wlm "sha256sum < $LIB/$W1.tar.gz")" = "$(dx wln1 "sha256sum < $LIB/$W1.tar.gz")" ] && ok "Basement's copy is identical" || bad "node copy identical"
api jar POST /api/cluster/world-library/copy "{\"from_member\":\"local\",\"id\":\"$W1\",\"to_member\":\"$N1\"}" | json "d['existed']" | grep -qx True \
    && ok "copying it again changes nothing" || bad "second copy"
api jar GET "/api/cluster/nodes/$N1/proxy/api/library" | json "[w['source_panel'] for w in d['worlds']]" | grep -q Main \
    && ok "the master lists Basement's library (from Main)" || bad "node library through the proxy"
api jar POST "/api/cluster/nodes/$N1/proxy/api/library/$W1/load" "{\"server\":\"$NS\",\"save_current\":false}" >/dev/null
[ "$(dx wln1 "sha256sum < /opt/$NS/worlds/Home/db/000005.ldb")" = "$AWORLD" ] && ok "Basement's $NS now has Island A" || bad "load on node"
W3=$(api jar POST "/api/cluster/nodes/$N1/proxy/api/servers/$NS/library" '{"name":"From Basement"}' | json "d['id']")
api jar POST /api/cluster/world-library/copy "{\"from_member\":\"$N1\",\"id\":\"$W3\",\"to_member\":\"local\"}" >/dev/null
check "a node's world copied back to the master" dx wlm "test -f $LIB/$W3.tar.gz"

# --- Rename, delete
api jar PUT "/api/library/$W1" '{"name":"Island A (season 1)"}' >/dev/null
api jar GET "/api/library/$W1" | json "d['name']" | grep -qx "Island A (season 1)" && ok "renamed" || bad "rename"

# --- Removing a server keeps its world in the library
[ "$(code jar DELETE "/api/servers/$A?keep_world=false&library=true")" = 200 ] && ok "purged $A" || bad "purge"
api jar GET /api/library | json "[w['origin'] for w in d['worlds'] if w.get('source_server') == '$A']" | grep -q removed \
    && ok "its world stayed in the library" || bad "kept on removal"
check "$A's folder is gone" dx wlm "! test -e /opt/$A"
api jar DELETE "/api/library/$SAVED" >/dev/null
check "Delete removes the archive" dx wlm "! test -e $LIB/$SAVED.tar.gz && ! test -e $LIB/$SAVED.json"

echo
[ "$FAILS" = 0 ] && echo "=== world library test: all passed" || echo "=== world library test: $FAILS FAILED"
exit "$FAILS"
