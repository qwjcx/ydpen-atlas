R=${ROOTFS_X:?ROOTFS_X not set}
echo '== libytts strings filtered'
strings -a $R/oem/YoudaoDictPen/output/libs/libytts.so | grep -Ei 'Fontsyd|frontend|conf\.json|\.rknn|tts\.bin|model_path|npu_voc|am_enc|am_dec|/voc|rknn_|ttsapi|late_rule|tn_rules|vocabulary|prosody|homograph|\.fst|darts|mecab|\.npz|\.dat|char\.bin|matrix\.bin|rule' | sort -u | sed -n '1,200p'
echo '== count'
strings -a $R/oem/YoudaoDictPen/output/libs/libytts.so | wc -l