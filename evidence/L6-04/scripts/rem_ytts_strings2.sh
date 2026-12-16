R=${ROOTFS_X:?ROOTFS_X not set}
strings -a $R/oem/YoudaoDictPen/output/libs/libytts.so > /tmp/ytts_str.txt 2>/dev/null; grep -Ei 'backend|dlopen|dlsym|rknn|npu|hats|vocoder|acoustic|text2|tacotron|hifigan|vits|fastspeech|mnn|albert|onnx' /tmp/ytts_str.txt | sort -u | sed -n '1,120p'
echo '== path-ish'
grep -E '^/|\.so$|%s/|/%s|ts$|\.bin$|\.txt$|\.dic$' /tmp/ytts_str.txt | sort -u | sed -n '1,120p'
echo '== preinit/conf'
grep -Ei 'preInit|init|config|conf' /tmp/ytts_str.txt | grep -viE 'N[0-9]|_ZN|::|std::' | sort -u | sed -n '1,80p'