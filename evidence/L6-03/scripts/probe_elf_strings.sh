#!/bin/sh
# Read-only ELF/strings probe for L6-03 ASR (run on server against rootfs_x).
# Usage: ROOTFS_X=<unpacked rootfs_x> OUT_DIR=<out dir> sh probe_elf_strings.sh
set -u
: "${ROOTFS_X:?ROOTFS_X not set}"
: "${OUT_DIR:?OUT_DIR not set}"
R="$ROOTFS_X/oem/YoudaoDictPen/output"
LIB="$R/libs/libyasr2.so"
SR="$R/SoundRecord"
mkdir -p "$OUT_DIR"
SAN='(^|/)(home|opt|data1)/|work''space|/build'
echo "=== libyasr2.so stat/sha256 ===" > "$OUT_DIR/10_libyasr2_strings.txt"
(cd "$ROOTFS_X" && stat -c '%n %s %a' oem/YoudaoDictPen/output/libs/libyasr2.so && sha256sum oem/YoudaoDictPen/output/libs/libyasr2.so) >> "$OUT_DIR/10_libyasr2_strings.txt"
{
  echo "=== readelf -d libyasr2.so ==="
  readelf -d "$LIB" | sed -n '1,45p'
  echo "=== ydasroffline dynsym rows ==="
  readelf -Ws "$LIB" | grep ydasroffline | awk '{print $2, $3, $5, $6, $7, $8}' | head -30
  echo "=== redaction note ==="
  echo "compiler/build path strings are excluded from this excerpt."
  printf 'matched_sanitizer_counts: root_home=%s root_opt=%s dir_data1=%s ws=%s\n' \
    "$(strings -n 3 "$LIB" | grep -cE '(^|/)home/' || true)" \
    "$(strings -n 3 "$LIB" | grep -cE '(^|/)opt/' || true)" \
    "$(strings -n 3 "$LIB" | grep -cE '(^|/)data1/' || true)" \
    "$(strings -n 3 "$LIB" | grep -ciE 'work''space' || true)"
  echo "=== libyasr2.so selected strings (sanitized, sorted unique) ==="
  strings -n 3 "$LIB" | grep -E '^(Start LoadConf\.|End LoadConf\.|conf\.json|conf file not exist\.| read error|models|am_thread_num|log_level|model_type|output_interface_format|encoder_extra_cnn_model_rootdir|normalize_model_file|ctc_model_file|encoder_model_file|decoder_model_file|words_file|Start InitASREngine\.|End InitASREngine\.|InitASR time_use = |query_context_file|search_type|wfst|tlgfst_file|carpa_file| tlgfst_file file not exist\.|tlgfile=|carpafile=|lm_model_file|lm_type|num_bins|sample_rate|feat_left_ctx|feat_chunk_size|do_homophone|pinyin2homophone_file|char2pinyin_file|word2pinyin_file|num_head|quant|max_cache_chunk_size|right_chunk_size|lm_layer|decoder_subsampling_l2r_model_rootdir|decoder_subsampling_r2l_model_rootdir|encoder_use_extra_cnn_model|decoder_subsampling|decoder_ffn_active_fun|transformer_model->InitModels error|decode_ready=false|num_threads|encoder_model_path|decoder_model_path|normalize_model_path|ctc_model_path|num mel bins for fbank feature|sample rate for audio|TLG fst path|fst_path|decoding chunk size|left chunks in decoding|num_left_chunks|rescoring_weight|reverse_weight|max_active|lattice_beam|acoustic_scale|blank_skip_thresh|dict_path|hdim| hdim option not exist\.| layers option not exist\.|ctc_weight| sosid option not exist\.|sosid|context_score|eosid|do_rescore|do_decoder|clear_every_endpoint|do_hotwords| force_ep_utt_ms option not exist\.|force_ep_utt_ms|force_ep_tail_sil_ms|normal_ep_tail_sil_ms|use_lm_interval|do_lm|lm_weight|length_bonus_weight|lstm_lm_layers|lstm_lm_hidden|cn_bertpunc_vocab_file|en_bertpunc_vocab_file|pipeline|SearchType::kPrefixBeamSearch|kPrefixBeamSearch|Online ASR ASREnd|AcceptWaveform accept_len =|AcceptWaveform but accept_sample_ready=false|start ASRStart|end ASRStart|feature_pipeline_map\[now_lang\] nullptr|wenet_decoder_map\[now_lang\] nullptr|start decode_thread_func|wenet input finished|Loading ngram language model from \{\}|LoadNcnnParam|LoadNcnnModel: load \{\}|success load model|transformer-model-stats|num-encoder-layers|num-decoder-layers|num-heads|attention-type|zhushou|GIT_COMMIT|VERSION |da29b15|InitASR|InitASREngine|LoadConf|InitMem|SetUseYDOnlineASR|ASRStart|ASREnd|AcceptWaveform|WaitASREnd|ClearWavformBuffer|SetCommandWords|ResetCommandWords|ASRReleaseAll)' \
    | grep -vE "$SAN" | sort -u | head -200
} >> "$OUT_DIR/10_libyasr2_strings.txt"

echo "=== SoundRecord stat/sha256 ===" > "$OUT_DIR/11_soundrecord_probe.txt"
(cd "$ROOTFS_X" && stat -c '%n %s %a' oem/YoudaoDictPen/output/SoundRecord && sha256sum oem/YoudaoDictPen/output/SoundRecord) >> "$OUT_DIR/11_soundrecord_probe.txt"
{
  echo "=== readelf -d SoundRecord (NEEDED/SONAME only) ==="
  readelf -d "$SR" | grep -E 'NEEDED|SONAME'
  echo "=== SoundRecord imported ydasroffline symbols ==="
  readelf -Ws "$SR" | grep ydasroffline | awk '{print $4, $5, $8}' | sort -u
  echo "=== redaction note ==="
  printf 'matched_sanitizer_counts: dir_data1=%s root_home=%s root_opt=%s\n' \
    "$(strings -n 3 "$SR" | grep -cE '(^|/)data1/' || true)" \
    "$(strings -n 3 "$SR" | grep -cE '(^|/)home/' || true)" \
    "$(strings -n 3 "$SR" | grep -cE '(^|/)opt/' || true)"
  echo "=== SoundRecord selected strings (sanitized, sorted unique) ==="
  strings -n 4 "$SR" | grep -E '^(/oem/YoudaoDictPen/output/asr/|/oem/YoudaoDictPen/output/configs/speechasr/longspeechasr.json|/oem/YoudaoDictPen/output/configs/speechasr/speechasr.json|/oem/YoudaoDictPen/output/SpeechNLP.txt|speechasr\.json|longspeechasr\.json|libyasr2\.so|InitASR|ASRStart|ASREnd|AcceptWaveform|WaitASREnd|ClearWavformBuffer|SetSuccessCallback|SetErrorCallback|SetUseYDOnlineASR|setUseYDOnlineASR|ASRReleaseAll|SetHeadSilenceLenForForceDisconnect|SetTailSilenceLenForForceDisconnect|asrAudioAllResult|asrAudioFrame|asrAudioResult|asr\.result|asr_result|asrSendMode|asrSource|onofflineasr|openOnlineasr|closeOnlineasr|YSpeechAsr|YSpeechLongAsr|YSpeechShortAsr|YSoundRecord)' \
    | grep -vE "$SAN|wss://" | sort -u | head -120
} >> "$OUT_DIR/11_soundrecord_probe.txt"

echo "probe_elf_strings OK -> $OUT_DIR"
