#!/usr/bin/env python3
"""Drives the live screen in a pseudo-terminal and checks what it draws and what it leaves behind.

Usage: scripts/terminal-test.py PATH-TO-BSTAT [--svg FILE]

It emulates just enough of a terminal to read the screen. Renice and kill are tried only on a
`sleep` started here. --svg also saves a picture of the screen.
"""
from concurrent.futures import ThreadPoolExecutor
import os,pty,random,subprocess,sys,time,select,termios,fcntl,struct,signal,re,tempfile,unicodedata
class Term:
    def __init__(s,cmd,cols=100,rows=30,env=None):
        s.m,sl=pty.openpty(); s.cols,s.rows=cols,rows; s.size(cols,rows)
        s.slave=sl; s.before=termios.tcgetattr(s.m); s.out=b''; s.buf=b''; s.reset(); s.raw=False; s.wrap=True; s.unknown=set()
        s.pid=os.fork()
        if s.pid==0:
            signal.signal(signal.SIGINT,signal.SIG_DFL); os.setsid(); fcntl.ioctl(sl,termios.TIOCSCTTY,0)
            for i in range(3): os.dup2(sl,i)
            os.environ.update({'TERM':'xterm-256color','COLORTERM':'truecolor','LC_ALL':'C.UTF-8',**(env or {})}); os.closerange(3,64); os.execvp(cmd[0],cmd)
    def size(s,c,r): fcntl.ioctl(s.m,termios.TIOCSWINSZ,struct.pack('HHHH',r,c,0,0))
    def reset(s): s.g=[[(' ',None,None,0)]*s.cols for _ in range(s.rows)]; s.x=s.y=0; s.fg=s.bg=None; s.at=0; s.top,s.bottom=0,s.rows-1
    def resize(s,c,r): s.cols,s.rows=c,r; s.reset(); s.size(c,r)
    def pump(s,t):
        end=time.time()+t
        while time.time()<end:
            if select.select([s.m],[],[],0.03)[0]:
                try: d=os.read(s.m,65536)
                except OSError: return
                s.out+=d; s.feed(d)
        if termios.tcgetattr(s.m)[3]!=s.before[3]: s.raw=True
    def key(s,k,t=0.25): os.write(s.m,k); s.pump(t)
    def feed(s,d):
        s.buf+=d
        try: t=s.buf.decode(); s.buf=b''
        except UnicodeDecodeError as e: t=s.buf[:e.start].decode(); s.buf=s.buf[e.start:]
        i=0
        while i<len(t):
            c=t[i]
            if c=='\x1b':
                m=re.compile(r'\x1b\[([?<>=]?)([\d;:]*)([ $]*)([@-~])|\x1b[\]P_](?:[^\x07\x1b]|\x1b(?!\\))*(?:\x07|\x1b\\)|\x1b[()][A-Z0-9]|\x1b[=>78c]').match(t,i)
                if not m: s.buf=t[i:].encode(); return
                i=m.end()
                if m.group(1)=='?' and m.group(2)=='7': s.wrap=m.group(4)=='h'
                if m.group(4) and not m.group(1): s.csi(m.group(4),m.group(2))
                continue
            i+=1
            if c=='\r': s.x=0
            elif c=='\n': s.feed_line()
            elif c=='\b': s.x=max(s.x-1,0)
            elif ord(c)>=32:
                w=2 if unicodedata.east_asian_width(c) in 'WF' else 0 if unicodedata.combining(c) else 1
                if w and s.x+w>s.cols and s.wrap: s.x=0; s.feed_line()
                if w and s.y<s.rows and s.x<s.cols:
                    s.g[s.y][s.x]=(c,s.fg,s.bg,s.at)
                    if w==2 and s.x+1<s.cols: s.g[s.y][s.x+1]=('',s.fg,s.bg,s.at)
                s.x+=w
    def feed_line(s):
        if s.y==s.bottom: s.g[s.top:s.bottom+1]=s.g[s.top+1:s.bottom+1]+[[(' ',None,s.bg,0)]*s.cols]
        else: s.y=min(s.y+1,s.rows-1)
    def csi(s,f,p):
        n=[int(v) if v else 0 for v in re.split('[;:]',p)] if p else [0]; a=max(n[0],1)
        if f in 'Hf': s.y=min(max(n[0],1),s.rows)-1; s.x=min(max(n[1] if len(n)>1 else 1,1),s.cols)-1
        elif f=='G': s.x=a-1
        elif f=='d': s.y=a-1
        elif f=='A': s.y=max(s.y-a,0)
        elif f=='B': s.y=min(s.y+a,s.rows-1)
        elif f=='C': s.x+=a
        elif f=='D': s.x-=a
        elif f=='X':
            for k in range(s.x,min(s.x+a,s.cols)): s.g[s.y][k]=(' ',None,s.bg,0)
        elif f=='K':
            s.x=min(s.x,s.cols-1)  # A full line leaves the cursor on its last character.
            r=range(s.x,s.cols) if n[0]==0 else range(0,s.x+1) if n[0]==1 else range(s.cols)
            for k in r: s.g[s.y][k]=(' ',None,s.bg,0)
        elif f=='J':
            ys=range(s.rows) if n[0]>=2 else range(s.y+1,s.rows)
            for y in ys: s.g[y]=[(' ',None,s.bg,0)]*s.cols
            if n[0]==0: s.csi('K','0')
        elif f in 'LMST':
            # Insert, delete and scroll lines, inside the scrolling region.
            lo=s.y if f in 'LM' else s.top; hi=s.bottom
            if lo<=hi:
                blank=lambda: [(' ',None,s.bg,0)]*s.cols
                part=s.g[lo:hi+1]; a=min(a,len(part))
                s.g[lo:hi+1]=[blank() for _ in range(a)]+part[:-a] if f in 'LT' else part[a:]+[blank() for _ in range(a)]
            if f in 'LM': s.x=0
        elif f=='r': s.top=max(n[0],1)-1; s.bottom=(n[1] if len(n)>1 and n[1] else s.rows)-1; s.x=s.y=0
        elif f in '@P':
            row=s.g[s.y]; a=min(a,s.cols-s.x); gap=[(' ',None,s.bg,0)]*a
            s.g[s.y]=row[:s.x]+gap+row[s.x:s.cols-a] if f=='@' else row[:s.x]+row[s.x+a:]+gap
        elif f=='m':
            k=0
            while k<len(n):
                v=n[k]
                if v==0: s.fg=s.bg=None; s.at=0
                elif v in(38,48):
                    if n[k+1]==2: c='#%02x%02x%02x'%tuple(n[k+2:k+5]); k+=4
                    else: c='p%d'%n[k+2]; k+=2
                    if v==38: s.fg=c
                    else: s.bg=c
                elif v==39: s.fg=None
                elif v==49: s.bg=None
                elif v==1: s.at|=1
                elif v==2: s.at|=2
                elif v==7: s.at|=4
                elif v==22: s.at&=~3
                elif v==27: s.at&=~4
                k+=1
        elif f not in 'hlcnqptu': s.unknown.add(f)
    def text(s): return '\n'.join(''.join(c[0] for c in r).rstrip() for r in s.g)
    def end(s,t=3):
        t0=time.time(); r=0
        while r==0 and time.time()-t0<t: s.pump(0.05); r,st,ru=os.wait4(s.pid,os.WNOHANG)
        if r==0: os.kill(s.pid,9); os.waitpid(s.pid,0); return 'HUNG'
        s.pump(0.1); o=s.out; s.ru=ru
        ok=termios.tcgetattr(s.m)==s.before
        return dict(status=st if os.WIFSIGNALED(st) else os.WEXITSTATUS(st),raw_used=s.raw,restored=ok,alt=(o.count(b'\x1b[?1049h'),o.count(b'\x1b[?1049l')),cursor=o.rfind(b'\x1b[?25h')>=o.rfind(b'\x1b[?25l'),mouse_off=o.rfind(b'\x1b[?1006l')>=o.rfind(b'\x1b[?1006h'),cpu=round(ru.ru_utime+ru.ru_stime,2),secs=round(time.time()-t0,2),rss=ru.ru_maxrss)
    def svg(s,path,title):
        from html import escape
        cw,ch,pad=8.4,18,14; W=s.cols*cw+pad*2; H=s.rows*ch+pad*2
        o=[f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W:.0f} {H:.0f}" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-size="14" role="img" aria-label="{escape(title)}"><rect width="100%" height="100%" rx="8" fill="#111827"/>']
        for y,row in enumerate(s.g):
            x=0
            while x<s.cols:
                c,fg,bg,at=row[x]; e=x
                while e<s.cols and row[e][1:]==(fg,bg,at): e+=1
                t=''.join(k[0] for k in row[x:e])
                if bg: o.append(f'<rect x="{pad+x*cw:.1f}" y="{pad+y*ch}" width="{(e-x)*cw:.1f}" height="{ch}" fill="{bg}"/>')
                if t.strip(): o.append(f'<text xml:space="preserve" x="{pad+x*cw:.1f}" y="{pad+y*ch+13.5}" textLength="{(e-x)*cw:.1f}" fill="{fg or "#d1d5db"}"{" font-weight=\"700\"" if at&1 else ""}>{escape(t)}</text>')
                x=e
        o.append('</svg>'); open(path,'w').write('\n'.join(o))


failures = []

def check(name, ok, detail=''):
    print('ok  ' if ok else 'FAIL', name, '' if ok else detail)
    if not ok: failures.append(name)

def left_clean(name, r, statuses=(0,)):
    check(name, isinstance(r, dict) and r['status'] in statuses and r['raw_used'] and r['restored'] and r['alt'] == (1, 1) and r['cursor'] and r['mouse_off'], r)

def main():
    bstat = os.path.abspath(sys.argv[1])
    t = Term([bstat], 110, 30); t.pump(2.5)
    first = t.text()
    check('first screen', all(w in first for w in ('┌ CPU', '┌ Memory and storage', '┌ Network', 'Load', 'Processes', 'COMMAND', 'F10')), first)
    if '--svg' in sys.argv: t.svg(sys.argv[sys.argv.index('--svg') + 1], 'The bldstat live screen')
    t.key(b'\t'); check('disks tab', 'MOUNTED ON' in t.text(), t.text())
    t.key(b'\t'); check('network tab', 'INTERFACE' in t.text(), t.text())
    t.key(b'\t'); check('system tab', 'Uptime' in t.text(), t.text())
    t.key(b'\t'); t.key(b'\x1bOP'); check('help', 'send a signal' in t.text(), t.text())
    t.key(b' '); t.resize(60, 16); t.pump(.5)
    check('resize', 'Processes' in t.text() and 'COMMAND' in t.text(), t.text())
    check('plain lines when small', 'Mem [' in t.text() and '┌' not in t.text(), t.text())
    t.resize(110, 30); t.pump(.5)
    edges = [l for l in t.text().split('\n') if l[:1] in '┌│└' and l]
    check('panels return and line up', len(edges) >= 10 and all(len(''.join(c[0] or ' ' for c in r).rstrip()) == 110 for r in t.g[:len(edges)]), t.text())
    t.key(b'q'); left_clean('quit with q', t.end())
    check('every terminal command was understood', not t.unknown, t.unknown)
    t = Term([bstat], 100, 30); t.pump(.7); t.key(b'\x03'); left_clean('quit with Ctrl-C', t.end())
    t = Term([bstat], 100, 30); t.pump(.7); os.kill(t.pid, signal.SIGTERM); left_clean('killed from outside', t.end(), (0, 15, 143))
    t = Term([bstat], 100, 30, {'NO_COLOR': '1'}); t.pump(.7); check('NO_COLOR', all(c[1] is None for r in t.g for c in r)); t.key(b'q'); t.end()

    for name, env in (('LC_ALL=C', {'LC_ALL': 'C'}), ('the Linux console', {'TERM': 'linux'})):
        t = Term([bstat], 110, 30, env); t.pump(1.2); s = t.text()
        check('plain characters with ' + name, s.isascii() and '+ CPU -' in s, s); t.key(b'q'); left_clean('quit with ' + name, t.end())

    # Repeated reports redraw in place, and --scroll does not. Each is known by its heading.
    # They wait most of the time, so they run together.
    repeated = {'io': (['io', '-d', '1'], 'Device '), 'cpu': (['cpu', '1'], '%usr'), 'proc': (['proc', '1'], ' PID'), 'mem': (['mem', '-s', '1'], 'total'),
                'reports': (['-u', '1'], '%user'), 'several reports': (['-u', '-r', '1'], 'kbmemfree')}
    def repeat(item):
        name, (args, head) = item; found = []
        say = lambda what, ok, s='': found.append((name + ' ' + what, ok, s))
        def stopped(t):
            t.key(b'\x03', .6); r = t.end(); say('stops with Ctrl-C', isinstance(r, dict) and r['restored'], r)
        t = Term([bstat, *args], 110, 40); t.pump(4.2); s = t.text(); say('in place', s.count(head) == 1, s)
        t.resize(70, 12); t.pump(2.5); s = t.text(); say('in a small window', s.count(head) == 1, s)
        t.key(b'\x03', .6); s = t.text()
        if name in ('cpu', 'proc', 'reports', 'several reports'): say('ends with averages', 'Average:' in s, s)
        r = t.end(); say('stops with Ctrl-C', isinstance(r, dict) and r['restored'], r)
        t = Term([bstat, *args, '--scroll'], 110, 400); t.pump(4.2); s = t.text()
        # One-line reports repeat their headings only now and then.
        say('--scroll', s.count(':') > 6 if name in ('cpu', 'reports') else s.count(head) >= 3, s); stopped(t)
        piped = subprocess.run([bstat, *args, *(['-c', '2'] if name == 'mem' else ['2'])], capture_output=True, text=True).stdout
        say('gives a pipe every report', '\x1b' not in piped and len(piped.splitlines()) >= 5, piped)
        return found
    with ThreadPoolExecutor(3) as pool:
        for found in pool.map(repeat, repeated.items()):
            for one in found: check(*one)
    t = Term([bstat, 'proc', '-p', 'ALL', '1'], 100, 5); t.pump(3.5); s = t.text(); check('proc says what is left out', s.count('not shown') == 1 and s.count(' PID') == 1, s); t.key(b'\x03'); t.end()
    t = Term([bstat, 'net', '-l'], 50, 20); t.pump(4); s = t.text(); check('net -l in place when lines wrap', s.count('since start') == 1 and s.count('  down ') == 1, s); t.key(b'\x03'); t.end()

    # A new history folder of one's own is private; permissions changed later are kept.
    if os.geteuid() != 0:
        with tempfile.TemporaryDirectory() as home:
            mode = lambda: os.stat(home + '/bldstat').st_mode & 0o777
            save = lambda: subprocess.run([bstat, 'record'], env={**os.environ, 'XDG_STATE_HOME': home}, check=True)
            save(); check('history is private', mode() == 0o700, oct(mode()))
            os.chmod(home + '/bldstat', 0o750); save(); check('chosen permissions stay', mode() == 0o750, oct(mode()))

    # A random length, so that no other command line can match the filter.
    length = '%d.%d' % (random.randrange(10**6, 10**7), random.randrange(10**6, 10**7))
    sleeper = subprocess.Popen(['sleep', length])
    nice = lambda: int(subprocess.run(['ps', '-o', 'nice=', '-p', str(sleeper.pid)], capture_output=True, text=True).stdout)
    before = nice()
    t = Term([bstat], 120, 30); t.pump(1)
    t.key(b'\x1bOS'); t.key(length.encode()); t.key(b'\r', .4)
    lines = t.text().split('\n')
    top = next(i for i, l in enumerate(lines) if 'COMMAND' in l)
    rows = [l.split() for l in lines[top + 1:-1] if l.strip()]
    alone = len(rows) == 1 and rows[0][0] == str(sleeper.pid)
    check('filter finds one process', alone, t.text())
    # Never act on anything but our own process.
    if alone:
        t.key(b'\x1b[19~', .6); check('renice', nice() == before + 1, nice())
        t.key(b'\x1b[20~', .4)
        right = 'Signal %d sleep' % sleeper.pid in t.text(); check('signal menu', right, t.text())
        if right: t.key(b'\r', .4); check('terminate', sleeper.wait(3) == -signal.SIGTERM)
    if sleeper.poll() is None: sleeper.kill()
    t.key(b'q'); left_clean('quit after that', t.end())
    sys.exit(1 if failures else 0)

if __name__ == '__main__': main()
