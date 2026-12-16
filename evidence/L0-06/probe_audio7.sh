#!/bin/sh
# L0-06 音频 只读探针 7：dai-link 子节点 / 模块参数 / 哈希对齐 / 计数（只读）
odx() { od -An -tx1 "$1" 2>/dev/null | tr -d ' \n'; }
sx() { tr -d '\0' < "$1" 2>/dev/null; }
echo '=== dai-link subnodes ==='; for l in 0 1; do b=/proc/device-tree/rk817-sound/simple-audio-card,dai-link@$l; echo "--- link@$l format: $(sx $b/format)"; for s in cpu codec; do echo "  $s.name = $(sx $b/$s/name)"; echo "  $s.sound-dai = $(odx $b/$s/sound-dai)"; done; done
echo '=== module parameters ==='; for p in /sys/module/snd_soc_rk817/parameters/pa_mode /sys/module/snd_soc_core/parameters/prealloc_buffer_size_kbytes /sys/module/snd_pcm/parameters/max_alloc_per_card /sys/module/snd_pcm/parameters/maximum_substreams /sys/module/snd_pcm/parameters/preallocate_dma; do echo -n "$p = "; cat $p 2>&1; done
echo '=== runtime sha256 asound ==='; sha256sum /etc/asound.conf /etc/asound.conf.VOrange-dvt /etc/asound.conf.VAlmond /etc/asound.state 2>&1
echo '=== amixer numid count ==='; amixer -c 0 contents 2>/dev/null | grep -c '^numid='
echo '=== gpio audio pins ==='; grep -iE 'spk|speaker|hp|mic|codec|rk817' /sys/kernel/debug/gpio 2>/dev/null | head -25
echo '=== asoc dapm bias ==='; for f in /sys/kernel/debug/asoc/ff800000.sai-rk817-hifi/rk817-codec/dapm/bias_level /sys/kernel/debug/asoc/ff800000.sai-rk817-hifi/ff800000.sai/dapm/bias_level /sys/kernel/debug/asoc/ff800000.sai-rk817-hifi/ff830000.pdm/dapm/bias_level; do echo -n "$f = "; cat $f 2>&1; echo; done
echo '=== rk817-codec dapm widgets ==='; ls /sys/kernel/debug/asoc/ff800000.sai-rk817-hifi/rk817-codec/dapm 2>&1
echo '=== /proc/asound/card0 pcm0p info (again) ==='; ls /proc/asound/card0/pcm0p/sub0/ 2>&1