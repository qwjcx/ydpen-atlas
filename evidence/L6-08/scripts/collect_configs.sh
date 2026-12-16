#!/bin/sh
# L6-08 config collection (read-only). Usage: ssh ... 'sudo sh -s -- <rootfs_x>' < collect_configs.sh
set -e
R="$1"
[ -n "$R" ] || { echo 'rootfs arg required' >&2; exit 2; }
CFG="$R/oem/YoudaoDictPen/output/configs"
echo '########## configs directory listing'
ls -la "$CFG" "$CFG/speechasr" "$CFG/poemrecite" "$CFG/audiogain"
echo '########## sha256 of config candidates'
for f in \
  "$R/etc/miniapp/resources/cfg.json" \
  "$R/etc/miniapp/resources/env.json" \
  "$R/etc/miniapp/resources/local_packages.json" \
  "$R/etc/miniapp/resources/local_deviceinfo.json" \
  "$R/oem/secondary/etc/miniapp/resources/local_packages.json" \
  "$CFG/zlog_miniapp.conf" \
  "$CFG/zlog_soundplayer.conf" \
  "$CFG/zlog_soundrecord.conf" \
  "$CFG/zlog_resourcemanager.conf" \
  "$CFG/yd_dbus_session.conf" \
  "$CFG/bf.bin" \
  "$CFG/youdao_afe_lim.bin" \
  "$CFG/audiogain/youdao_player_lim.bin" \
  "$CFG/poemrecite/poemrecite.json" \
  "$CFG/speechasr/speechasr.json" \
  "$R/oem/YoudaoDictPen/output/ocr/rk3562.cfg" \
  "$R/oem/YoudaoDictPen/output/asr/conf.json" \
  "$R/oem/YoudaoDictPen/output/nmt/transformer_c2e/model.cfg" \
  "$R/oem/YoudaoDictPen/output/nmt/transformer_c2e/checklist" \
  "$R/oem/YoudaoDictPen/output/nmt/llmModel/model.cfg" \
  "$R/oem/YoudaoDictPen/output/nmt/llmModel/tokenizer.txt" \
  "$R/oem/YoudaoDictPen/output/tts/Fontsyd/model/conf.json" \
  "$R/oem/YoudaoDictPen/output/vhuman/conf.json"; do
  if [ -f "$f" ]; then printf '%s  %s  %s\n' "$(sha256sum "$f" | cut -d' ' -f1)" "$(wc -c < "$f")" "$f"; else echo "MISSING  $f"; fi
done
echo '########## text configs (verbatim, secrets redacted)'
for f in \
  "$R/etc/miniapp/resources/cfg.json" \
  "$R/etc/miniapp/resources/env.json" \
  "$R/etc/miniapp/resources/local_packages.json" \
  "$R/oem/secondary/etc/miniapp/resources/local_packages.json" \
  "$CFG/zlog_miniapp.conf" \
  "$CFG/zlog_soundplayer.conf" \
  "$CFG/zlog_soundrecord.conf" \
  "$CFG/zlog_resourcemanager.conf" \
  "$CFG/yd_dbus_session.conf" \
  "$CFG/poemrecite/poemrecite.json" \
  "$CFG/speechasr/speechasr.json" \
  "$R/oem/YoudaoDictPen/output/ocr/rk3562.cfg" \
  "$R/oem/YoudaoDictPen/output/nmt/transformer_c2e/model.cfg" \
  "$R/oem/YoudaoDictPen/output/nmt/llmModel/model.cfg"; do
  echo "===== ${f#$R/}"
  sed -E 's/("(appKey|appSecret|keyId|secretKey|dictpen_keyid|secret|password|token)"[[:space:]]*:[[:space:]]*)"[^"]*"/\1"[REDACTED]"/g' "$f"
  echo
done
echo '===== etc/miniapp/resources/local_deviceinfo.json (digits masked)'
sed -E 's/[0-9]+/<N>/g' "$R/etc/miniapp/resources/local_deviceinfo.json"; echo
echo '########## binary configs hex (first 192 bytes)'
for f in "$CFG/bf.bin" "$CFG/youdao_afe_lim.bin" "$CFG/audiogain/youdao_player_lim.bin"; do
  echo "===== ${f#$R/}"
  od -An -v -tx1 -N192 "$f"
done
echo '########## asr conf.json (verbatim)'
cat "$R/oem/YoudaoDictPen/output/asr/conf.json"; echo
echo '########## tts conf.json (verbatim)'
cat "$R/oem/YoudaoDictPen/output/tts/Fontsyd/model/conf.json"; echo
echo '########## vhuman conf.json (verbatim)'
cat "$R/oem/YoudaoDictPen/output/vhuman/conf.json"; echo
echo '########## processor/thread hints: /proc/<miniapp|SoundRecord|SoundPlayer> on pen is separate probe'