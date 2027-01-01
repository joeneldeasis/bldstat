#!/bin/sh
# Removes what install.sh put in place. Your settings in ~/.config/bldstat are kept.
# Usage: uninstall.sh [--prefix DIR]     (default: where this script is installed)
set -eu

here=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
prefix=${here%/share/doc/bldstat}
while [ $# -gt 0 ]; do
    case $1 in
        --prefix) prefix=${2:?uninstall: --prefix needs a folder}; shift 2 ;;
        --prefix=*) prefix=${1#--prefix=}; shift ;;
        -h|--help) sed -n '2,3s/^# //p' "$0"; exit 0 ;;
        *) echo "uninstall: unknown option '$1'" >&2; exit 2 ;;
    esac
done
case $prefix in /?*) ;; *) echo "uninstall: --prefix needs a full path" >&2; exit 2 ;; esac
case $("$prefix/bin/bldstat" --version 2>/dev/null || true) in
    "bldstat "*) ;;
    *) echo "uninstall: no bldstat in $prefix/bin; nothing was changed" >&2; exit 1 ;;
esac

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
