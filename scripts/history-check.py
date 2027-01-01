#!/usr/bin/env python3
"""Checks saved history, exports and traffic totals on a real machine, in about 40 seconds.

Usage: scripts/history-check.py PATH-TO-BSTAT
Linux only. Root's history goes to /var/log/bldstat, so as root it runs only where there is none yet.
Traffic is compared with vnstat too when vnstatd is installed and this runs as root.
"""
import csv, io, json, os, pathlib, shutil, socket, struct, subprocess, sys, tempfile, time
import xml.etree.ElementTree as ET

bstat = os.path.abspath(sys.argv[1])
work = pathlib.Path(tempfile.mkdtemp())
env = {**os.environ, 'XDG_STATE_HOME': str(work)}
root = os.geteuid() == 0
if root and os.path.exists('/var/log/bldstat'): sys.exit('history-check: /var/log/bldstat exists; not touching it')
failed = 0


def run(*args, code=0):
    r = subprocess.run([bstat, *args], capture_output=True, text=True, env=env)
    if r.returncode != code: sys.exit(f'history-check: bstat {" ".join(args)} exited {r.returncode}: {r.stderr}')
    return r.stdout


def check(name, good, detail=''):
    global failed
    print('ok  ' if good else 'FAIL', name, '' if good else detail)
    failed += not good


def iface():
    for line in open('/proc/net/route').read().splitlines()[1:]:
        f = line.split()
        if f[1] == '00000000': return f[0], socket.inet_ntoa(struct.pack('<L', int(f[2], 16)))
    sys.exit('history-check: no default route')


def sent(name):
    for line in open('/proc/net/dev'):
        if line.strip().startswith(name + ':'): return int(line.split(':')[1].split()[8])


# What was saved reads back as it was shown.
saved = work / 'saved.jsonl'
shown = json.loads(run('-A', '-o', str(saved), '--json', '1', '3'))['sysstat']['hosts'][0]
again = json.loads(run('-A', '-f', str(saved), '--json'))['sysstat']['hosts'][0]
check('every report reads back the same', shown['statistics'] == again['statistics'] and len(again['statistics']) == 3)
wide = json.loads(run('-u', '-f', str(saved), '-i', '2', '--json'))['sysstat']['hosts'][0]['statistics']
check('-i leaves longer gaps', len(wide) == 1, len(wide))

# Every export can be read by something else.
args = ['-u', '-d', '-q', '-n', 'DEV', '-f', str(saved), '--export']
tables = [t for t in run(*args, 'csv').split('\n\n') if t.strip()]
check('csv', all(len({len(r) for r in csv.reader(io.StringIO(t.strip()))}) == 1 for t in tables) and len(tables) >= 3)
check('xml', len(list(ET.fromstring(run(*args, 'xml')).iter('figure'))) > 20)
check('svg', ET.fromstring(run(*args, 'svg')).tag.endswith('svg'))
check('json', json.loads(run(*args, 'json')) is not None)

# 30 MB to the gateway's discard port, counted by the kernel, bstat and vnstat.
name, gateway = iface()
daemon = None
if root and shutil.which('vnstatd'):
    conf = work / 'vnstat.conf'
    (work / 'vnstat').mkdir()
    conf.write_text(f'DatabaseDir "{work}/vnstat"\nUpdateInterval 20\nPollInterval 2\nSaveInterval 1\nUseLogging 0\nDaemonUser ""\nDaemonGroup ""\n')
    daemon = subprocess.Popen(['vnstatd', '-n', '--config', str(conf)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(3)
outer = sent(name)
run('record')
inner = sent(name)
s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
for i in range(25000):
    try: s.sendto(b'x' * 1200, (gateway, 9))
    except OSError: pass
    if i % 500 == 0: time.sleep(.01)
time.sleep(1.5)
low = sent(name) - inner
run('record')
high = sent(name) - outer
total = json.loads(run('net', '-d', '-i', name, '--json'))['traffic'][-1]['sent_bytes']
check(f'traffic matches the kernel ({total / 1e6:.1f} MB)', low <= total <= high and low > 25e6, f'{low} <= {total} <= {high}')
if daemon:
    time.sleep(21) # vnstatd reads the counters every 20 seconds.
    daemon.terminate(); daemon.wait()
    theirs = json.loads(subprocess.run(['vnstat', '--config', str(conf), '-i', name, '--json', 'd'], capture_output=True, text=True).stdout)
    other = theirs['interfaces'][0]['traffic']['day'][-1]['tx']
    check(f'traffic matches vnstat ({other / 1e6:.1f} MB)', abs(other - total) < total * .01, f'{other} against {total}')
# Views count up to this moment, so a little may have been added since.
for view in ('-5', '-h', '-d', '-m', '-y', '-t'):
    got = json.loads(run('net', view, '-i', name, '--json'))['traffic']
    check(f'net {view} adds up', 0 <= sum(r['sent_bytes'] for r in got) - total < 1e6, got)
check('the live screen has the totals', 'today' in run('--once', '--top', '1'))
check('today\'s history', 'Average:' in run('-u', '-f'))
print('history-check:', 'failed' if failed else 'ok')
sys.exit(1 if failed else 0)
