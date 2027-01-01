#!/bin/sh
# Installs bldstat and its short name, bstat, from this folder.
# Usage: ./install.sh [--prefix DIR]     (default: /usr/local for root, otherwise ~/.local)
set -eu

here=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
if [ "$(id -u)" = 0 ]; then prefix=/usr/local; else prefix=$HOME/.local; fi
while [ $# -gt 0 ]; do
    case $1 in
        --prefix) prefix=${2:?install: --prefix needs a folder}; shift 2 ;;
        --prefix=*) prefix=${1#--prefix=}; shift ;;
        -h|--help) sed -n '2,3s/^# //p' "$0"; exit 0 ;;
        *) echo "install: unknown option '$1'" >&2; exit 2 ;;
    esac
done
case $prefix in /?*) ;; *) echo "install: --prefix needs a full path" >&2; exit 2 ;; esac

bin=$prefix/bin
program=$bin/bldstat
# Never replace a program that is not ours.
if [ -e "$program" ] || [ -L "$program" ]; then
    case $("$program" --version 2>/dev/null || true) in
        "bldstat "*) ;;
        *) echo "install: $program exists and is not bldstat; nothing was changed" >&2; exit 1 ;;
    esac
fi
"$here/bldstat" --version >/dev/null || { echo "install: this download does not run on this machine" >&2; exit 1; }

put() {
    mkdir -p "$(dirname -- "$2")"
    # A name no one can guess, so that no one can put a link there first.
    new=$(mktemp "$2.XXXXXX")
    cat "$1" > "$new"
    chmod "$3" "$new"
    mv -f "$new" "$2"
}
put "$here/bldstat" "$program" 755
put "$here/man/bldstat.1" "$prefix/share/man/man1/bldstat.1" 644
put "$here/completions/bldstat.bash" "$prefix/share/bash-completion/completions/bldstat" 644
put "$here/completions/_bldstat" "$prefix/share/zsh/site-functions/_bldstat" 644
put "$here/completions/bldstat.fish" "$prefix/share/fish/vendor_completions.d/bldstat.fish" 644
for f in LICENSE THIRD-PARTY-NOTICES.md third-party/blood/LICENSE third-party/blood/THIRD-PARTY-NOTICES.md third-party/blood/UNICODE-LICENSE.txt; do
    put "$here/$f" "$prefix/share/doc/bldstat/$f" 644
done
put "$here/uninstall.sh" "$prefix/share/doc/bldstat/uninstall.sh" 755

# The timer that records history is put in place but never switched on.
timer() {
    # The program's path, with the characters that sed would read as its own made plain.
    path=$(printf '%s' "$program" | sed 's/[\\&|]/\\&/g')
    mkdir -p "$(dirname -- "$2")"
    new=$(mktemp "$2.XXXXXX")
    sed "s|@PROGRAM@|$path|" "$here/timers/$1" > "$new"
    chmod 644 "$new"
    mv -f "$new" "$2"
}
if [ "$(uname -s)" = Darwin ]; then
    plist=$prefix/share/bldstat/com.bldstat.record.plist
    timer com.bldstat.record.plist "$plist"
else
    if [ "$(id -u)" = 0 ]; then units=$prefix/lib/systemd/system; else units=$prefix/share/systemd/user; fi
    timer bldstat-record.service "$units/bldstat-record.service"
    timer bldstat-record.timer "$units/bldstat-record.timer"
fi

link=$bin/bstat
short=yes
if [ -L "$link" ] && [ "$(readlink "$link")" = bldstat ]; then
    : # Already ours.
elif [ -e "$link" ] || [ -L "$link" ]; then
    short=no
    echo "install: $link belongs to something else, so it was left alone; use 'bldstat' instead" >&2
else
    other=$(command -v bstat 2>/dev/null || true)
    [ -z "$other" ] || echo "install: note: another bstat is at $other; your PATH decides which one runs" >&2
    ln -s bldstat "$link"
fi
# A file already at the short name that is not a link is someone else's.
short_name() { if [ -L "$2" ] || [ ! -e "$2" ]; then ln -sf "$1" "$2"; fi; }
if [ "$short" = yes ]; then
    short_name bldstat.1 "$prefix/share/man/man1/bstat.1"
    short_name bldstat "$prefix/share/bash-completion/completions/bstat"
    short_name bldstat.fish "$prefix/share/fish/vendor_completions.d/bstat.fish"
fi

echo "Installed $("$program" --version) in $prefix"
case :$PATH: in *":$bin:"*) ;; *) echo "Add $bin to your PATH to run it by name." ;; esac
echo "History and daily traffic totals need a sample every five minutes. To switch that on:"
if [ "$(uname -s)" = Darwin ]; then
    if [ "$(id -u)" = 0 ]; then agents=/Library/LaunchDaemons domain=system; else agents=$HOME/Library/LaunchAgents domain=gui/$(id -u); fi
    echo "  mkdir -p '$agents' && cp '$plist' '$agents/'"
    echo "  launchctl bootstrap $domain '$agents/com.bldstat.record.plist'"
elif [ "$(id -u)" = 0 ]; then
    echo "  systemctl daemon-reload && systemctl enable --now '$units/bldstat-record.timer'"
else
    echo "  systemctl --user daemon-reload && systemctl --user enable --now bldstat-record.timer"
fi
echo "To remove bldstat: $prefix/share/doc/bldstat/uninstall.sh"
