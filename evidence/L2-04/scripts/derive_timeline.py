import re, sys
ev = sys.argv[1] if len(sys.argv)>1 else '.'
import os
P = lambda n: os.path.join(ev, n)
t=open(P('01_ps.txt'),encoding='utf-8').read()
blocks=re.split(r'\n--- PID ', t)
unix_txt=open(P('02_sockets.txt'),encoding='utf-8').read()
inode2label={}
sec=unix_txt.split('### PROC_NET_UNIX')[1].split('### PROC_NET_TCP')[0]
for l in sec.splitlines()[1:]:
    p=l.split()
    if len(p)>=7:
        ino=p[6]; path=p[7] if len(p)>7 else '(anon)'
        inode2label.setdefault(ino,set()).add('unix:'+path)
sec=unix_txt.split('### PROC_NET_TCP')[1].split('### PROC_NET_TCP6')[0]
for l in sec.splitlines()[1:]:
    p=l.split()
    if len(p)>=10 and p[3]=='0A':
        inode2label.setdefault(p[9],set()).add('tcp-listen:'+p[1])
sec=unix_txt.split('### PROC_NET_UDP')[1].split('### PROC_NET_UDP6')[0]
for l in sec.splitlines()[1:]:
    p=l.split()
    if len(p)>=10: inode2label.setdefault(p[9],set()).add('udp:'+p[1])
rows=[]
for b in blocks[1:]:
    pid=b.split('\n',1)[0].strip()
    m=re.search(r'^cmdline: (.*)$', b, re.M); cmd=m.group(1).strip() if m else ''
    st=re.search(r'^starttime_ticks=(\d+)', b, re.M); ticks=int(st.group(1)) if st else -1
    fds=re.findall(r'^  (\d+) -> (.*)$', b, re.M)
    socks={}
    for n,tgt in fds:
        mm=re.match(r'socket:\[(\d+)\]',tgt)
        if mm:
            for x in inode2label.get(mm.group(1), {'inode '+mm.group(1)}): socks.setdefault(x,[]).append(n)
    dev=[tgt for n,tgt in fds if tgt.startswith('/dev')]
    rows.append((ticks,pid,cmd,socks,dev,[tgt for n,tgt in fds if tgt.startswith('/') and not tgt.startswith('/dev')]))
print('=== TIMELINE (ticks/100 s after boot; btime=1797340550; HZ assumed 100) ===')
for ticks,pid,cmd,socks,dev,other in sorted(rows):
    if 'dhcpcd:' in cmd and pid!='1025': continue
    print(f'{ticks/100:6.2f}s PID {pid:>5} {cmd[:78]}')
print()
print('=== SOCKETS / FILES / DEVS per process ===')
for ticks,pid,cmd,socks,dev,other in sorted(rows):
    if not socks and not dev: continue
    print(f'PID {pid} {cmd[:70]}')
    for k in sorted(socks): print('    sock', k, 'fds', ','.join(socks[k][:4]))
    if dev: print('    dev', sorted(set(dev)))
    files=[x for x in other if not x.startswith(('/usr/lib','/oem/YoudaoDictPen/output/libs','/etc/miniapp','/userdata/miniapp/data','/userdisk/secondary/miniapp'))]
    if files: print('    file', sorted(set(files))[:12])