#!/usr/bin/env python3
"""derive_noguardian.py - replay the guardian coverage split from the W0 ps capture.

For every PS_FULL row build the parent chain (PPID links) and classify:
  - guarded   : the process itself is guardian_run, or its ancestor chain reaches one
  - unguarded : no guardian_run anywhere in its ancestor chain
Prints (a) the 14 guardian rows, (b) service daemons that are NOT under any
guardian_run, with parent chain, (c) counts.
Input : evidence/L2-04/01_ps.txt (default)
Usage : python evidence/L2-02/scripts/derive_noguardian.py [ps_txt]
"""
import sys, re, os

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
p = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'evidence', 'L2-04', '01_ps.txt')
lines = open(p, encoding='utf-8', errors='ignore').read().splitlines()
rows = []
in_ps = False
for ln in lines:
    if ln.startswith('### '):
        in_ps = (ln.strip() == '### PS_FULL'); continue
    if not in_ps or ln.startswith('PID ') or not ln.strip(): continue
    m = re.match(r'^\s*(\d+)\s+(\d+)\s+(\S+)\s+(\d+)\s+(\S+)\s+(\S+)\s+(.*)$', ln)
    if m:
        rows.append(dict(pid=int(m.group(1)), ppid=int(m.group(2)), user=m.group(3),
                         stat=m.group(5), cmd=m.group(7).strip()))
by = {r['pid']: r for r in rows}

def chain(pid):
    out = []; seen = set()
    while pid and pid in by and pid not in seen:
        seen.add(pid); out.append(by[pid]); pid = by[pid]['ppid']
    return out

def guarded(pid):
    return any('/usr/bin/guardian_run' in r['cmd'] for r in chain(pid))

# Service daemons expected from init scripts (L2-04 §3). Matched by argv substring.
SERVICES = [
    ('rkaiq_3A_server', r'rkaiq_3A_server'),
    ('dbus-daemon', r'dbus-daemon --system'),
    ('syslogd', r'/sbin/syslogd'),
    ('klogd', r'/sbin/klogd'),
    ('dhcpcd (all 4 procs)', r'dhcpcd: '),
    ('watch_ntpd.sh', r'watch_ntpd\.sh'),
    ('dnsmasq', r'/usr/sbin/dnsmasq'),
    ('crond', r'\bcrond\b'),
    ('input-event-daemon', r'input-event-daemon -v'),
    ('hciattach', r'hciattach -s 1500000'),
]
print('# guardian coverage split from PS_FULL (evidence/L2-04/01_ps.txt)')
print('ps_rows=%d' % len(rows))
print('rows_under_guardian_chain=%d' % sum(1 for r in rows if guarded(r['pid'])))
print('guardian_rows=%d' % sum(1 for r in rows if '/usr/bin/guardian_run' in r['cmd']))
print()
print('## SERVICE DAEMONS WITHOUT guardian_run IN ANCESTOR CHAIN')
for label, pat in SERVICES:
    hits = [r for r in rows if re.search(pat, r['cmd'])]
    for r in hits:
        ch = ' <- '.join('%d %s' % (x['pid'], x['cmd'].split()[0]) for x in chain(r['pid']))
        print('%-22s pid=%-5d ppid=%-5d guarded=%s  chain: %s' % (label, r['pid'], r['ppid'], guarded(r['pid']), ch))
    if not hits:
        print('%-22s (not present in this capture)' % label)
print()
print('## CHILDREN-OF-GUARDIAN-CHAIN (for contrast, all guarded non-guardian rows)')
for r in rows:
    if '/usr/bin/guardian_run' in r['cmd']: continue
    if guarded(r['pid']):
        print('  pid=%-5d ppid=%-5d %s' % (r['pid'], r['ppid'], r['cmd']))
