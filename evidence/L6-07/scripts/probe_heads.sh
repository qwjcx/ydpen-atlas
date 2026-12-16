#!/bin/sh
# Read-only probe: first 256 bytes of every localdict file as hex (od)
cd /userdisk/uresource/localdict || exit 1
for f in *; do
  [ -f "$f" ] || continue
  printf '@@FILE %s\n' "$f"
  od -An -v -tx1 -N256 "$f" | tr -d ' \n'
  printf '\n'
done
echo '==DONE=='
