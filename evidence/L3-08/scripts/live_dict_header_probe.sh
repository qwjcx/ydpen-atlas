#!/bin/sh
D=/userdisk/uresource/localdict
echo '== count files:' $(ls "$D" | wc -l) ' dat:' $(ls "$D" | grep -c '\.dat$') ' patch:' $(ls "$D" | grep -c 'patch') ' verify:' $(ls "$D" | grep -c '\.verify$')
for f in dictpen-charV2.dat dictpen-charV2-patchV2.dat dictpen-universal-search-dictV2.dat dictpen-spellV2.dat; do
  echo "== $f size=$(stat -c %s "$D/$f" 2>/dev/null)"
  head -c 96 "$D/$f" 2>/dev/null | od -An -tx1 -v | head -6
  head -c 96 "$D/$f" 2>/dev/null | tr -c '\040-\176' '.' | head -c 200; echo
done
echo '== verify sample:'
for f in dictpen-charV2.dat.verify dictpen-spellV2.dat.verify; do echo "$f -> $(cat "$D/$f" 2>/dev/null)"; done
echo '== other top-level dirs on /userdisk (names):'
ls -d /userdisk/*/ 2>/dev/null | head -20
echo DONE