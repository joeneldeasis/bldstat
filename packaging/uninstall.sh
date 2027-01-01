#!/bin/sh
# Removes what install.sh put in place. Settings and history are kept, unless --remove-history is given.
# Usage: uninstall.sh [--prefix DIR] [--remove-history]     (default: where this script is installed)
set -eu

here=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
prefix=${here%/share/doc/bldstat}
forget=no
while [ $# -gt 0 ]; do
    case $1 in
        --prefix) prefix=${2:?uninstall: --prefix needs a folder}; shift 2 ;;
        --prefix=*) prefix=${1#--prefix=}; shift ;;
        --remove-history) forget=yes; shift ;;
        -h|--help) sed -n '2,3s/^# //p' "$0"; exit 0 ;;
        *) echo "uninstall: unknown option '$1'" >&2; exit 2 ;;
    esac
done
case $prefix in /?*) ;; *) echo "uninstall: --prefix needs a full path" >&2; exit 2 ;; esac
case $("$prefix/bin/bldstat" --version 2>/dev/null || true) in
    "bldstat "*) ;;
    *) echo "uninstall: no bldstat in $prefix/bin; nothing was changed" >&2; exit 1 ;;
esac

# A timer that runs this copy is switched off first, or it would fail every five minutes.
if [ "$(uname -s)" = Darwin ]; then
    if [ "$(id -u)" = 0 ]; then agents=/Library/LaunchDaemons domain=system; else agents=$HOME/Library/LaunchAgents domain=gui/$(id -u); fi
    plist=$agents/com.bldstat.record.plist
    if [ -f "$plist" ] && grep -qF "<string>$prefix/bin/bldstat</string>" "$plist"; then
        launchctl bootout "$domain/com.bldstat.record" 2>/dev/null || true
        rm -f "${agents:?}/com.bldstat.record.plist"
    fi
    rm -f "${prefix:?}/share/bldstat/com.bldstat.record.plist"
    rmdir "$prefix/share/bldstat" 2>/dev/null || true
else
    if [ "$(id -u)" = 0 ]; then units=$prefix/lib/systemd/system scope=--system; else units=$prefix/share/systemd/user scope=--user; fi
    # Only when systemd reads the timer from this copy.
    loaded=$(systemctl "$scope" show -p FragmentPath bldstat-record.timer 2>/dev/null || true)
    if [ "$loaded" = "FragmentPath=$units/bldstat-record.timer" ]; then systemctl "$scope" disable --now bldstat-record.timer 2>/dev/null || true; fi
    rm -f "${units:?}/bldstat-record.timer"
    rm -f "${units:?}/bldstat-record.service"
fi

# The short names go only if they are links to bldstat.
unlink_ours() { if [ -L "$1" ] && [ "$(readlink "$1")" = "$2" ]; then unlink "$1"; fi; }
unlink_ours "$prefix/bin/bstat" bldstat
unlink_ours "$prefix/share/man/man1/bstat.1" bldstat.1
unlink_ours "$prefix/share/bash-completion/completions/bstat" bldstat
unlink_ours "$prefix/share/fish/vendor_completions.d/bstat.fish" bldstat.fish

# Each file is named in full, and an empty prefix stops the script.
rm -f "${prefix:?}/bin/bldstat"
rm -f "${prefix:?}/share/man/man1/bldstat.1"
rm -f "${prefix:?}/share/bash-completion/completions/bldstat"
rm -f "${prefix:?}/share/zsh/site-functions/_bldstat"
rm -f "${prefix:?}/share/fish/vendor_completions.d/bldstat.fish"
rm -f "${prefix:?}/share/doc/bldstat/LICENSE"
rm -f "${prefix:?}/share/doc/bldstat/THIRD-PARTY-NOTICES.md"
rm -f "${prefix:?}/share/doc/bldstat/third-party/blood/LICENSE"
rm -f "${prefix:?}/share/doc/bldstat/third-party/blood/THIRD-PARTY-NOTICES.md"
rm -f "${prefix:?}/share/doc/bldstat/third-party/blood/UNICODE-LICENSE.txt"
rm -f "${prefix:?}/share/doc/bldstat/uninstall.sh"

# Our own folders go only when empty.
doc=$prefix/share/doc/bldstat
rmdir "$doc/third-party/blood" "$doc/third-party" "$doc" 2>/dev/null || true
echo "Removed bldstat from $prefix"
settings=${XDG_CONFIG_HOME:-$HOME/.config}/bldstat
if [ -d "$settings" ]; then echo "Your settings in $settings were kept."; fi
if [ "$(id -u)" = 0 ]; then history=/var/log/bldstat; else history=${XDG_STATE_HOME:-$HOME/.local/state}/bldstat; fi
if [ ! -d "$history" ]; then exit 0; fi
if [ "$forget" = no ]; then echo "Your history in $history was kept."; exit 0; fi
# Only files with the names bldstat gives them; the folder goes when that empties it.
for f in "${history:?}"/[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9].jsonl "${history:?}"/[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9].jsonl.gz; do
    if [ -f "$f" ]; then rm -f "$f"; fi
done
rm -f "${history:?}/traffic.json"
rm -f "${history:?}/traffic.json.damaged"
rm -f "${history:?}/.history.lock"
if rmdir "$history" 2>/dev/null; then echo "Removed the history in $history"; else echo "Removed the history in $history; other files there were kept."; fi
