#!/bin/sh
D=/userdisk/uresource/localdict
for f in dictpen-charV2.dat dictpen-universal-search-dictV2.dat; do
  echo "== $f"
  od -Ax -tx1 -v -N120 "$D/$f"
done
echo DONE