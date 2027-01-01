#!/bin/sh
# Builds the bldstat-linux Docker image. The toolchain is downloaded here rather than in the
# build, because container DNS is not always dependable.
set -eu

here=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
case "$(docker version --format '{{.Server.Arch}}')" in
    arm64) arch=arm64 ;;
    amd64) arch=x86_64 ;;
    *) echo "linux-image: unsupported Docker architecture" >&2; exit 1 ;;
esac
archive="blood-0.0.30-linux-$arch.tar.gz"
cache="${XDG_CACHE_HOME:-$HOME/.cache}/bldstat/linux-$arch"
mkdir -p "$cache"
if [ ! -f "$cache/$archive" ]; then
    curl -fsSL --retry 3 --connect-timeout 15 --speed-limit 10000 --speed-time 30 -o "$cache/$archive.part" \
        "https://github.com/anomalyco/blood/releases/download/v0.0.30/$archive"
    mv "$cache/$archive.part" "$cache/$archive"
fi
docker build -t bldstat-linux -f "$here/linux.Dockerfile" --build-context "archive=$cache" "$here"
