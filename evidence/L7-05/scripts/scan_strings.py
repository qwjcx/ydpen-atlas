#!/usr/bin/env python3
# Read-only keyword scan over an unpacked rootfs tree (default: env ROOTFS_X).
import os, sys, json, re
ROOT = os.environ['ROOTFS_X']
KW = [
  'log-reporter','log_reporter','logReporter','LogReporter','sdk-log','rlogs','ziplog','api-monitor','log/upload','logupload','uploadlog','uploadLog',
  'ReportManager','reportmanager','report_manager','LogManager','logmanager','logManager','LogUpload','upload_log','reportLog','logReport',
  'event/report','batch/report','log/report','report/log','/log/','dictpen-server','hardware/report','applog','logSpy','initLogSpy','uploadStartupLog','printReport','clearReport','writeErrorLog','writeToFile',
]
MAX = 80 * 1024 * 1024
def ctx(data, i, n=70):
    a = max(0, i-n); b = min(len(data), i+n)
    s = data[a:b].decode('latin-1', 'replace')
    s = re.sub(r'[^\x20-\x7e]', ' ', s)
    return re.sub(r'\s+',' ', s).strip()[:190]
hits = {}
for dp, dn, fn in os.walk(ROOT):
    for f in fn:
        p = os.path.join(dp, f)
        if os.path.islink(p): continue
        try:
            st = os.stat(p)
        except OSError: continue
        if st.st_size == 0 or st.st_size > MAX: continue
        try:
            data = open(p,'rb').read()
        except OSError: continue
        rel = os.path.relpath(p, ROOT)
        for kw in KW:
            b = kw.encode()
            c = data.count(b)
            if c:
                rec = hits.setdefault(rel, {'size': st.st_size, 'kw': {}})
                samples = []
                idx = -1
                for _ in range(3):
                    idx = data.find(b, idx+1)
                    if idx < 0: break
                    samples.append(ctx(data, idx))
                rec['kw'][kw] = {'n': c, 'samples': samples}
out = os.environ['OUT']
os.makedirs(os.path.dirname(out), exist_ok=True)
json.dump({'root': 'ROOTFS_X', 'files_with_hits': len(hits), 'hits': hits}, open(out,'w'), ensure_ascii=False)
print('files_with_hits', len(hits))
for rel in sorted(hits, key=lambda k: -sum(v['n'] for v in hits[k]['kw'].values()))[:60]:
    rec = hits[rel]
    print(rel, rec['size'], {k: v['n'] for k, v in rec['kw'].items()})