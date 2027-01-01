#!/bin/sh
# Installs the Blood toolchain this project pins into DIR, after checking its SHA-256.
# Usage: scripts/install-blood.sh DIR
# Set BLOOD_ARCHIVE to an archive you already downloaded to skip the download, not the check.
set -eu

version=0.0.30
dest=${1:?usage: install-blood.sh DIR}
here=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)

case "$(uname -s)-$(uname -m)" in
    Linux-x86_64) platform=linux-x86_64 ;;
    Linux-aarch64 | Linux-arm64) platform=linux-arm64 ;;
    Darwin-arm64) platform=macos-arm64 ;;
    *) echo "install-blood: no Blood build for $(uname -s) $(uname -m)" >&2; exit 1 ;;
esac

archive="blood-$version-$platform.tar.gz"
want=$(awk -v f="$archive" '$2 == f { print $1 }' "$here/blood.sha256")
[ -n "$want" ] || { echo "install-blood: no checksum recorded for $archive" >&2; exit 1; }

tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
if [ -n "${BLOOD_ARCHIVE:-}" ]; then
    cp "$BLOOD_ARCHIVE" "$tmp/$archive"
else
    curl -fsSL --retry 3 --connect-timeout 15 --speed-limit 10000 --speed-time 30 -o "$tmp/$archive" \
        "https://github.com/anomalyco/blood/releases/download/v$version/$archive"
fi

if command -v sha256sum >/dev/null 2>&1; then
    got=$(sha256sum "$tmp/$archive" | cut -d' ' -f1)
else
    got=$(shasum -a 256 "$tmp/$archive" | cut -d' ' -f1)
fi
[ "$got" = "$want" ] || { echo "install-blood: checksum mismatch for $archive" >&2; exit 1; }

mkdir -p "$dest"
tar -xzf "$tmp/$archive" -C "$dest"
"$dest/blood" --version
