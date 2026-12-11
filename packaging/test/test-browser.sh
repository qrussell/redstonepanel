#!/bin/bash
# Browser smoke test: the panel's web pages in Chromium, failing on any JavaScript error
# (packaging/test/test-browser.py says what it opens). One throwaway systemd container installs
# the .deb from dist/ with two stand-in Bedrock servers (bedrock_server scripts that sleep, one
# running, one stopped), so nothing big is downloaded. Playwright runs on this machine.
# Run from the repository root on a machine with Docker and Python Playwright
# (pip install playwright && python3 -m playwright install --with-deps chromium), after building the .deb:
#   docker run --rm -v "$PWD:/src:ro" -v "$PWD/dist:/out" ubuntu:24.04 bash /src/packaging/build-deb.sh
#   bash packaging/test/test-browser.sh      (KEEP=1 leaves the container running)
set -uo pipefail
export MSYS_NO_PATHCONV=1
HOST_PWD=$(pwd -W 2>/dev/null || pwd)
C=rp-browser
IMG=${IMG:-rp-systemd:24.04}
PASS_ADMIN='browser-test-admin-1'      # a throwaway account inside the test container only
dx()   { docker exec "$C" bash -c "$1"; }
wait_http() { for _ in $(seq 1 90); do dx "curl -sf http://127.0.0.1:8080/api/health" >/dev/null 2>&1 && return 0; sleep 1; done; return 1; }
PY=python3; $PY -c 'import json' 2>/dev/null || PY=python

cleanup() {
    [ "${KEEP:-}" = 1 ] && { echo "Container kept: $C (docker rm -f $C)"; return; }
    docker rm -f "$C" >/dev/null 2>&1
}
trap cleanup EXIT

DEB=${DEB:-$(ls dist/redstonepanel_*_all.deb 2>/dev/null | sort -V | tail -1)}
[ -n "$DEB" ] || { echo "No dist/redstonepanel_*_all.deb: build it first (see the top of this file)."; exit 1; }
echo "=== Browser smoke test with $(basename "$DEB")"
docker build -q -t "$IMG" packaging/test >/dev/null
docker rm -f "$C" >/dev/null 2>&1
docker run -d --privileged --cgroupns=private --name "$C" -v "$HOST_PWD/dist:/dist:ro" "$IMG" >/dev/null
sleep 3
dx "apt-get update -qq && DEBIAN_FRONTEND=noninteractive apt-get install -y -qq --no-install-recommends /dist/$(basename "$DEB") zip screen curl iproute2 >/tmp/install.log 2>&1" \
    || { echo "install failed"; dx "tail -20 /tmp/install.log"; exit 1; }
wait_http || { echo "the panel didn't start"; exit 1; }
dx "echo '$PASS_ADMIN' | redstonepanel add-user admin --role admin" >/dev/null
dx "curl -s -c /tmp/jar -H 'Content-Type: application/json' -d '{\"username\":\"admin\",\"password\":\"$PASS_ADMIN\"}' http://127.0.0.1:8080/api/auth/login" >/dev/null
for n in 1 2; do
    dx "rm -rf /tmp/srv && mkdir -p /tmp/srv/worlds/Home/db && cd /tmp/srv && printf '#!/bin/sh\nexec sleep infinity\n' > bedrock_server && chmod +x bedrock_server \
        && printf 'server-name=Island $n\nserver-port=1914$n\nserver-portv6=1915$n\nlevel-name=Home\n' > server.properties \
        && printf '[]' > permissions.json && rm -f /tmp/srv.zip && zip -qr /tmp/srv.zip ."
    S=$(dx "curl -s -b /tmp/jar -F file=@/tmp/srv.zip http://127.0.0.1:8080/api/servers/import" | $PY -c "import json,sys; print(json.load(sys.stdin).get('server',''))")
    echo "    stand-in server: $S"
    [ "$n" = 1 ] && dx "curl -s -b /tmp/jar -H 'Content-Type: application/json' -d '{\"action\":\"start\"}' http://127.0.0.1:8080/api/servers/$S/action" >/dev/null
done
IP=$(docker inspect -f '{{range .NetworkSettings.Networks}}{{.IPAddress}}{{end}}' "$C")
$PY packaging/test/test-browser.py "http://$IP:8080" admin "$PASS_ADMIN"
RC=$?
[ "$RC" = 0 ] || dx "journalctl -u redstonepanel --no-pager -n 80 | grep -E 'Traceback|Error|  File' | tail -40"
exit "$RC"
