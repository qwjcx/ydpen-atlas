#!/bin/sh
# X-05 read-only: /etc/iqfiles inventory and JSON shape
set -u
R="${ROOTFS_X:?set ROOTFS_X to the rootfs_x directory}"
cd "$R/etc/iqfiles" || exit 1
echo '# X-05 etc/iqfiles inventory (bytes sha256 name)'
for f in *.json; do printf '%s %s %s\n' "$(stat -c %s "$f")" "$(sha256sum "$f" | cut -d' ' -f1)" "$f"; done
echo '# top-level keys per file (python3 json) and sensor_calib entry count'
python3 - <<'PY'
import json,glob,os
for p in sorted(glob.glob('*.json')):
    d=json.load(open(p,encoding='utf-8'))
    sc=d.get('sensor_calib')
    print(os.path.basename(p), 'keys='+','.join(d.keys()), 'sensor_calib_entries='+str(len(sc) if isinstance(sc,dict) else '-'))
PY
echo END