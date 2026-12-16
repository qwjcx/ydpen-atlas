#!/bin/sh
# Read-only: read /rockchip-test/power_lost_test.sh out of the userdata ext4 image.
# Run on the analysis server: sh collect_userdata_img.sh <server-data>/fw_dump/userdata.img
IMG="${1:?usage: collect_userdata_img.sh <userdata.img>}"
sha256sum "$IMG"
echo '---DEBUGFS---'
printf '%s\n' 'stat /rockchip-test/power_lost_test.sh' 'cat /rockchip-test/power_lost_test.sh' | debugfs -c "$IMG" 2>&1
