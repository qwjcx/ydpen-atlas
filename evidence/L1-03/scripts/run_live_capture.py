#!/usr/bin/env python3
"""Run collect_live_ab.sh over ssh (read-only) and write 07_live_runtime.txt.
Usage: python run_live_capture.py --ssh "ssh -i <key> -p <port> root@<pen>" "
"""
import subprocess, sys, os, argparse
HERE = os.path.dirname(os.path.abspath(__file__)); BUCKET = os.path.dirname(HERE)
ap = argparse.ArgumentParser()
ap.add_argument('--ssh', required=True)
ap.add_argument('--script', default=os.path.join(HERE, 'collect_live_ab.sh'))
ap.add_argument('--out', default=os.path.join(BUCKET, '07_live_runtime.txt'))
a = ap.parse_args()
data = open(a.script, 'rb').read()
p = subprocess.run(a.ssh + ' sh', shell=True, input=data, capture_output=True)
out = p.stdout + (b'\n# stderr:\n' + p.stderr if p.stderr else b'')
open(a.out, 'wb').write(out)
print('rc=%d bytes=%d' % (p.returncode, len(out)))
