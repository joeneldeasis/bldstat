#!/bin/sh
# Packs a built program into a release archive in dist/release.
# Usage: scripts/package.sh PROGRAM PLATFORM     e.g. scripts/package.sh dist/bldstat macos-arm64
set -eu
program=${1:?usage: scripts/package.sh PROGRAM PLATFORM}
platform=${2:?usage: scripts/package.sh PROGRAM PLATFORM}
root=$(CDPATH='' cd -- "$(dirname -- "$0")/.." && pwd)
version=$(sed -n 's/^ *version: "\(.*\)"$/\1/p' "$root/package.blood")
name=bldstat-$version-$platform
# The temporary folder is left for the system to clear.
work=$(mktemp -d)
mkdir -p "$work/$name/third-party" "$root/dist/release"
cp "$program" "$work/$name/bldstat"
ln -s bldstat "$work/$name/bstat"
for f in packaging/install.sh packaging/uninstall.sh LICENSE THIRD-PARTY-NOTICES.md README.md CHANGELOG.md; do
    cp "$root/$f" "$work/$name/"
done
cp -R "$root/completions" "$root/man" "$root/packaging/timers" "$work/$name/"
cp -R "$root/third-party/blood" "$work/$name/third-party/"
# Keep the builder's account name out of the archive, and macOS's ._ files too.
if tar --version | grep -q GNU; then owner="--owner=0 --group=0 --numeric-owner"; else owner="--no-xattrs --uid 0 --gid 0 --uname root --gname root"; fi
# shellcheck disable=SC2086
COPYFILE_DISABLE=1 tar $owner -C "$work" -czf "$root/dist/release/$name.tar.gz" "$name"
echo "dist/release/$name.tar.gz"
