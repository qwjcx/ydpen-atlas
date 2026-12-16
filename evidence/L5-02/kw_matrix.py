import json,re,os
base=os.path.dirname(os.path.abspath(__file__))
a=json.load(open(os.path.join(base,'atom_tables.json'),encoding='utf-8'))
mods=list(a.keys())
kw=['beforeVueInstantiate','onNewOptions','onLaunch','onLoad','onShow','onHide','onUnload','onDestroy','pageShowing','pageHidden','created','mounted','beforeDestroy','render','staticRenderFns','computed','watch','methods','mixins',
'SoundPlayer','getSoundPlayerManager','soundPlayer','playTts','playFile','playBase64','playMediaSection','playOnlineAudio','playOnlineAudioByMoreTransApp','playStreamTts','quickStop','setPlayTTSParam','switchTtsAutoPronType','onMediaDurationChange','onMediaPlayEndChange','onMediaPlayEndChangeEx','onMediaPositionChange','onMediaProgressChange','onTtsDataStarted','onTtsError',
'MediaPlayer','getMediaPlayerManager','mediaPlayer','mediaplayer_service_proxy','$service_proxy','$falcon','getLookUpManager','getWordbookManager','getHeadSetManager','getGlobalManager','getButtonEventManager','headSet',
'navTo','$jump','$page','$npage','falcon://','launchMode','$appid','$hide','finish',
'isApollo','isHermes','isHermesPlus','isHermesSeries','globalThemeName','setRootComponent',
'theme-apollo','theme-hermes','theme-hermes-plus','theme-y03','theme-y06','theme-y05','theme-y07','theme-y08','theme-y09','theme-y11','theme-y02-1','theme-coco','theme-almond','theme-x3s','theme-plum','theme-melon','theme-olive','theme-exam','theme-pear','theme-y13','theme-pineapple','theme-popcorn','theme-y09p',
'8001650599023931','8080252464522508','8080212246010681','8001671616562847','8080272808953200','8080282263329158','8001649731775833']
lines=[]
for k in kw:
    hits=[m for m in mods if k in a[m]['atoms']]
    if hits:
        lines.append('%-34s %2d  %s' % (k, len(hits), ', '.join(m.replace('.js.bin','') for m in hits)))
txt='\n'.join(lines)+'\n'
open(os.path.join(base,'kw_matrix.txt'),'w',encoding='utf-8').write(txt)
print('kw lines',len(lines))
