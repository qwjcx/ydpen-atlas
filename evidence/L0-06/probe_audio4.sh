#!/bin/sh
# L0-06 音频 只读探针 4：板型/混音器全量/环境/日志筛选/vqefiles（只读）
echo '=== board ==='; cat /proc/device-tree/model 2>&1; echo; tr '\0' ' ' < /proc/device-tree/compatible 2>&1; echo; echo "pcba=$(get_pcba_version 2>&1)"; cat /proc/device-tree/rk817-sound/rockchip,card-name 2>&1; echo
echo '=== runtime file identity ==='; ls -la /etc/asound.conf /etc/asound.state /usr/configs/youdao_hal_audio_config.json 2>&1; md5sum /etc/asound.conf /etc/asound.conf.VOrange-dvt /usr/configs/youdao_hal_audio_config.json 2>&1
echo '=== vqefiles ==='; ls -la /usr/vqefiles 2>&1; md5sum /usr/vqefiles/rkaudio_effect_eqdrc_48000hz_2ch.bin 2>&1
echo '=== proc environ (ALSA/LD only) ==='; for pid in 343 780; do echo "--- pid $pid"; tr '\0' '\n' < /proc/$pid/environ 2>/dev/null | grep -E '^(ALSA_LIB|LD_LIBRARY_PATH)=' ; done
echo '=== pcm info ==='; for d in pcm0p pcm0c pcm1c; do echo "--- $d/info"; cat /proc/asound/card0/$d/info 2>&1; done
echo '=== pcm sub0 status ==='; for d in pcm0p pcm0c pcm1c; do echo "--- $d"; cat /proc/asound/card0/$d/sub0/status 2>&1; cat /proc/asound/card0/$d/sub0/hw_params 2>&1; done
echo '=== amixer contents (full) ==='; amixer -c 0 contents 2>&1
echo '=== dapm rk817 widgets ==='; ls /sys/kernel/debug/asoc/ff800000.sai-rk817-hifi/rk817-codec/dapm 2>&1 | head -20; cat /sys/kernel/debug/asoc/ff800000.sai-rk817-hifi/dapm_pop_time 2>&1; cat /sys/kernel/debug/asoc/ff800000.sai-rk817-hifi/dapm/bias_level 2>&1
echo '=== SoundPlayer log (filtered) ==='; ls -la /userdata/applog/SoundPlayer.log /data/applog/SoundPlayer.log 2>&1 | head -4; grep -iE 'alsa|asound|snd_|pcm|speaker|softvol|hw:0|rockaa|error|fail' /userdata/applog/SoundPlayer.log 2>/dev/null | head -30
echo '=== SoundRecord log (filtered) ==='; ls -la /userdata/applog/SoundRecord.log /data/applog/SoundRecord.log 2>&1 | head -4; grep -iE 'alsa|asound|snd_|pcm|dmic|mic|hw:0|error|fail' /userdata/applog/SoundRecord.log 2>/dev/null | head -30
echo '=== dmesg ring head ==='; dmesg | head -2
echo '=== getprop-ish /dev/snd perms ==='; ls -la /dev/snd/ 2>&1 | head