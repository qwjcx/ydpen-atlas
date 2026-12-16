#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""kw_matrix.py - exact-atom keyword -> module matrix (hooks, proxies, player APIs, navigation)."""
import json,sys,re
a=json.load(open(sys.argv[1],encoding='utf-8'))
def mods(x): return [m.replace('.js.bin','') for m in a if x in a[m]['atoms']]
groups = {
 'lifecycle_app_page': ['beforeVueInstantiate','onNewOptions','onLoad','onUnload','onShow','onHide','onChangeLocale','onLaunch','onDestroy','created','mounted','beforeDestroy','beforeCreate','beforeMount','watch','computed','methods'],
 'page_visibility': ['pageShowing','pageHidden','isPageActive'],
 'service_provider': ['ServiceProvider','Service','onCreate','onConnected','onDisconnected','onCommand','hasProvider','hasConnection','sendMessage','connectSignal'],
 'native_proxy_modules': ['$service_proxy','pm','logmanager','soundPlayer','brightness','headSetInfo','cvplayer','wifi','softvplayer','buttonEvent','VideoPlayer','VideoPlayerTap'],
 'manager_getters': ['getVideoManager','getSoundPlayerManager','getBrightnessManager','getCVPlayerManager','getLogManager','getButtonEventManager','getWifiManager','getGlobalManager','getScreenCastManager'],
 'cvplayer_api_atoms': ['CVPlayer','getCVPlayerManager','setDataSource','setAudioDeviceType','seekto','setRate','getRate','play','pause','resume','stop','videoCrop'],
 'softplayer_api_atoms': ['softvplayer','SoftVPlayer','softVideoPlayer','setVideoInfo','setImageDataBuffer','start','stop','pause','resume','seek','onSizeChange','onDrawFrame','onPosition','onError','onInfo','onState','onComplete','onResume','onDrawFrame'],
 'softplayer_events': ['onSoftPlayerPosition','onSoftPlayerError','onSoftPlayerInfo','onSoftPlayerState','onCvplayerState','onCvplayerInfo','onCvplayerPosition','onCvplayerComplete','onCvplayerResume','onVideoPlayerAudioTypeChanged','onAudioDeviceTypeChanged'],
 'bridge_bootstrap': ['videoproxy: init proxy','videoproxy: startVideoPlayer','videoproxy: onConnected!!!','videoproxy: onDisconnected!!!','videoproxy: package installed!!!','falcon://8001661999525016/video-service','setOnConnectFunc','setOnDisconnectedFunc','getWhetherConnect'],
 'navigation': ['navTo','falcon://','falcon://8001661999525016/video-service','/wifi','screenCast','/index','/video','multi-instance','closedOnWifiConnected','launchMode'],
 'render': ['canvasRender','createCanvasContext','getContext','2d','getImageData','setImageDataBuffer','putImageData','imageData','vWidth','vHeight','vDuration','vState','soft','hole','file:///','isLocalVideo','castUrl','videoCastUrl'],
 'rate_ui': ['rateArray','0.75','1.0','1.25','1.5','VideoRate','toggleSelectRate','selectRate','video_player_playbackrate'],
 'telemetry_event_names': ['video_player_playtime','video_player_playbackrate','course_study_video_quit_click','course_study_video_tou_screen_click','video_highlights_detail_show'],
}
for g, kws in groups.items():
    print('##', g)
    for k in kws:
        mm = mods(k)
        print('  %-42s %d %s' % (k, len(mm), ','.join(mm)))
