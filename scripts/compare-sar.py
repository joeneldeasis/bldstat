#!/usr/bin/env python3
"""Runs bstat's activity reports beside the real sar on this Linux machine, under the same load.

Headings must be the same, and so must the devices listed. Figures are averages over the same few
seconds, so they must agree within sampling error.

Usage: scripts/compare-sar.py PATH-TO-BSTAT
"""
import os, re, socket, subprocess, sys, tempfile, threading, time
from concurrent.futures import ThreadPoolExecutor

bstat = sys.argv[1]
ENV = {**os.environ, 'LC_ALL': 'C', 'S_COLORS': 'never', 'S_TIME_FORMAT': 'ISO'}
SECONDS = 6

def averages(text):
    """[(heading words, {row name: [figures]})] from the closing averages."""
    out = []
    for line in text.splitlines():
        m = re.match(r'^(Average|Summary):\s+(.*)$', line)
        if not m: continue
        words = m[2].split()
        if words[0] == 'INTR' or any(re.match(r'^[%A-Za-z]', w) and ('/' in w or '%' in w or w.startswith(('kb', 'MB', 'ldavg', 'tot', 'tcp6', 'dent', 'runq', 'Ifree'))) for w in words):
            out.append((words, {})); continue
        if not out: out.append((['?'], {}))
        figures = [w for w in words if re.match(r'^-?[\d.]+$', w) or w == '-']
        name = ' '.join(w for w in words if w not in figures)
        # A processor's number is a name, not a figure.
        if out[-1][0][0] in ('CPU', 'INTR') and len(figures) == len(out[-1][0]): name, figures = figures[0], figures[1:]
        out[-1][1][name] = figures
    return out

def one(options):
    args = options.split()
    def run(cmd): return subprocess.run(cmd, capture_output=True, text=True, env=ENV)
    with ThreadPoolExecutor(2) as pool:
        real, ours = pool.map(run, (['sar', *args, '1', str(SECONDS)], [bstat, *args, '1', str(SECONDS)]))
    if 'not available' in real.stderr + real.stdout:
        # A container hides /proc/interrupts, which sar needs even for the sum kept in /proc/stat.
        if options.startswith('-I'): return options, 'absent', []
        # Then bstat must say so too, rather than make something up.
        return options, 'absent', [] if ours.returncode == 1 else [f'sar has nothing, bstat said: {ours.stdout[:200]}']
    problems = []
    zeros = all(float(x) == 0 for _, rows in averages(real.stdout) for row in rows.values() for x in row if x != '-')
    # sar prints zeros for counters this kernel does not have; bstat says that they are missing.
    if ours.returncode == 1 and zeros: return options, 'absent', []
    # sar cannot read speeds without /proc/cpuinfo giving them; bstat asks cpufreq.
    if options.startswith('-m') and not averages(real.stdout): return options, 'absent', []
    # sar prints headings once for a single unnamed report; take them from the top of the output.
    def top(text): return next((l.split()[1:] for l in text.splitlines() if re.match(r'^\d\d:\d\d:\d\d', l)), [])
    if top(real.stdout) != top(ours.stdout): problems.append(f'heading {top(real.stdout)}\n  {top(ours.stdout)}')
    a, b = averages(real.stdout), averages(ours.stdout)
    if not a: problems.append('sar printed no averages: ' + real.stderr[:200])
    for heads, rows in a:
        our_rows = next((r for h, r in b if h == heads), None)
        if our_rows is None:
            if any(float(x) != 0 for row in rows.values() for x in row if x != '-'): problems.append(f'no table {heads}')
            continue
        if options == '-F MOUNT':
            # Files mounted one by one into a container share a filesystem, and either may be named.
            rows, our_rows = ({re.sub('^/etc/.*', '/etc', n): v for n, v in r.items()} for r in (rows, our_rows))
        if set(rows) != set(our_rows): problems.append(f'rows {sorted(rows)} / {sorted(our_rows)}')
        if heads == ['?']: heads = top(real.stdout)
        names = [h for h in heads if h not in ('CPU', 'DEV', 'IFACE', 'FILESYSTEM', 'MOUNTPOINT', 'TTY', 'INTR')]
        for name in rows:
            for head, x, y in zip(names, rows[name], our_rows.get(name, [])):
                if y == '-': 
                    if float(x if x != '-' else 0) != 0: problems.append(f'{name} {head}: {x} / {y}')
                    continue
                x, y = float(x), float(y)
                room = 6 if head.startswith('%') else 3000 if head.startswith('kb') else 30 if head.endswith('/s') else 100 if heads[0] == 'INTR' else 5
                if abs(x - y) > max(abs(x) * .3, room): problems.append(f'{name} {head}: {x} / {y}')
    return options, 'same', problems

work = tempfile.mkdtemp(dir=os.path.dirname(os.path.abspath(bstat)))
spin = subprocess.Popen([sys.executable, '-c', 'while True: pass'])
write = subprocess.Popen([sys.executable, '-c', f'''
import os, time
f = os.open({work + "/load"!r}, os.O_CREAT | os.O_WRONLY)
while True: os.pwrite(f, bytes(1 << 20), 0); os.fsync(f); time.sleep(.02)'''])
fork = subprocess.Popen([sys.executable, '-c', 'import subprocess, time\nwhile True: subprocess.run(["true"]); time.sleep(.02)'])
stop = threading.Event()
def chat():
    """Traffic over the loopback interface."""
    server = socket.create_server(('127.0.0.1', 0))
    while not stop.is_set():
        with socket.create_connection(server.getsockname()) as c, server.accept()[0] as s:
            c.sendall(bytes(20000)); s.recv(20000)
        time.sleep(.02)
talk = threading.Thread(target=chat); talk.start()
try:
    time.sleep(1)
    options = ['-u', '-u ALL', '-u -P ALL', '-P 0,1', '-w', '-W', '-B', '-b', '-d', '-d -p', '-r', '-r ALL', '-S', '-H', '-F', '-F MOUNT', '-v', '-q', '-q LOAD', '-q PSI', '-y', '-I SUM', '-I SUM -P ALL', '-I ALL', '-I ALL -P 0,1',
               '-m CPU', '-m ALL', '-u -r -d', '-n ALL', '--dec=0 -u', '-z -n DEV']
    options += ['-n ' + k for k in 'DEV EDEV NFS NFSD SOCK SOCK6 IP EIP ICMP EICMP TCP ETCP UDP IP6 EIP6 ICMP6 EICMP6 UDP6 SOFT'.split()]
    failed = 0; absent = []
    with ThreadPoolExecutor(12) as pool:
        results = list(pool.map(one, options))
        # A burst at the edge of one tool's window is not a difference; one that comes back is.
        for _ in range(2):
            again = {r[0]: r for r in pool.map(one, [name for name, _, problems in results if problems])}
            results = [again.get(r[0], r) for r in results]
        for name, kind, problems in results:
            if kind == 'absent': absent.append(name)
            if problems: failed += 1; print(f'DIFFERENT: sar {name}', *problems[:6], sep='\n  ')
finally:
    stop.set(); talk.join()
    for p in (spin, write, fork): p.kill(); p.wait()
    for f in os.listdir(work): os.unlink(os.path.join(work, f))
    os.rmdir(work)
print(f'{len(options)} sar comparisons, {failed} different; this machine has nothing for: {", ".join(absent) or "-"}')
sys.exit(1 if failed else 0)
