#!/bin/sh
# Runs bstat beside the real df and free on this Linux machine and reports any difference.
# Usage: scripts/compare.sh PATH-TO-BSTAT
set -u
bstat=${1:?usage: scripts/compare.sh PATH-TO-BSTAT}
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
failed=0
checks=0

# Trailing blanks are the one layout difference allowed.
squeeze() { sed 's/[[:space:]]*$//'; }

same() {
    tool=$1 ours=$2
    shift 2
    checks=$((checks + 1))
    # Free space can change between the two runs, so a difference must persist to count.
    for _ in 1 2 3 4 5 6 7 8 9 10; do
        "$tool" "$@" 2>/dev/null | squeeze > "$work/theirs"
        "$bstat" "$ours" "$@" 2>/dev/null | squeeze > "$work/ours"
        cmp -s "$work/theirs" "$work/ours" && return
        sleep 0.2
    done
    failed=$((failed + 1))
    echo "DIFFERENT: $tool $*"
    diff "$work/theirs" "$work/ours" | head -12
}

# Ubuntu patches its df to hide devtmpfs and squashfs, which GNU df shows, so both leave them out.
for options in "" -h -H -k -T -i -P -hi -hT -iT -a -l -BM -B1M -BMB "-B 3000" "-B 512" "-t tmpfs" "-x tmpfs" --total \
    "-h --total" "-i --total" --output "-h --output" "--output=source,size,avail,pcent,target" "--total --output=target,size" \
    "/ /tmp" "-PT /" "-a -t proc" "--total -x overlay"; do
    # shellcheck disable=SC2086 # options are meant to split
    same df disk -x devtmpfs -x squashfs $options
done

# Memory moves all the time. Compare layout everywhere, and the figures that stand still exactly.
shape() { sed 's/[0-9][0-9.]*\(Ki\|Mi\|Gi\|Ti\|[KMGTB]\)\{0,1\}/N/g; s/[[:space:]]\{1,\}/ /g; s/ $//'; }
for options in "" -h "-h --si" -b -m -g --mega --giga -w -t -l -v -L "-hwtvl" "-s 0.1 -c 2"; do
    checks=$((checks + 1))
    # shellcheck disable=SC2086
    free $options | shape > "$work/theirs"
    # shellcheck disable=SC2086
    "$bstat" mem $options | shape > "$work/ours"
    cmp -s "$work/theirs" "$work/ours" || { failed=$((failed + 1)); echo "DIFFERENT LAYOUT: free $options"; diff "$work/theirs" "$work/ours"; }
done
for unit in -b -k -m; do
    checks=$((checks + 1))
    theirs=$(free $unit | awk '/^Mem:/ {print $2} /^Swap:/ {print $2}' | tr '\n' ' ')
    ours=$("$bstat" mem $unit | awk '/^Mem:/ {print $2} /^Swap:/ {print $2}' | tr '\n' ' ')
    [ "$theirs" = "$ours" ] || { failed=$((failed + 1)); echo "DIFFERENT totals with $unit: $theirs / $ours"; }
done
# Used memory must agree within 2% of the total.
checks=$((checks + 1))
free -k | awk '/^Mem:/ {print $2, $3}' > "$work/theirs"
"$bstat" mem -k | awk '/^Mem:/ {print $3}' | paste -d' ' "$work/theirs" - |
    awk '{ d = $2 - $3; if (d < 0) d = -d; if (d > $1 * 0.02) { print "DIFFERENT used memory:", $2, $3; exit 1 } }' || failed=$((failed + 1))

echo "$checks comparisons, $failed different"
[ "$failed" -eq 0 ]
