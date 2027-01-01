#!/usr/bin/env python3
"""Compares bstat's snapshot and traffic counters with what the Linux kernel reports.

Usage: scripts/live-check.py PATH-TO-BSTAT
"""
import json, os, socket, subprocess, sys, threading, time

bstat = sys.argv[1]
failed = 0

def check(name, ok, detail=''):
    global failed
    print('ok  ' if ok else 'FAIL', name, '' if ok else detail)
    failed += not ok

def run(*args): return subprocess.run([bstat, *args], capture_output=True, text=True, check=True).stdout
def near(a, b, room): return abs(a - b) <= room

def sink(server):
    c, _ = server.accept()
    while c.recv(1 << 16): pass

def kernel(name):
    for line in open('/proc/net/dev'):
        if line.strip().startswith(name + ':'):
            w = line.split(':')[1].split(); return int(w[0]), int(w[8])

s = json.loads(run('--json'))
mem = {l.split(':')[0]: int(l.split()[1]) * 1024 for l in open('/proc/meminfo')}
check('memory total', s['memory']['total_bytes'] == mem['MemTotal'])
check('memory available', near(s['memory']['available_bytes'], mem['MemAvailable'], 200 << 20), (s['memory'], mem['MemAvailable']))
check('processors', len(s['core_percent']) == sum(l.startswith('cpu') and l[3].isdigit() for l in open('/proc/stat')))
check('uptime', near(s['uptime_seconds'], float(open('/proc/uptime').read().split()[0]), 3), s['uptime_seconds'])
check('load', near(s['load'][0], float(open('/proc/loadavg').read().split()[0]), 1), s['load'])
pids = {p['pid'] for p in s['processes']}
check('processes', os.getpid() in pids and 1 in pids, pids)

# One processor kept busy must show as one busy processor.
spin = subprocess.Popen([sys.executable, '-c', 'while True: pass']); time.sleep(.5)
p = [p for p in json.loads(run('--json'))['processes'] if p['pid'] == spin.pid]; spin.kill()
check('a busy process', p and 60 <= p[0]['cpu_percent'] <= 110, p)

# A transfer of known size must appear in the totals.
size = 50 << 20
server = socket.create_server(('127.0.0.1', 0))
threading.Thread(target=sink, args=(server,), daemon=True).start()
before = json.loads(run('net', '-i', 'lo', '--json'))[0]
with socket.create_connection(server.getsockname()) as c: c.sendall(bytes(size))
time.sleep(.3)
after = json.loads(run('net', '-i', 'lo', '--json'))[0]
moved = after['received_bytes'] - before['received_bytes']
check('traffic total', size <= moved <= size * 1.05, moved)
check('traffic matches the kernel', (after['received_bytes'], after['sent_bytes']) == kernel('lo'), (after, kernel('lo')))
check('live lines', len(run('net', '-l', '-i', 'lo', '--count', '2').splitlines()) == 2)
sys.exit(1 if failed else 0)
