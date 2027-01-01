# bash completion for bldstat and bstat. Made by scripts/completions.py.
_bldstat() {
    local cur=${COMP_WORDS[COMP_CWORD]} prev=${COMP_WORDS[COMP_CWORD-1]}
    COMPREPLY=()
    if [[ $prev == --config ]]; then COMPREPLY=($(compgen -f -- "$cur")); return; fi
    if [[ $COMP_CWORD -gt 1 ]]; then
        case ${COMP_WORDS[1]} in
            disk|df) if [[ $cur == -* ]]; then COMPREPLY=($(compgen -W "-a --all -h --human-readable -H --si -k --kib -B --block-size -i --inodes -l --local -P --portability -t --type -T --print-type -x --exclude-type --total --output --warn --json --help" -- "$cur")); else COMPREPLY=($(compgen -f -- "$cur")); fi; return ;;
            mem|free) if [[ $cur == -* ]]; then COMPREPLY=($(compgen -W "-b --bytes -k --kibi -m --mebi -g --gibi --tebi --pebi --kilo --mega --giga --tera --peta -h --human --si -l --lohi -L --line -t --total -v --committed -w --wide -s --seconds -c --count --scroll --container --warn --json --help" -- "$cur")); fi; return ;;
            io|iostat) if [[ $cur == -* ]]; then COMPREPLY=($(compgen -W "-c --cpu -d --disk -x --extended -s --short -p --partitions -k --kibi -m --mebi -h --readable --human --pretty --dec -N --names -t --time -y --skip-first -z --active --scroll -o --output --json --help" -- "$cur")); fi; return ;;
            cpu|mpstat) if [[ $cur == -* ]]; then COMPREPLY=($(compgen -W "-P --processors -u --use -I --interrupts -n --nodes -N --node-list -T --topology -A --all --dec --scroll -o --output --json -h --help" -- "$cur")); fi; return ;;
            proc|pidstat) if [[ $cur == -* ]]; then COMPREPLY=($(compgen -W "-u --use -r --memory -s --stack -d --disk -w --switches -v --files -R --realtime -p --pid -C --command -G --process -U --user -t --threads -T --total -l --long -I --divide -h --one-line -H --epoch --human --dec --scroll -o --output --json --help" -- "$cur")); fi; return ;;
            net|vnstat) if [[ $cur == -* ]]; then COMPREPLY=($(compgen -W "-l --live -i --iface -s --short -5 --fives -h --hours --hours-graph -d --days -m --months -y --years -t --top -b --begin -e --end --limit --measure -q --query --bits --count --shares --iflist --json --xml --help" -- "$cur")); fi; return ;;
            record) if [[ $cur == -* ]]; then COMPREPLY=($(compgen -W "--keep --config -h --help" -- "$cur")); fi; return ;;
        esac
        if [[ $cur == -* ]]; then COMPREPLY=($(compgen -W "--once --json --interval --top --config --help --version -A --all -u --cpu -P --processors -r --memory -S --swap -W --swapping -B --paging -H --hugepages -b --io -d --disk -F --filesystems -n --network -q --load -w --tasks -v --files -I --interrupts -m --power -y --tty --dev --fs --iface --int -z --active -h --readable --human -p --pretty --dec -f --file -s --start -e --end --days-ago -i --every -o --output --scroll --export" -- "$cur")); fi
    else COMPREPLY=($(compgen -W "disk df mem free io iostat cpu mpstat proc pidstat net vnstat record --once --json --interval --top --config --help --version -A --all -u --cpu -P --processors -r --memory -S --swap -W --swapping -B --paging -H --hugepages -b --io -d --disk -F --filesystems -n --network -q --load -w --tasks -v --files -I --interrupts -m --power -y --tty --dev --fs --iface --int -z --active -h --readable --human -p --pretty --dec -f --file -s --start -e --end --days-ago -i --every -o --output --scroll --export" -- "$cur")); fi
}
complete -o filenames -F _bldstat bldstat bstat
