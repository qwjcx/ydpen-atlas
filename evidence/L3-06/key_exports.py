import os, csv, re, collections
HERE = os.path.dirname(os.path.abspath(__file__))
E = os.path.join(HERE, 'exports')
def names(n): return [r['name'] for r in csv.DictReader(open(os.path.join(E,n+'.exports.tsv'),encoding='utf-8'),delimiter='\t')]
OUT = []
def show(n, pats):
    ns = names(n); print('====', n, 'defined', len(ns)); OUT.append('==== ' + n + ' defined ' + str(len(ns)))
    for p in pats:
        hit = sorted(x for x in ns if re.match(p, x))
        print('  %-40s %3d  %s' % (p, len(hit), ' '.join(hit[:14])))
    OUT.append('  %-40s %3d  %s' % (p, len(hit), ' '.join(hit[:30])))
show('libsndfile.so.1.0.31', [r'^sf_open', r'^sf_close$', r'^sf_read', r'^sf_write', r'^sf_seek$', r'^sf_command$', r'^sf_format_check$', r'^sf_version_string$', r'^sf_get_string$', r'^sf_strerror$', r'^sf_error', r'^sf_wchar'])
show('libmad.so.0.2.1', [r'^mad_frame_', r'^mad_header_', r'^mad_stream_', r'^mad_synth_', r'^mad_timer_', r'^mad_bit_', r'^mad_version'])
show('libmpg123.so.0.44.12', [r'^mpg123_init$', r'^mpg123_exit$', r'^mpg123_new$', r'^mpg123_open', r'^mpg123_read$', r'^mpg123_decode', r'^mpg123_seek', r'^mpg123_getformat$', r'^mpg123_format', r'^mpg123_close$', r'^mpg123_delete$', r'^mpg123_volume', r'^mpg123_strerror$'])
show('libmp3lame.so.0.0.0', [r'^lame_init$', r'^lame_init_params$', r'^lame_encode', r'^lame_close$', r'^lame_set_', r'^lame_get_', r'^hip_decode', r'^id3tag_', r'^lame_get_version$'])
show('libspeex.so.1.5.1', [r'^speex_encoder_', r'^speex_decoder_', r'^speex_encode', r'^speex_decode', r'^speex_bits_', r'^speex_header_', r'^speex_packet_', r'^speex_mode_', r'^speex_nb_mode$', r'^speex_wb_mode$', r'^speex_uwb_mode$'])
show('libopus.so.0.8.0', [r'^opus_encoder_', r'^opus_decoder_', r'^opus_encode', r'^opus_decode', r'^opus_multistream_', r'^opus_repacketizer_', r'^opus_projection_', r'^opus_packet_', r'^opus_get_version_string$'])
show('libFLAC.so.8.3.0', [r'^FLAC__stream_decoder_', r'^FLAC__stream_encoder_', r'^FLAC__metadata_', r'^FLAC__format_'])
show('libvorbisfile.so.3.3.8', [r'^ov_'])
show('libfaad.so.2.0.0', [r'^NeAACDec'])
show('libsbc.so.1.3.0', [r'^sbc_'])
show('libsox.so.3.0.0', [r'^sox_'])
show('libavcodec.so.58.134.100', [r'^avcodec_', r'^av_'])
show('libavformat.so.58.76.100', [r'^avformat_', r'^avio_', r'^av_'])
show('libswresample.so.3.9.100', [r'^swr_'])
show('libavutil.so.56.70.100', [r'^av_'])
show('librockaa.so', [r'^rockaa_', r'^rkaudio_', r'^pcm_', r'^snd_'])

ns = names('oem_libyddal_common_soundplayer.so')
import subprocess
OUT.append('=== soundplayer YDALCOMMONAPI symbols (count %d)' % sum(1 for x in ns if 'YSoundPlayerInterface' in x))
print('=== soundplayer YDALCOMMONAPI symbols (count %d)' % sum(1 for x in ns if 'YSoundPlayerInterface' in x))
lines_out = [' '.join(sorted(set(x for x in ns if 'YSoundPlayerInterface' in x))[:80])]
open(os.path.join(HERE,'out13_key_exports.txt'),'a',encoding='utf-8').write('\n'.join(lines_out)+'\n')
open(os.path.join(HERE,'out13_key_exports.txt'),'w',encoding='utf-8').write('\n'.join(OUT)+'\n')
