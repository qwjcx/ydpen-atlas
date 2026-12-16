#!/bin/sh
IMG="$1"
for pair in "busybox 65198464" "mount 65776449" "ssh-keysign 71326208" "passwd 1975656"; do
  set -- $pair
  off=$(( $2 * 32 ))
  echo "=== $1 nid=$2 off=$off"
  sudo dd if="$IMG" bs=1 skip=$off count=32 2>/dev/null | od -A d -t x1
done
