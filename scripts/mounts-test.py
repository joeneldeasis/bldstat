#!/usr/bin/env python3
"""Checks that the live screen shows real disks, and measures every one, on a machine with many mounts.

Usage: sudo scripts/mounts-test.py PATH-TO-BSTAT

Linux only. Everything is mounted in a mount namespace of its own, so nothing outside this program
sees the mounts and they go when it ends.
"""
import hashlib, importlib.util, json, os, re, shutil, subprocess, sys

LAYERS, PLAIN = 30, 80
HERE = os.path.dirname(os.path.abspath(__file__))

def mount(kind, target, options=''):
    os.makedirs(target)
    subprocess.run(['mount', '-t', kind, *(['-o', options] if options else []), 'bstat-test', target], check=True)

def main():
    if os.geteuid() != 0: sys.exit('mounts-test: run this as root; it mounts filesystems')
    if 'BSTAT_MOUNTS' not in os.environ:
        os.execvpe('unshare', ['unshare', '-m', '--propagation', 'private', sys.executable, *sys.argv], {**os.environ, 'BSTAT_MOUNTS': '1'})
    spec = importlib.util.spec_from_file_location('terminal_test', HERE + '/terminal-test.py')
    tt = importlib.util.module_from_spec(spec); spec.loader.exec_module(tt)
    check = tt.check

    # A tmpfs over /mnt, hidden from everyone else. The program is copied where any user can run it.
    base = '/mnt'
    subprocess.run(['mount', '-t', 'tmpfs', '-o', 'mode=755', 'bstat-test', base], check=True)
    bstat = base + '/bstat'
    shutil.copy(sys.argv[1], bstat); os.chmod(bstat, 0o755)

    # A drive that comes and goes while the screen is open.
    t = tt.Term([bstat, '--interval', '0.3'], 120, 60); t.pump(1.2); t.key(b'2', .6)
    line = lambda name: next((l for l in t.text().split('\n') if l.split()[:1] == [name]), '')
    drive = base + '/drive'
    check('no drive at first', not line(drive), t.text())
    mount('tmpfs', drive, 'size=8m'); t.pump(1.5)
    check('a new drive appears with its size', '8.0M' in line(drive), t.text())
    gone = subprocess.run(['umount', drive], capture_output=True, text=True); t.pump(1.2)
    check('the drive can be unmounted', gone.returncode == 0, gone.stderr)
    check('a removed drive goes', not line(drive), t.text())
    t.key(b'q'); tt.left_clean('quit after that', t.end())

    # Containers as Docker mounts them, in folders closed to ordinary users, and many other filesystems.
    docker = base + '/docker'
    os.makedirs(docker + '/lower')
    ids = [hashlib.sha256(b'%d' % i).hexdigest() for i in range(LAYERS)]
    for i in ids:
        os.makedirs(f'{docker}/up/{i}'); os.makedirs(f'{docker}/work/{i}')
        mount('overlay', f'{docker}/rootfs/overlayfs/{i}', f'lowerdir={docker}/lower,upperdir={docker}/up/{i},workdir={docker}/work/{i}')
    os.chmod(docker, 0o710)
    plain = [f'{base}/plain/{n}' for n in range(PLAIN)]
    for p in plain: mount('tmpfs', p, 'size=4m')

    for who, prefix in (('root', []), ('ordinary user', ['setpriv', '--reuid=65534', '--regid=65534', '--clear-groups'])):
        t = tt.Term([*prefix, bstat, '--interval', '0.3'], 120, 160); t.pump(3)
        # Look several times: an answer that is thrown away comes and goes.
        unsure, codes, root = 0, 0, 0
        for _ in range(6):
            t.pump(.35); text = t.text().split('COMMAND')[0]
            unsure += text.count('measuring')
            codes += any(i[-8:] in text for i in ids)
            root += bool(re.search(r'Disk / +\[.*[\d.]+[KMGTP]/[\d.]+[KMGTP]\]', text))
        check(f'{who}: no container on the main screen', codes == 0, text)
        check(f'{who}: nothing left unmeasured', unsure == 0, text)
        check(f'{who}: the root disk always has its size', root == 6, text)
        t.key(b'2', .8); text = t.text()
        sized = sum(bool(re.search(re.escape(p) + r' +tmpfs +4\.0M ', text)) for p in plain)
        check(f'{who}: every other filesystem has its size', sized == PLAIN, f'{sized} of {PLAIN}\n{text}')
        check(f'{who}: no container among the disks', not any(i[-8:] in text for i in ids), text)
        t.key(b'q'); tt.left_clean(f'{who}: quit', t.end())
        out = subprocess.run([*prefix, bstat, '--json'], capture_output=True, text=True).stdout
        check(f'{who}: no container in --json', out and not any(i in out for i in ids)); json.loads(out)
        out = subprocess.run([*prefix, bstat, '--once'], capture_output=True, text=True).stdout
        check(f'{who}: no container in --once', 'Disk   /  ' in out and not any(i in out for i in ids), out)
    out = subprocess.run([bstat, 'disk'], capture_output=True, text=True).stdout
    check('disk still lists containers, as df does', all(i in out for i in ids), out)
    sys.exit(1 if tt.failures else 0)

if __name__ == '__main__': main()
