: "${ROOTFS_X:?set ROOTFS_X to extracted rootfs_x path}"
set -u
R=${ROOTFS_X}
L=$R/oem/YoudaoDictPen/output/libs
echo '## 06_libs (SNAP-2026-12-15, relative paths; read-only)'
echo
echo '=== sizes and sha256'
for f in libmini-nmt.so libyddal_base_nmt.so; do sudo stat -c '%n %s %a' "$L/$f"; sudo sha256sum "$L/$f"; done
echo
echo '=== libmini-nmt.so dynamic NEEDED/SONAME'
sudo readelf -d "$L/libmini-nmt.so" | grep -E 'NEEDED|SONAME'
echo '--- defined dynsym FUNC/OBJECT names (14 expected)'
sudo readelf --dyn-syms -W "$L/libmini-nmt.so" | awk '$7!="UND" && ($4=="FUNC"||$4=="OBJECT") && $8!="" {print $4,$8}' | c++filt
echo
echo '=== libyddal_base_nmt.so dynamic NEEDED/SONAME (28 NEEDED incl. ld-linux)'
sudo readelf -d "$L/libyddal_base_nmt.so" | grep -E 'NEEDED|SONAME'
echo '--- dynsym counts'
sudo readelf --dyn-syms -W "$L/libyddal_base_nmt.so" | awk 'NR>3 && NF>=8 {n++; if($7=="UND")u++; else d++} END{print "named_total="n" defined="d" undef="u}'
echo '--- defined non-std exported names containing Translator/nmt (demangled)'
sudo readelf --dyn-syms -W "$L/libyddal_base_nmt.so" | awk '$7!="UND" && $8!="" {print $8}' | c++filt | grep -E 'YAsyncLocalTranslator|YLocalTranslator|loadNmtPatch|[Nn]mt' | grep -v 'std::' | sort -u | head -n 40
echo
echo '=== selected strings libmini-nmt.so (no build path)'
sudo strings -n 4 "$L/libmini-nmt.so" | grep -E '^(YNMT|Oops|Youdao offline|有道| version = |version = |libmini-nmt|.*\.0817|model\.npz|/model\.npz|YBBENCI|trans\.codec|_quantscale_|quanto|/Dic/jieba\.dict\.utf8|/default_|is the minimum required|but current ynmt|Please update|invalid header of footer|npz file invalid|patchs size|not valid dict folder|no such parameter|invalid model used|NPU model)' | sort -u | head -n 50
echo
echo '=== selected strings libyddal_base_nmt.so (sanitized; build path line omitted)'
sudo strings -n 4 "$L/libyddal_base_nmt.so" | grep -E '^(/oem/YoudaoDictPen/output/nmt/|/llmModel/|e2c|c2e|=localAiTrans|localTransThreadFunc|loadNmtPatch|=nmt=|#### local nmt result|libmini-nmt.so|libyddal_base_nmt.so|/oem/YoudaoDictPen/output/localdict/patch)' | sort -u | head -n 40
echo
echo '=== consumers mentioning libyddal_base_nmt.so (byte scan + NEEDED confirm)'
sudo grep -r -a -l 'libyddal_base_nmt.so' "$L" "$R/usr/bin" "$R/usr/lib" "$R/etc/miniapp" "$R/oem/secondary" 2>/dev/null | head -n 20
for f in $(sudo grep -r -a -l 'libyddal_base_nmt.so' "$L" "$R/usr/bin" "$R/usr/lib" "$R/etc/miniapp" "$R/oem/secondary" 2>/dev/null); do if sudo readelf -d "$f" 2>/dev/null | grep -q 'NEEDED.*libyddal_base_nmt.so'; then echo "NEEDED $f"; fi; done | head -n 20
echo
echo '=== sanity: grep -l transformer_c2e inside nmt dir'
sudo grep -r -a -l 'transformer_c2e' "$R/oem/YoudaoDictPen/output/nmt" | head -n 10