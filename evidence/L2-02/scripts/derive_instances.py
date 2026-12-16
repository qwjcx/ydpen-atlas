#!/usr/bin/env python3
"""derive_instances.py - replay guardian_run runtime rows from the W0 ps capture.

Input : evidence/L2-04/01_ps.txt  (Tier 1, snapshot SNAP-2026-12-15)
Output: deterministic text table: 14 guardian_run processes, their direct
        children, and /proc detail (PPid, State, Uid, CapEff, fds) parsed from
        the ### PROC_DETAIL blocks.
Usage : python evidence/L2-02/scripts/derive_instances.py [ps_txt]
"""
import sys, re, os

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
p = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'evidence', 'L2-04', '01_ps.txt')
text = open(p, encoding='utf-8', errors='ignore').read()
lines = text.splitlines()

# ---- PS_FULL ----
ps = []
in_ps = False
for ln in lines:
    if ln.startswith('### '):
        in_ps = (ln.strip() == '### PS_FULL'); continue
    if not in_ps: continue
    if ln.startswith('PID ') or not ln.strip(): continue
    m = re.match(r'^\s*(\d+)\s+(\d+)\s+(\S+)\s+(\d+)\s+(\S+)\s+(\S+)\s+(.*)$', ln)
    if m:
        ps.append(dict(pid=int(m.group(1)), ppid=int(m.group(2)), user=m.group(3),
                       pgid=int(m.group(4)), stat=m.group(5), elapsed=m.group(6), cmd=m.group(7).strip()))

# ---- PROC_DETAIL ----
detail = {}
cur = None
for ln in lines:
    m = re.match(r'^--- PID (\d+)\s*$', ln)
    if m:
        cur = int(m.group(1)); detail[cur] = []; continue
    if ln.startswith('### '): cur = None; continue
    if cur is not None: detail[cur].append(ln)

def dget(pid, key):
    for ln in detail.get(pid, []):
        if ln.startswith(key + ':'):
            return ln.split(':', 1)[1].strip()
        if ln.startswith(key + '='):
            return ln.split('=', 1)[1].strip()
    return None

def fds_of(pid):
    out = []; on = False
    for ln in detail.get(pid, []):
        if ln.strip() == 'fds:': on = True; continue
        if on:
            if ln.startswith('mapped_files') or ln.startswith('--- '): break
            m = re.match(r'^\s*(\d+) -> (.*)$', ln)
            if m: out.append('%s->%s' % (m.group(1), m.group(2).strip()))
    return ' '.join(out)

G = '/usr/bin/guardian_run'
guards = [r for r in ps if G in r['cmd'] and not r['cmd'].startswith('cmdline')]
print('# guardian_run instances from PS_FULL (snapshot capture: evidence/L2-04/01_ps.txt)')
print('total_ps_rows=%d' % len(ps))
print('guardian_run_rows=%d' % len(guards))
print('distinct_managed_entries=%d' % len(set(r['cmd'].split(G, 1)[1].strip() for r in guards)))
print('all_ppid_eq_1=%s' % all(r['ppid'] == 1 for r in guards))
print('all_state_S=%s' % all(r['stat'].startswith('S') for r in guards))
print()
print('## INSTANCES')
print('PID\tPPID\tSTAT\tELAPSED\tARGS')
for r in sorted(guards, key=lambda x: x['pid']):
    print('%d\t%d\t%s\t%s\t%s' % (r['pid'], r['ppid'], r['stat'], r['elapsed'], r['cmd']))
print()
print('## DIRECT_CHILDREN (rows whose PPID is a guardian pid)')
gpid = set(r['pid'] for r in guards)
print('GUARDIAN_PID\tCHILD_PID\tCHILD_USER\tCHILD_STAT\tCHILD_CMD')
for g in sorted(guards, key=lambda x: x['pid']):
    kids = [r for r in ps if r['ppid'] == g['pid']]
    for c in kids:
        print('%d\t%d\t%s\t%s\t%s' % (g['pid'], c['pid'], c['user'], c['stat'], c['cmd']))
    if not kids: print('%d\t-\t-\t-\t(no direct child at capture time)' % g['pid'])
print()
print('## PROC_DETAIL (parsed for each guardian pid)')
print('PID\tPPid\tState\tUid\tGid\tThreads\tCapEff\tNoNewPrivs\tcwd\texe\tfds')
for g in sorted(guards, key=lambda x: x['pid']):
    pid = g['pid']; st = detail.get(pid)
    if not st:
        print('%d\t(no PROC_DETAIL block)' % pid); continue
    print('%d\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s' % (
        pid, dget(pid, 'PPid'), (dget(pid, 'State') or '').split()[0],
        ' '.join((dget(pid, 'Uid') or '').split()), ' '.join((dget(pid, 'Gid') or '').split()),
        dget(pid, 'Threads'), dget(pid, 'CapEff'),
        dget(pid, 'NoNewPrivs'), dget(pid, 'cwd'), dget(pid, 'exe'), fds_of(pid)))
print()
print('## COUNTS')
print('detail_blocks_for_guardians=%d/%d' % (sum(1 for g in guards if g['pid'] in detail), len(guards)))
print('uid_all_zero=%s' % all((dget(g['pid'], 'Uid') or '').split()[:4] == ['0', '0', '0', '0'] for g in guards))
print('capeff_all_full=%s' % all(dget(g['pid'], 'CapEff') == '000001ffffffffff' for g in guards))
print('fds_all_devnull_console=%s' % all(all(x in fds_of(g['pid']) for x in ('0->/dev/null', '1->/dev/console', '2->/dev/console')) for g in guards))
print('unredacted_sn_like_token_present=%s' % bool(re.search(r'MEB0\d{10,}', text)))
