#!/bin/sh
# Installs a release archive into a new temporary folder, tries it, and uninstalls it again.
# The temporary folder is left for the system to clear.
# Usage: scripts/install-test.sh ARCHIVE
set -eu
archive=${1:?usage: scripts/install-test.sh ARCHIVE}
work=$(mktemp -d)
export HOME="$work/home" XDG_CONFIG_HOME="$work/home/.config" XDG_STATE_HOME="$work/home/.local/state"
mkdir -p "$XDG_CONFIG_HOME/bldstat" "$work/unpacked"
echo 'refresh_seconds = 2' > "$XDG_CONFIG_HOME/bldstat/config.toml"
tar -xzf "$archive" -C "$work/unpacked"
from=$(echo "$work"/unpacked/bldstat-*)
p=$work/prefix
fail() { echo "install-test: $1" >&2; exit 1; }

"$from/install.sh" --prefix "$p" >/dev/null
[ "$("$p/bin/bstat" --version)" = "$("$p/bin/bldstat" --version)" ] || fail "bstat and bldstat differ"
for command in "disk -h" "df -h" "mem -h" "free -h" "net --iflist" "--once"; do
    # shellcheck disable=SC2086
    "$p/bin/bstat" $command >/dev/null || fail "'bstat $command' failed"
done
"$from/install.sh" --prefix "$p" >/dev/null || fail "installing again failed"
# The timer runs this copy, and is not switched on.
if [ "$(uname -s)" = Darwin ]; then
    plutil -lint -s "$p/share/bldstat/com.bldstat.record.plist" || fail "the launchd file is not valid"
    grep -qF "<string>$p/bin/bldstat</string>" "$p/share/bldstat/com.bldstat.record.plist" || fail "the launchd file runs something else"
    [ ! -e "$HOME/Library/LaunchAgents/com.bldstat.record.plist" ] || fail "the timer was switched on"
else
    unit=$(find "$p" -name bldstat-record.service)
    grep -qF "ExecStart=\"$p/bin/bldstat\" record" "$unit" || fail "the systemd service runs something else"
    if command -v systemd-analyze >/dev/null; then systemd-analyze verify "$unit" "${unit%.service}.timer" || fail "systemd refuses the timer"; fi
fi
# As root, history goes to the real /var/log, so it is tried only where there is none.
kept=$XDG_STATE_HOME/bldstat
if [ "$(id -u)" = 0 ]; then kept=/var/log/bldstat; fi
record=no
if [ "$(id -u)" != 0 ] || [ ! -e "$kept" ]; then
    record=yes
    "$p/bin/bstat" record || fail "'bstat record' failed"
    sleep 2 # Samples are a second apart at least.
    "$p/bin/bstat" record || fail "recording twice failed"
    "$p/bin/bstat" -u -f >/dev/null || fail "saved history cannot be read"
    "$p/bin/bstat" net -s >/dev/null || fail "saved traffic cannot be read"
fi
"$p/share/doc/bldstat/uninstall.sh" >/dev/null
left=$(find "$p" ! -type d)
[ -z "$left" ] || fail "left behind: $left"
[ -f "$XDG_CONFIG_HOME/bldstat/config.toml" ] || fail "settings were removed"
if [ "$record" = yes ]; then
    [ -f "$kept/traffic.json" ] || fail "history was removed"
    "$from/install.sh" --prefix "$p" >/dev/null
    "$p/share/doc/bldstat/uninstall.sh" --remove-history >/dev/null
    [ ! -e "$kept" ] || fail "history was left behind"
fi

# Someone else's programs must survive.
printf '#!/bin/sh\necho other\n' > "$p/bin/bstat"
chmod +x "$p/bin/bstat"
"$from/install.sh" --prefix "$p" >/dev/null 2>"$work/said"
grep -q 'left alone' "$work/said" || fail "no warning about the other bstat"
[ "$("$p/bin/bstat")" = other ] || fail "replaced another program's bstat"
"$from/uninstall.sh" --prefix "$p" >/dev/null
[ "$("$p/bin/bstat")" = other ] || fail "removed another program's bstat"
cp "$p/bin/bstat" "$p/bin/bldstat"
if "$from/install.sh" --prefix "$p" >/dev/null 2>&1; then fail "replaced another program's bldstat"; fi
if "$from/uninstall.sh" --prefix "$p" >/dev/null 2>&1; then fail "uninstalled another program's bldstat"; fi
[ "$("$p/bin/bldstat")" = other ] || fail "changed another program's bldstat"
echo "install-test: ok"
