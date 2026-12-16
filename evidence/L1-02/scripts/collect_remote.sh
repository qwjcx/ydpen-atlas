#!/bin/sh
# L1-02 remote collection (recorded 2026-12-15, re-run 2026-12-16 for this card).
# Placeholders: <server-key>, <server-host>, <server-port>, <server-user>, <rootfs>
#   <rootfs> = server-side extracted system_a rootfs directory (relative layout system/lib/modules, etc/init.d, usr/bin).
# No credentials or absolute local paths are stored in this file.

SSH="ssh -i <server-key> -p <server-port> <server-user>@<server-host>"

# 1) module list on disk
#   ls -l <rootfs>/system/lib/modules
# 2) scripts that load modules (evidence 05..08, 13, 14)
$SSH "sudo cat <rootfs>/usr/bin/load_module.sh"
$SSH "sudo cat <rootfs>/usr/bin/S40network"
$SSH "sudo sed -n '606,650p' <rootfs>/etc/init.d/S01systeminit"
$SSH "sudo cat <rootfs>/etc/profile.d/bootenv.sh"
$SSH "sudo grep -rnE 'insmod|rmmod|modprobe' <rootfs>/etc/init.d <rootfs>/etc/profile.d <rootfs>/usr/bin | head -80"
# 3) .modinfo for all 42 .ko (script: scripts/ko_modinfo.py)
$SSH "sudo python3 - <rootfs>/system/lib/modules" < scripts/ko_modinfo.py > 09_ko_modinfo.txt
# 4) local derivation from SNAP-2026-12-15 meta (script: scripts/build_local_evidence.py)
#   inputs: ../fw_dump/meta/{cmdline,modules,devices,uname,version,dmesg}.txt, ../fw_dump/{SHA256SUMS,proc_partitions.txt,by_name.txt}, inventory.json
python3 scripts/build_local_evidence.py
