#!/usr/bin/env python3
"""Runs bstat's io, cpu and proc beside the real iostat, mpstat and pidstat on this Linux machine.

Headings and rows must be the same. Figures must agree: closely for the time since the start, and
within sampling error for intervals, which both tools measure at once under the same load.

Usage: scripts/compare-sysstat.py PATH-TO-BSTAT
"""
import json, os, re, subprocess, sys, tempfile, time
from concurrent.futures import ThreadPoolExecutor

bstat = sys.argv[1]
OURS = {'iostat': 'io', 'mpstat': 'cpu', 'pidstat': 'proc'}
ENV = {**os.environ, 'LC_ALL': 'C', 'S_COLORS': 'never'}
checks = failed = 0

def run(tool, args, real):
    cmd = [tool, *args] if real else [bstat, OURS[tool], *args]
    return subprocess.run(cmd, capture_output=True, text=True, env=ENV).stdout

def both(tool, args):
    with ThreadPoolExecutor(2) as pool:
        return list(pool.map(lambda real: run(tool, args, real), (True, False)))

def report(name, problems):
    global checks, failed
    checks += 1
    if problems:
        failed += 1
        print('DIFFERENT:', name, *problems[:6], sep='\n  ')

number = re.compile(r'^-?[\d.]+[kMGT%]?$')

def shape(text):
    """The text with times and figures taken out, and blank lines dropped."""
    out = []
    for line in text.splitlines():
        line = re.sub(r'^(\d\d/\d\d/\d\d )?\d\d:\d\d:\d\d', 'TIME', re.sub(r'^\d{10}', 'TIME', line))
        if not line.strip(): continue
        if line.startswith('Linux'): out.append(re.sub(r'\d\d/\d\d/\d\d', 'DATE', line)); continue
        words = line.split()
        figures = any(number.match(w) for w in words[1:]) and not any(w.startswith('%') or w.endswith('/s') for w in words)
        out.append(' '.join('N' if figures and (i or '.' in w) and (number.match(w) or w == '-') else w for i, w in enumerate(words)) if figures else line.rstrip())
    return out

def tables(text):
    """{(heading, row name): [figures of each report]}"""
    out, heads = {}, []
    for line in text.splitlines():
        words = re.sub(r'^(Average:|\d\d:\d\d:\d\d)\s*', '', line).split()
        if not words or line.startswith('Linux'): continue
        if any(w.startswith('%') or w.endswith('/s') or w in ('threads', 'StkSize', 'usr-ms') for w in words): heads = words; continue
        figures = [(i, w) for i, w in enumerate(words) if re.match(r'^[\d.]+$', w)]
        name = ' '.join(w for i, w in enumerate(words) if not re.match(r'^[\d.]+$', w) or i == 0)
        shift = 1 if heads and heads[0] == 'avg-cpu:' else 0
        for i, w in figures:
            if i + shift < len(heads): out.setdefault((heads[i + shift], name if not shift else ''), []).append(float(w))
    return out

def compare(tool, options, share, room, pick=lambda v: v[-1], skip=(), tries=1):
    args = options.split()
    for _ in range(tries):
        real, ours = both(tool, args)
        problems = [] if real.strip() else ['the real tool printed nothing']
        a, b = tables(real), tables(ours)
        if not a: problems.append('no figures to compare')
        for key in a:
            if key[0] in skip or key[0] in ('UID', 'PID', 'CPU'): continue
            if key not in b: problems.append(f'{key} is missing'); continue
            x, y = pick(a[key]), pick(b[key])
            if abs(x - y) > max(abs(x) * share, room): problems.append(f'{key}: {x} / {y}')
        if not problems: break
    report(f'{tool} {options}', problems)

def same_shape(tool, options):
    for _ in range(3):  # a process may come or go between the two runs
        a, b = (shape(t) for t in both(tool, options.split()))
        if a == b: break
    report(f'layout of {tool} {options}', [f'{x!r}\n  {y!r}' for x, y in zip(a + [''] * len(b), b + [''] * len(a)) if x != y])

def same_keys(tool, options):
    """The JSON must have the same structure, names and types."""
    def keys(v):
        if isinstance(v, dict): return {k: keys(x) for k, x in v.items()}
        if isinstance(v, list): return [keys(v[0])] if v else []
        return 'text' if isinstance(v, str) else 'number'
    a, b = (keys(json.loads(t)) for t in both(tool, options.split()))
    report(f'JSON of {tool} {options}', [] if a == b else [str(a), str(b)])

# A steady load: one processor kept busy, one process writing to disk, one starting children.
work = tempfile.mkdtemp(dir=os.path.dirname(os.path.abspath(bstat)))
spin = subprocess.Popen([sys.executable, '-c', 'while True: pass'])
write = subprocess.Popen([sys.executable, '-c', f'''
import os, time
f = os.open({work + "/load"!r}, os.O_CREAT | os.O_WRONLY)
while True: os.pwrite(f, bytes(1 << 20), 0); os.fsync(f); time.sleep(.02)'''])
fork = subprocess.Popen([sys.executable, '-c', 'import subprocess, time\nwhile True: subprocess.run(["true"]); time.sleep(.02)'])
us = f'{spin.pid},{write.pid},{fork.pid}'
try:
    time.sleep(1)
    layouts = [('iostat', o) for o in ('', '-x', '-d', '-c', '-d -k', '-d -m -t', '-h', '-x -h', '-d -s', '-x -s', '-x -s -m', '-N -z', '-d -p', '-d -p ALL', '--pretty -d',
                                       '--human -x', '--human', '--dec=0 -x', '--dec=1 -c', '-h -s', '-x --pretty', '0', '-y -d 1 1', '-c 1 2')]
    layouts += [('mpstat', o) for o in ('', '-P ALL', '-P 0', '-P 0,all', '-u', '--dec=0', '--dec=1 -P ALL', '-I SUM', '-I SCPU -P 0', '-I CPU -P 0,1', '-I SUM -P ALL', '-u -I SUM', '-P ALL 1 2', '1 2', '-u -I SUM 1 1', '0')]
    layouts += [('pidstat', f'{o} -p {us}'.strip()) for o in ('', '-r', '-d', '-s', '-v', '-w', '-R', '-u -r -s -d -w -v -R', '-h -u -r -s -d -w -v -R', '-t', '-U', '-U root', '-T CHILD',
                                                           '-T ALL -r -u', '-h -T ALL -u -r', '--human -r -d', '--dec=0', '-I', '-H', '-C pyth', '-G ^python', '-u -r 1 2')]
    layouts += [('pidstat', f'-l -p {spin.pid}'), ('pidstat', f'-p {spin.pid} 1 2'), ('pidstat', f'-r -p {spin.pid}'), ('pidstat', f'-h -p {spin.pid} 1 1')]
    with ThreadPoolExecutor(6) as pool: list(pool.map(lambda c: same_shape(*c), layouts))
    for c in (('iostat', '-d'), ('iostat', '-c -t'), ('iostat', '-x -m'), ('iostat', '-x -s'), ('iostat', '-d -p ALL 1 1'), ('mpstat', '-P ALL'), ('mpstat', '-I SUM'), ('mpstat', '-P 0 -I SCPU')):
        same_keys(c[0], c[1] + ' -o JSON')

    # Since the start: both divide the same long counts, so they must nearly match.
    for options in ('-d', '-d -s', '-x -d', '-x -s -d', '-d -m', '-c'): compare('iostat', options, .02, .03)
    compare('mpstat', '-P ALL', .02, .03)
    compare('mpstat', '-I SCPU -P ALL', .02, .03)
    compare('mpstat', '-I SUM', .02, 1)
    # Open files are counted at one moment, and the process that starts children opens two for each.
    compare('pidstat', f'-u -r -w -d -v -s -p {us}', .05, .03, skip=('StkRef',), tries=5)

    # Intervals, all at once: a mean over several seconds evens out when each tool looked.
    mean = lambda v: sum(v[1:] or v) / len(v[1:] or v)
    jobs = [
        ('iostat', '-x -d -y 1 6', .25, 3, mean), ('iostat', '-c -y 1 6', .15, 3, mean), ('iostat', '-d -y 1 6', .25, 5, mean), ('mpstat', '-P ALL 1 6', .15, 5), ('mpstat', '-I SUM 1 6', .25, 50),
        ('pidstat', f'-u -p {us} 1 6', .15, 2), ('pidstat', f'-r -p {us} 1 6', .15, 20), ('pidstat', f'-d -p {us} 1 6', .15, 20), ('pidstat', f'-w -p {us} 1 6', .2, 10),
        ('pidstat', f'-T CHILD -p {us} 1 6', .2, 60),
    ]
    with ThreadPoolExecutor(len(jobs)) as pool: list(pool.map(lambda j: compare(*j, tries=3), jobs)) # A burst at the edge of one window is not a difference.
finally:
    for p in (spin, write, fork): p.kill(); p.wait()
    for f in os.listdir(work): os.unlink(os.path.join(work, f))
    os.rmdir(work)
print(f'{checks} sysstat comparisons, {failed} different')
sys.exit(1 if failed else 0)
