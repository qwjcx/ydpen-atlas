#!/bin/sh
# L6-06 vhuman - read-only server-side collection (rootfs_x unpacked tree)
set -e
R=${ROOTFS_X:?ROOTFS_X not set (rootfs_x root)}
V="$R/oem/YoudaoDictPen/output/vhuman"
L="$R/oem/YoudaoDictPen/output/libs/libvhumanoffline.so"
J="$R/oem/secondary/etc/miniapp/jsapis/libjsapi_export.so"
echo "== files =="
ls -lR "$V"
echo "== sha256 =="
sha256sum "$V"/conf.json "$V"/frames_weight_h256_w256.npz "$V"/model-weight-hash.npz "$V"/vhuman_96x96_fp16.rknn "$V"/scaling_frequency.sh.tmp "$V"/cnnblock/model.param "$V"/cnnblock/model.model
echo "== md5 cross (server vs asr cnnblock) =="
md5sum "$V"/cnnblock/* "$R/oem/YoudaoDictPen/output/asr/cnnblock/"* 2>/dev/null || true
sha256sum "$L" "$J"
echo "== headers =="
xxd -l 96 "$V"/vhuman_96x96_fp16.rknn
xxd -l 64 "$V"/cnnblock/model.model
head -c 1200 "$V"/scaling_frequency.sh.tmp
echo
echo "== scaling_frequency profile =="
wc -l -c "$V/scaling_frequency.sh.tmp"
grep -n "chip_name ==" "$V/scaling_frequency.sh.tmp" | head -20
grep -n 'rk3562' "$V/scaling_frequency.sh.tmp" | head -10
echo "== words.txt =="
ls -l "$V/words.txt" 2>&1 || true
find "$R/oem/YoudaoDictPen/output" -maxdepth 3 -name 'words.txt' -printf '%p %s\n'
