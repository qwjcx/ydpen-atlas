cd /userdisk/uresource/localdict || exit 1
for f in dictpen-charV2-patchV2.dat dictpen-ancientwordV2-patchV2.dat dictpen-phoneme-guideV2.dat dictpen-spellV2.dat 15421957452362630538 tts.bin IrregularWords dictpen-english-word-mnemonic-dictV2.dat; do
  printf '@@FILE %s %s\n' "$f" "$(stat -c %s "$f")"
  od -An -v -tx1 "$f" | tr -d ' \n'
  printf '\n'
done
echo '==DONE=='