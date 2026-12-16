: "${ROOTFS_X:?set ROOTFS_X to extracted rootfs_x path}"
set -u
N=${ROOTFS_X}/oem/YoudaoDictPen/output/nmt
echo '## 02_config_and_text (SNAP-2026-12-15, server unpack tree, read-only)'
echo
echo '=== transformer_c2e/model.cfg (341 B)'
sudo cat "$N/transformer_c2e/model.cfg"
echo
echo '=== transformer_c2e/checklist (1307 B, 20 lines)'
sudo cat "$N/transformer_c2e/checklist"
echo
echo '=== transformer_c2e/bpe_exclude.voc (114 B)'
sudo cat "$N/transformer_c2e/bpe_exclude.voc"
echo
echo '=== transformer_e2c/checklist (92 B, 2 lines)'
sudo cat "$N/transformer_e2c/checklist"
echo
echo '=== transformer_e2c has no model.cfg'
sudo test -e "$N/transformer_e2c/model.cfg" && echo present || echo absent
echo
echo '=== lang_resource files (name, bytes, first 60 bytes preview)'
for f in $(sudo ls "$N/transformer_c2e/lang_resource" "$N/transformer_c2e/lang_resource/Dic"); do :; done
sudo python3 - <<'PY'
import os
N=os.environ['ROOTFS_X']+'/oem/YoudaoDictPen/output/nmt/transformer_c2e/lang_resource'
for root,dirs,files in os.walk(N):
    for fn in sorted(files):
        p=os.path.join(root,fn); d=open(p,'rb').read()
        prev=d[:70].replace(b'\n',b'\\n').replace(b'\r',b'\\r')
        prev=bytes(c if 32<=c<127 or c>=128 else 63 for c in prev)
        print('%s\t%d\t%s' % (os.path.relpath(p,N), len(d), prev.decode('utf-8','replace')))
PY
echo
echo '=== llmModel boundary (L6-01 scope; listed for dir total only)'
sudo cat "$N/llmModel/model.cfg"
echo '-- tokenizer.txt first 2 lines (truncated 120 chars)'
sudo head -n 2 "$N/llmModel/tokenizer.txt" | cut -c1-120
echo
echo '=== per-subdir file counts / bytes'
for d in llmModel transformer_c2e transformer_e2c; do echo -n "$d files="; sudo find "$N/$d" -type f | wc -l; echo -n "$d bytes="; sudo find "$N/$d" -type f -printf '%s\n' | awk '{s+=$1} END{print s}'; done
echo 'total files='; sudo find "$N" -type f | wc -l
echo 'total bytes='; sudo find "$N" -type f -printf '%s\n' | awk '{s+=$1} END{print s}'