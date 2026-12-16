# Java images for servers that run in Docker or Podman (1.40, docs/design/docker.md).
#
# This file is never built. The panel reads the FROM lines below to know which image runs each
# Java version, pinned by digest, and Dependabot's docker updates keep the digests current
# between panel releases (.github/dependabot.yml). One line per Java major, named javaN.
# Only Docker's official eclipse-temurin images (amd64 and arm64) belong here.

FROM docker.io/library/eclipse-temurin:8-jre@sha256:cba57bb506447fab0e462a01b9ef71b511a0c5cd182c5b05834702daa23cebff AS java8
FROM docker.io/library/eclipse-temurin:11-jre@sha256:018cce17ccb96115bcdaa2d6d463d776a9342801825f5e60fe55d8adbed3eb95 AS java11
FROM docker.io/library/eclipse-temurin:17-jre@sha256:7b3f930567d8ba7b2abb76dda6a57a4ee8d626e561358e59913dd10a86284acf AS java17
FROM docker.io/library/eclipse-temurin:21-jre@sha256:29a28010cbba870b62ada5c495c258393aef8476c9ba886059de4901024bbd6b AS java21
FROM docker.io/library/eclipse-temurin:25-jre@sha256:daac5882d913911e9e6a8636545b89fa774963a97a2f18f57825d288246ff15a AS java25
