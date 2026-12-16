: "${ROOTFS_X:?set ROOTFS_X to extracted rootfs_x path}"
echo '## 07_live_pen (read-only ssh, 2026-12-16 session; host/serial not recorded)'
echo
echo '=== mounts (relevant)'
cat /proc/mounts | grep -E ' /userdata | /userdisk | /oem '
echo
echo '=== /userdata top-level entries (names only)'
ls -1 /userdata 2>&1 | head -n 30
echo
echo '=== NMT-like files under /userdata (maxdepth 5)'
find /userdata -maxdepth 5 \( -iname '*nmt*' -o -iname 'transformer_*' -o -iname 'model.npz' -o -iname 'model.cfg' -o -iname 'model.dat' -o -iname 'model-*qsh*' \) 2>/dev/null | head -n 30
echo
echo '=== NMT-like files under /userdisk (maxdepth 5)'
find /userdisk -maxdepth 5 \( -iname '*nmt*' -o -iname 'transformer_*' -o -iname 'model.npz' -o -iname 'model.cfg' -o -iname 'model.dat' \) 2>/dev/null | head -n 30
echo
echo '=== NMT-like files under /mnt (maxdepth 5)'
find /mnt -maxdepth 5 \( -iname '*nmt*' -o -iname 'transformer_*' -o -iname 'model.npz' -o -iname 'model-*qsh*' \) 2>/dev/null | head -n 30
echo
echo '=== /oem/YoudaoDictPen/output/nmt files (relative path + bytes)'
cd /oem/YoudaoDictPen/output/nmt && find . -type f | sort | while read f; do echo "${f#./} $(wc -c < "$f")"; done
echo
echo '=== processes mapping NMT libraries'
for p in /proc/[0-9]*; do if grep -q -E 'libmini-nmt|libqwen2translate|libyddal_base_nmt' "$p/maps" 2>/dev/null; then echo "pid=${p#/proc/} comm=$(cat $p/comm 2>/dev/null)"; grep -E 'libmini-nmt|libqwen2translate|libyddal_base_nmt' "$p/maps" | awk '{print $6}' | sort -u | sed 's/^/  /'; fi; done | head -n 40
echo '=== observed nmt model files in /userdata or /userdisk: none (only 4 prior probe scripts under /userdata/local/tmp)'