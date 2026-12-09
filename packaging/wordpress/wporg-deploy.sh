#!/bin/sh
# Optional: publish a plugin version to WordPress.org SVN (packaging/wordpress/RELEASING.md).
#   packaging/wordpress/wporg-deploy.sh X.Y.Z
# Needs svn, python3 and unzip. Builds the --wporg zip from this checkout, which must be at the released commit.
set -eu
V="${1:?usage: wporg-deploy.sh X.Y.Z}"
SLUG=redstonepanel-community
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
WORK="${WPORG_WORK:-$(mktemp -d)}"
SVN_URL="https://plugins.svn.wordpress.org/$SLUG"

python3 "$ROOT/packaging/build-wordpress.py" --wporg "$WORK/dist" >/dev/null
grep -q "^Stable tag: $V\$" "$ROOT/packaging/wordpress/$SLUG/readme.txt" || { echo "readme.txt Stable tag is not $V" >&2; exit 1; }

svn checkout -q --depth immediates "$SVN_URL" "$WORK/svn"
svn update -q --set-depth infinity "$WORK/svn/trunk" "$WORK/svn/assets"
svn update -q --set-depth immediates "$WORK/svn/tags"
[ -e "$WORK/svn/tags/$V" ] && { echo "tags/$V already exists on WordPress.org" >&2; exit 1; }

rm -rf "$WORK/unzip" && mkdir "$WORK/unzip" && unzip -q "$WORK/dist/wporg/$SLUG.zip" -d "$WORK/unzip"
find "$WORK/svn/trunk" -mindepth 1 -maxdepth 1 ! -name .svn -exec rm -rf {} +
cp -R "$WORK/unzip/$SLUG/." "$WORK/svn/trunk/"
find "$ROOT/packaging/wordpress/.wordpress-org" -maxdepth 1 \( -name '*.png' -o -name '*.jpg' -o -name '*.gif' -o -name '*.svg' \) -exec cp {} "$WORK/svn/assets/" \;

cd "$WORK/svn"
svn add -q --force trunk assets
svn status | awk '/^!/ {print $2}' | xargs -r svn rm -q
svn copy -q trunk "tags/$V"
svn status
printf 'Commit RedstonePanel Community %s to WordPress.org? [y/N] ' "$V"
read -r ok
[ "$ok" = y ] || { echo "Not committed. Working copy: $WORK/svn"; exit 0; }
svn commit -m "RedstonePanel Community $V" --username "${WPORG_USER:-qrussell}"
