"""The panel image's side of the platform layer (1.41): Linux inside a container, without systemd.

The panel runs in its own container (packaging/docker) with the Docker socket mounted, and every
game server is a sibling container started through that socket. The panel keeps writing the
same unit files it writes on Linux (under its data volume); services.py reads them and does what
they say with Docker, and runs the panel's own schedules (backups, restarts, opening hours, map
drawing, update checks) itself. Plan: docs/design/docker.md, Part 2.

Everything that is plain Linux (addresses, accounts, file ownership, certificates) is the Linux
side's own code, re-exported here.
"""
