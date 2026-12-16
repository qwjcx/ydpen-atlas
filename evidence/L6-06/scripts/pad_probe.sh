#!/bin/sh
# L6-06 vhuman - read-only probe on device (run via: ssh ... 'sh -s' < pad_probe.sh)
# No host/port/IP literals; supply them on the ssh command line.
O=/oem/YoudaoDictPen/output
echo "== sizes =="
ls -lR "$O/vhuman" | head -30
echo "== md5 =="
md5sum "$O/vhuman/conf.json" "$O/vhuman/frames_weight_h256_w256.npz" "$O/vhuman/model-weight-hash.npz" "$O/vhuman/vhuman_96x96_fp16.rknn" "$O/vhuman/cnnblock/model.model" "$O/vhuman/cnnblock/model.param"
echo "== maps =="
for p in /proc/[0-9]*; do
  if grep -q libvhumanoffline "$p/maps" 2>/dev/null; then
    echo "PID $(basename "$p") $(cat "$p/comm" 2>/dev/null)"
    grep -i libvhumanoffline "$p/maps" | head -4
  fi
done
echo "== uresource =="
ls -la /userdisk/uresource 2>&1 | head -20
find /userdisk -maxdepth 6 -iname '*vhuman*' 2>/dev/null | head -10
echo "== tmp =="
ls -l /tmp 2>/dev/null | grep -i vhuman | head -5
echo "== applog keyword counts =="
grep -c -i vhuman /userdata/applog/*.log 2>/dev/null | head -20
