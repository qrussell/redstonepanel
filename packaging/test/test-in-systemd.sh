#!/bin/bash
# Runs one of the test scripts that expect to be run as root on a test machine with the panel
# installed, inside a fresh systemd container (packaging/test/Dockerfile), the way CI runs them.
#   bash packaging/test/test-in-systemd.sh bedrock-containers|takeover|containers|migration|world-map
# Needs: docker, and dist/redstonepanel_*_all.deb (build it as packaging/build-deb.sh says).
#
#   bedrock-containers  1.42: a stand-in Bedrock server switched into a Docker container and back
#   takeover            1.42/1.43: a Minecraft container managed in place, Undo, and Import; uses a
#                       real vanilla 1.21.11 server.jar from Mojang and eclipse-temurin:21-jre
#   containers          1.40: Java servers made in Docker containers on the .deb (test-containers.sh)
#   migration           an old /opt install moved to the .deb (deploy/migrate-to-deb.sh)
#   world-map           1.30: the world map drawn and served through the join site (test-world-map.sh)
#
# Docker runs inside the container with the vfs storage driver (works on any host). Podman is
# tested by hand (Superman): nested rootful Podman needs more than a CI runner gives reliably.
set -euo pipefail
cd "$(dirname "$0")/../.."
WHAT="${1:?which test: bedrock-containers, takeover, containers, migration or world-map}"
C="rp-ci-$WHAT"
IMG=rp-systemd:24.04
HOST_PWD=$(pwd -W 2>/dev/null || pwd)
dx() { docker exec "$C" bash -c "$1"; }
cleanup() { docker rm -f "$C" >/dev/null 2>&1 || true; }
trap cleanup EXIT

DEB=${DEB:-$(ls dist/redstonepanel_*_all.deb 2>/dev/null | sort -V | tail -1)}
[ -n "$DEB" ] || { echo "No dist/redstonepanel_*_all.deb: build it first (see packaging/build-deb.sh)."; exit 1; }
docker build -q -t "$IMG" packaging/test >/dev/null
cleanup
docker run -d --privileged --cgroupns=private --name "$C" \
    -v "$HOST_PWD:/src:ro" -v "$HOST_PWD/dist:/dist:ro" "$IMG" >/dev/null
for _ in $(seq 1 60); do
    state=$(dx "systemctl is-system-running" 2>/dev/null || true)
    case "$state" in running|degraded) break ;; esac
    sleep 1
done

if [ "$WHAT" = migration ]; then
    dx "bash /src/packaging/test/test-migration.sh"      # installs the old style and the .deb itself
    exit $?
fi

echo "=== installing $(basename "$DEB"), Docker and the test tools"
dx "apt-get update -qq && DEBIAN_FRONTEND=noninteractive apt-get install -y -qq --no-install-recommends \
    /dist/$(basename "$DEB") docker.io screen zip unzip jq curl python3 iproute2 ca-certificates >/tmp/install.log 2>&1" \
    || { dx "tail -30 /tmp/install.log"; exit 1; }
dx "mkdir -p /etc/docker && echo '{\"storage-driver\": \"vfs\"}' > /etc/docker/daemon.json && systemctl restart docker"
for _ in $(seq 1 60); do dx "docker info >/dev/null 2>&1" && break; sleep 1; done
for _ in $(seq 1 60); do dx "curl -sf http://127.0.0.1:8080/api/health >/dev/null" && break; sleep 1; done

case "$WHAT" in
    bedrock-containers)
        dx "cd /src && bash packaging/test/test-bedrock-containers.sh docker" ;;
    takeover)
        dx "set -e; cd /tmp
            m=\$(curl -fsS https://piston-meta.mojang.com/mc/game/version_manifest_v2.json \
                | python3 -c 'import json,sys; print([v[\"url\"] for v in json.load(sys.stdin)[\"versions\"] if v[\"id\"] == \"1.21.11\"][0])')
            j=\$(curl -fsS \"\$m\" | python3 -c 'import json,sys; print(json.load(sys.stdin)[\"downloads\"][\"server\"][\"url\"])')
            curl -fsS -o /tmp/server.jar \"\$j\"
            docker pull -q eclipse-temurin:21-jre >/dev/null
            docker tag eclipse-temurin:21-jre rp-stand/minecraft-server:java21"
        dx "cd /src && bash packaging/test/test-takeover.sh /tmp/server.jar rp-stand/minecraft-server:java21" ;;
    containers)
        dx "cd /src && bash packaging/test/test-containers.sh" ;;
    world-map)
        dx "cd /src && bash packaging/test/test-world-map.sh" ;;
    *)
        echo "Unknown test: $WHAT"; exit 2 ;;
esac
