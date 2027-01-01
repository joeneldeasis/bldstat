#!/usr/bin/env python3
"""Writes shell completions from each command's --help, so they cannot fall behind it.

Usage: scripts/completions.py PATH-TO-BSTAT [--check]
--check changes nothing and fails if the files in completions/ are out of date.
"""
import pathlib, re, subprocess, sys

COMMANDS = {'disk': ('df', 'disk space'), 'mem': ('free', 'memory and swap'), 'io': ('iostat', 'disk activity'), 'cpu': ('mpstat', 'use per processor'),
            'proc': ('pidstat', 'use per process'), 'net': ('vnstat', 'network traffic'), 'record': (None, 'save a sample to history')}
FILES = {'--config', '--file', '--output'}


def options(bstat, *args):
    """(short, long, takes a value, description) for each option in a command's help."""
    text = subprocess.run([bstat, *args, '--help'], capture_output=True, text=True, check=True).stdout
    found = []
    for line in text.splitlines():
        m = re.match(r'\s+(?:(-\w), )?(--[\w-]+)(\[=<[^>]+>\])?(?: <?([A-Z]+)>?)?\s\s+(\S.*)', line)
        if m: found.append((m[1], m[2], bool(m[4]), m[5]))
    return found


def main():
    bstat = sys.argv[1]
    root = pathlib.Path(__file__).resolve().parent.parent / 'completions'
    live = options(bstat)
    live += [o for o in options(bstat, '-u') if o[1] not in {x[1] for x in live}]
    tools = {c: options(bstat, c) for c in COMMANDS}
    words = lambda opts: ' '.join(x for s, l, _, _ in opts for x in (s, l) if x)
    names = ' '.join(n for c, (old, _) in COMMANDS.items() for n in (c, old) if n)

    bash = ['# bash completion for bldstat and bstat. Made by scripts/completions.py.', '_bldstat() {',
            '    local cur=${COMP_WORDS[COMP_CWORD]} prev=${COMP_WORDS[COMP_CWORD-1]}', '    COMPREPLY=()',
            '    if [[ $prev == --config ]]; then COMPREPLY=($(compgen -f -- "$cur")); return; fi',
            '    if [[ $COMP_CWORD -gt 1 ]]; then', '        case ${COMP_WORDS[1]} in']
    for c, (old, _) in COMMANDS.items():
        files = ' else COMPREPLY=($(compgen -f -- "$cur"));' if c == 'disk' else ''
        bash.append(f'            {c}{"|" + old if old else ""}) if [[ $cur == -* ]]; then COMPREPLY=($(compgen -W "{words(tools[c])}" -- "$cur"));{files} fi; return ;;')
    bash += ['        esac', f'        if [[ $cur == -* ]]; then COMPREPLY=($(compgen -W "{words(live)}" -- "$cur")); fi',
             f'    else COMPREPLY=($(compgen -W "{names} {words(live)}" -- "$cur")); fi', '}',
             'complete -o filenames -F _bldstat bldstat bstat', '']

    def zopt(o):
        short, long, arg, text = o
        text = text.replace("'", "'\\''").replace('[', '\\[').replace(']', '\\]').replace(':', '\\:')
        tail = f'[{text}]' + ((':file:_files' if long in FILES else ':value:') if arg else '')
        return ([f"'{short}{tail}'"] if short else []) + [f"'{long}{tail}'"]
    zsh = ['#compdef bldstat bstat', '# zsh completion for bldstat and bstat. Made by scripts/completions.py.',
           '_bldstat() {', '    local -a commands', '    commands=(']
    for c, (old, what) in COMMANDS.items(): zsh += [f"        '{c}:{what}'"] + ([f"        '{old}:{what}, by its original name'"] if old else [])
    zsh += ['    )', '    if (( CURRENT == 2 )) && [[ $words[2] != -* ]]; then _describe command commands; return; fi', '    case $words[2] in']
    for c, (old, _) in COMMANDS.items():
        opts = ' '.join(z for o in tools[c] for z in zopt(o)) + (" '*:file:_files'" if c == 'disk' else '')
        zsh.append(f'        {c}{"|" + old if old else ""}) shift words; (( CURRENT-- )); _arguments {opts} ;;')
    zsh += [f"        *) _arguments {' '.join(z for o in live for z in zopt(o))} ;;", '    esac', '}', '_bldstat "$@"', '']

    fish = ['# fish completion for bldstat and bstat. Made by scripts/completions.py.']
    for prog in ('bldstat', 'bstat'):
        def add(cond, o):
            short, long, arg, text = o
            text = text.replace('\\', '\\\\').replace("'", "\\'")
            fish.append(f"complete -c {prog} -n '{cond}'" + (f' -s {short[1:]}' if short else '') + f' -l {long[2:]}' + (' -r' if arg else '') + f" -d '{text}'")
        fish.append(f"complete -c {prog} -n 'not __fish_seen_subcommand_from disk df' -f")
        for c, (old, what) in COMMANDS.items():
            for n in filter(None, (c, old)): fish.append(f"complete -c {prog} -n __fish_use_subcommand -a {n} -d '{what}'")
            for o in tools[c]: add(f'__fish_seen_subcommand_from {c} {old or ""}'.rstrip(), o)
        for o in live: add(f'not __fish_seen_subcommand_from {names}', o)
    fish.append('')

    stale = []
    for name, lines in (('bldstat.bash', bash), ('_bldstat', zsh), ('bldstat.fish', fish)):
        text, path = '\n'.join(lines), root / name
        if '--check' not in sys.argv:
            root.mkdir(exist_ok=True)
            path.write_text(text)
        elif not path.exists() or path.read_text() != text: stale.append(name)
    if stale: sys.exit('completions out of date: ' + ', '.join(stale) + '; run scripts/completions.py PATH-TO-BSTAT')


if __name__ == '__main__': main()
