#!/bin/sh
ROOT="${ROOTFS_X:-$(getent passwd ydpen 2>/dev/null | cut -d: -f6)/ydpen/data/rootfs_x}"
cd "$ROOT" || exit 1
echo "ROOTFS=rootfs_x"
echo "== shebang scripts under usr/bin usr/sbin etc opt rockchip-test =="
for d in usr/bin usr/sbin etc opt rockchip-test usr/local/bin usr/local/sbin; do
  [ -d "$d" ] || continue
  find "$d" -maxdepth 6 -type f -size -200k 2>/dev/null | while read f; do
    h=$(head -c 2 "$f" 2>/dev/null)
    if [ "$h" = "#!" ]; then
      first=$(head -n 1 "$f" | tr -d '\r')
      mode=$(stat -c '%a' "$f" 2>/dev/null)
      sz=$(stat -c '%s' "$f")
      echo "SCRIPT|$f|$mode|$sz|$first"
    fi
  done
done
echo "== /etc top-level listing =="
ls -la etc 2>/dev/null | head -100
