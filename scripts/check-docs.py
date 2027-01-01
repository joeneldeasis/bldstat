#!/usr/bin/env python3
"""Checks that documents, man page, completions and version numbers agree with the program.

Usage: scripts/check-docs.py PATH-TO-BSTAT
"""
import pathlib, re, subprocess, sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from completions import COMMANDS, options

bstat = sys.argv[1]
root = pathlib.Path(__file__).resolve().parent.parent
problems = []
read = lambda p: (root / p).read_text()
skip = ('.git', '.blood', 'dist', 'third-party', '__pycache__')
files = [p for p in root.rglob('*') if p.is_file() and not any(part in skip for part in p.relative_to(root).parts)]

# Every option is documented, and nothing is documented that does not exist.
guide, man = read('docs/commands.md'), read('man/bldstat.1').replace('\\-', '-')
known = {'--version', '--help', '--now', '--remove-history'} # The last two belong to systemctl and uninstall.sh.
for args in [(), ('-u',), ('net', '--shares'), *((c,) for c in COMMANDS)]:
    for short, long, _, _ in options(bstat, *args):
        known |= {long}
        for name, text in (('docs/commands.md', guide), ('man/bldstat.1', man)):
            if not re.search(re.escape(long) + r'(?![\w-])', text): problems.append(f'{name}: {long} is missing')
            if short and short not in text: problems.append(f'{name}: {short} is missing')
for name, text in (('docs/commands.md', guide), ('man/bldstat.1', man)):
    for flag in set(re.findall(r'(?<![\w-])--[a-z][\w-]*', text)) - known: problems.append(f'{name}: {flag} does not exist')

# Links between documents, including to headings.
slug = lambda h: re.sub(r'[^\w\- ]', '', h.strip().lower()).replace(' ', '-')
for p in files:
    if p.suffix != '.md': continue
    text = re.sub(r'```.*?```', '', p.read_text(), flags=re.S)
    for link in re.findall(r'\]\(([^)\s]+)\)', text):
        if re.match(r'[a-z]+:', link): continue
        path, _, anchor = link.partition('#')
        target = (p.parent / path) if path else p
        if not target.exists(): problems.append(f'{p.relative_to(root)}: {link} leads nowhere')
        elif anchor and anchor not in {slug(h) for h in re.findall(r'^#+ (.*)$', target.read_text(), re.M)}:
            problems.append(f'{p.relative_to(root)}: {link} has no such heading')

# One version everywhere.
version = re.search(r'version: "(.*?)"', read('package.blood'))[1]
said = subprocess.run([bstat, '--version'], capture_output=True, text=True).stdout.strip()
if said != f'bldstat {version}': problems.append(f'the program says "{said}", package.blood says {version}')
if f'bldstat {version}"' not in man: problems.append('man/bldstat.1 names another version')
if f'## [{version}]' not in read('CHANGELOG.md'): problems.append(f'CHANGELOG.md has no entry for {version}')

# No private details: home folders or email addresses.
ignored = subprocess.run(['git', 'check-ignore', '--stdin'], cwd=root, input='\n'.join(str(p.relative_to(root)) for p in files), capture_output=True, text=True).stdout.splitlines()
for p in files:
    if str(p.relative_to(root)) in ignored: continue
    try: text = p.read_text()
    except UnicodeDecodeError: continue
    # The maintainer's own contact address, in the one place meant for it.
    if p == root / 'CODE_OF_CONDUCT.md': text = text.replace('joeneldeasis' + '@gmail.com', '')
    for hit in re.findall(r'/(?:Users|home)/(?!someone\b)[a-z][\w.-]+|[\w.+-]+@[\w-]+\.(?:com|net|org|io|dev)\b', text):
        problems.append(f'{p.relative_to(root)}: private detail? {hit}')

print('\n'.join(problems) or 'check-docs: ok')
done = subprocess.run([sys.executable, str(root / 'scripts/completions.py'), bstat, '--check'])
sys.exit(1 if problems or done.returncode else 0)
