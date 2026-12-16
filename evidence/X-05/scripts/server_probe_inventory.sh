#!/bin/sh
# X-05 read-only: firmware file inventory from rootfs_x (relative paths in output)
set -u
R="${ROOTFS_X:?set ROOTFS_X to the rootfs_x directory}"
cd "$R" || exit 1
echo '# X-05 firmware files in rootfs_x (paths relative to rootfs_x)'
echo '# fields: path | mode owner | bytes | sha256 | first 24 bytes hex | strings head'
for f in etc/firmware/aw8680x_flash_app.bin usr/lib/firmware/aw8680x_flash_boot.bin usr/lib/firmware/aw8680x_sram.bin usr/lib/firmware/aw883xx_acf.bin usr/lib/firmware/bes2600_dpd.bin usr/lib/firmware/bes2600_factory.txt usr/lib/firmware/best2002_fw_boot_sdio.bin usr/lib/firmware/best2002_fw_sdio.bin usr/lib/firmware/best2002_fw_sdio_btrf.bin usr/lib/firmware/best2002_fw_sdio_nosignal.bin; do
  echo "--- $f"
  stat -c 'mode=%a owner=%U:%G bytes=%s' "$f"
  sha256sum "$f" | cut -d' ' -f1
  od -An -tx1 -N 24 "$f" | tr -d '\n' | tr -s ' '; echo
  strings -n 6 "$f" 2>/dev/null | head -n 5 | tr '\t' ' '
done
echo '--- usr/lib/firmware/rtlbt (directory listing)'
ls -la usr/lib/firmware/rtlbt
echo '--- totals'
echo "file_count=$(ls etc/firmware/*.bin usr/lib/firmware/*.bin usr/lib/firmware/*.txt | wc -l)"
echo "total_bytes=$(stat -c %s etc/firmware/*.bin usr/lib/firmware/*.bin usr/lib/firmware/*.txt | awk '{s+=$1} END{print s}')"
echo "usr_lib_firmware_bytes=$(stat -c %s usr/lib/firmware/*.bin usr/lib/firmware/*.txt | awk '{s+=$1} END{print s}')"
echo '--- symlinks (as resolved inside rootfs_x)'
echo "lib -> $(readlink lib)"; echo "vendor -> $(readlink vendor)"
echo END