# The RedstonePanel image (1.41): the panel in Docker, for macOS (Docker Desktop, OrbStack), NAS
# boxes, Fedora Silverblue / Bazzite and any machine with Docker. Every game server runs as a
# sibling container through the Docker socket. Plan: docs/design/docker.md, Part 2.
# Guide: docs/guide/guides/run-the-panel-in-docker.md
#
# Build from the top of the repository:
#   docker build -f packaging/docker/Dockerfile --build-arg RP_VERSION=1.41.0 -t redstonepanel .
#
# The same Python files as the .deb, on Debian's own Python packages (no pip), like the .deb.
FROM debian:trixie-slim

ARG RP_VERSION=dev
ENV RP_PLATFORM=container \
    RP_VERSION=${RP_VERSION} \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    DOCKER_HOST=unix:///var/run/docker.sock

RUN apt-get update \
 && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
      python3 python3-fastapi python3-starlette python3-uvicorn python3-websockets python3-python-multipart \
      python3-paramiko libpam0g openssl ca-certificates curl wget jq unzip rsync openssh-client git \
      iproute2 procps tini docker-cli tzdata \
 && rm -rf /var/lib/apt/lists/* \
 # The game account: a fixed id, so the files on the data volume keep their owner across images
 && groupadd --system --gid 25565 minecraft \
 && useradd --system --uid 25565 --gid 25565 --home-dir /nonexistent --shell /usr/sbin/nologin minecraft \
 && groupadd --system redstonepanel

COPY main.py run.py https_redirect.py /usr/share/redstonepanel/
COPY core /usr/share/redstonepanel/core
COPY static /usr/share/redstonepanel/static
COPY debian/changelog /usr/share/redstonepanel/debian/changelog
COPY packaging/redstonepanel /usr/sbin/redstonepanel

LABEL org.opencontainers.image.title="RedstonePanel" \
      org.opencontainers.image.description="Web panel to run Minecraft servers, each in its own container" \
      org.opencontainers.image.source="https://github.com/qrussell/redstonepanel" \
      org.opencontainers.image.licenses="MIT" \
      org.opencontainers.image.version="${RP_VERSION}"

# Everything the panel keeps: its settings, the servers, their backups (one volume)
VOLUME /var/lib/redstonepanel
EXPOSE 8080 8443
ENTRYPOINT ["/usr/bin/tini", "--", "/usr/bin/python3", "/usr/share/redstonepanel/run.py"]
CMD ["container-start"]
