#!/bin/sh
# read erofs inode metadata directly from the system_a.img image (read-only)
IMG="$1"
[ -f "$IMG" ] || { echo "image required"; exit 2; }
for p in /usr/bin/busybox /usr/bin/mount /usr/bin/ping /usr/libexec/ssh-keysign /usr/libexec/dbus-daemon-launch-helper /usr/bin/su /etc/shadow /root /usr/bin /usr/bin/run_uevent_monitor /usr/bin/run_input_event_monitor /etc/mdev.conf /tmp /usr/bin/guardian_run /usr/libexec/gstreamer-1.0/gst-ptp-helper /usr/bin/clockdiff /usr/bin/traceroute6 /usr/bin/umount; do
  echo "=== $p"
  sudo dump.erofs --path="$p" "$IMG" 2>&1 | head -25
done
