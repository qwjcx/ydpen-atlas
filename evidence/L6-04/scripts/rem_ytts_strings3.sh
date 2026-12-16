echo '== conf keys / font path'
grep -aE 'encoder_path|decoder_path|voc_path|input_scale|mask_scale|Fontsyd|frontend/|model_path|initConf|\.rknn|tts\.bin|rnnoise|backend' /tmp/ytts_str.txt | sort -u | grep -vE '_ZN|N5|std::' | head -80
echo '== ttsapi/http'
grep -aE 'https?://|ttsapi' /tmp/ytts_str.txt | sort -u | head -20
echo '== model name list (mnn/npz/fst/dat)'
grep -aE '\.(mnn|npz|fst|dat|dic)\.?|youxiao|bert_prosody|model\.uk' /tmp/ytts_str.txt | sort -u | head -60