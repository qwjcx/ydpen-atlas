#!/bin/sh
# Read-only live probe for L6-03 ASR on the pen. Run via: ssh <pen-target> 'sh -s' < live_pen.sh
echo "=== kernel release ==="; uname -r
echo "=== mounts (oem/userdata/userdisk) ==="; mount | grep -E ' on /(oem|userdata|userdisk) ' | head -10
echo "=== /oem/YoudaoDictPen/output/asr ==="; ls -la /oem/YoudaoDictPen/output/asr 2>&1 | head -20
echo "=== cnnblock ==="; ls -la /oem/YoudaoDictPen/output/asr/cnnblock 2>&1
echo "=== configs/speechasr ==="; ls -la /oem/YoudaoDictPen/output/configs/speechasr 2>&1
echo "=== md5 of asr/ files ==="; cd /oem/YoudaoDictPen/output/asr && md5sum cn6en4_common6_dictpen2_aladdin2_prune_0_00000001_pc_quantize_20220623.4gram.bin cnn.onnx conf.json model-weight.npz words.txt cnnblock/model.model cnnblock/model.param 2>&1
echo "=== SoundRecord process / maps ==="
PID=$(ps | grep '/SoundRecord' | grep -v grep | awk '{print $1}' | head -1)
echo "pid=$PID"
if [ -n "$PID" ]; then
  grep -E 'libyasr2\.so' /proc/$PID/maps 2>&1 | head -6
  grep -E '^(Name|VmRSS|VmSize):' /proc/$PID/status 2>&1 | head -4
fi
echo "=== /userdata top ==="; ls -la /userdata 2>&1 | head -25
echo "=== /userdisk top (names only) ==="; ls /userdisk 2>&1 | head -40
echo "=== installed pkg count ==="; ls /userdisk/secondary/miniapp/data/mini_app/pkg 2>/dev/null | wc -l
echo "=== asr-named files under userdata + installed pkg (maxdepth 6) ==="
find /userdata /userdisk/secondary/miniapp/data/mini_app/pkg -maxdepth 6 \( -iname '*asr*' -o -iname '*.npz' -o -iname '*wenet*' -o -iname '*.onnx' -o -iname '*4gram*' \) 2>/dev/null | head -20
echo "=== installed pkg model-like files >100k ==="
find /userdisk/secondary/miniapp/data/mini_app/pkg -type f \( -iname '*.npz' -o -iname '*.onnx' -o -iname '*.fst' -o -iname '*4gram*' -o -iname 'model.model' \) -size +100k 2>/dev/null | head -20
echo "=== SoundRecord.log loader counts ==="
L=/userdata/applog/SoundRecord.log
if [ -f "$L" ]; then
  ls -la "$L"
  for p in 'Start LoadConf' 'End LoadConf' 'Start InitASREngine' 'End InitASREngine' 'InitASR time_use' 'WenetEncoderBlock InitSubsamplingModel' 'WenetDecoderBlock InitSubsamplingModel' 'LoadNcnnParam' 'LoadNcnnModel' 'Loading ngram language model' 'wenet input finished' 'ASRStart' 'ASREnd' 'empty file path'; do
    printf '%s : ' "$p"; grep -c -- "$p" "$L" 2>/dev/null || true
  done
  echo "=== loader lifecycle lines (bounded; no utterance text) ==="
  grep -nE 'Start LoadConf|End LoadConf|End InitMem|Start InitASREngine|transformer-model-stats|success load model|WenetEncoderBlock InitSubsamplingModel|LoadNcnnParam|load_ncnn_param.status|LoadNcnnModel|load_ncnn_model.status|WenetDecoderBlock InitSubsamplingModel|empty file path|SearchType::|Loading ngram language model|start decode_thread_func|decode_ready=|accept_sample_ready=|End InitASREngine|InitASR time_use' "$L" 2>/dev/null | tail -30 | cut -c1-240
fi
