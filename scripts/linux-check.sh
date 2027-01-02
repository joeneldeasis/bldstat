#!/bin/sh
# Checks, tests and builds the project inside the bldstat-linux image.
# Usage: scripts/linux-check.sh [glibc|musl]
# Leaves the program in dist/linux-MODE. Runs offline, using the packages your own `blood check` already fetched and verified.
set -eu

mode=${1:-glibc}
root=$(CDPATH='' cd -- "$(dirname -- "$0")/.." && pwd)
packages="${BLOOD_PKG_CACHE:-${XDG_CACHE_HOME:-$HOME/.cache}/blood/v1/pkgs}"
[ -d "$packages" ] || { echo "linux-check: run 'blood check' here first to fetch packages" >&2; exit 1; }
mkdir -p "$root/dist"
# Docker hides /proc/interrupts unless told not to.
# The mounts test mounts filesystems of its own, which takes SYS_ADMIN.
exec docker run --rm --security-opt systempaths=unconfined --security-opt apparmor=unconfined --cap-add SYS_ADMIN -e MODE="$mode" -e BLOOD_CPU=generic \
    -v "$root":/repo:ro -v "$packages":/packages:ro -v "bldstat-cache-$mode":/root/.cache -v "$root/dist":/out \
    -e BLOOD_OFFLINE=1 -e BLOOD_PKG_CACHE=/tmp/packages bldstat-linux sh -euc '
    mkdir -p /work/dist
    cp -r /packages /tmp/packages
    cp -r /repo/src /repo/native /repo/scripts /repo/package.blood /repo/package.lock /work/
    cd /work
    if [ "$MODE" = musl ]; then
        blood build bldstat.main --target "$(uname -m)-unknown-linux-musl" -o dist/bldstat
    else
        blood check
        blood lint
        blood lint --dead --entry bldstat.main
        blood test
        blood build bldstat.main -o dist/bldstat
    fi
    ln -s bldstat dist/bstat
    file dist/bldstat
    dist/bldstat --version
    dist/bstat --help | grep "^Usage: bstat"
    mkdir -p "/out/linux-$MODE"
    cp dist/bldstat "/out/linux-$MODE/"
    scripts/compare.sh "$PWD/dist/bstat"
    scripts/compare-sysstat.py dist/bstat
    scripts/compare-sar.py dist/bstat
    scripts/live-check.py dist/bstat
    scripts/history-check.py dist/bstat
    scripts/terminal-test.py dist/bstat
    scripts/mounts-test.py dist/bstat
'
