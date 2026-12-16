import json,sys,os,re,collections
ev=sys.argv[1]
at=json.load(open(os.path.join(ev,'atom_tables.json'),encoding='utf-8'))

SERVICES=['brightness','buttonEvent','logmanager','systemInfo','soundPlayer','record','recordManager','pronCorrection','learningCenter','lookup','mediaplayer_service_proxy','pm']
GETTERS=['getGlobalManager','getSystemInfoManager','getSoundPlayerManager','getLogManager','getButtonEventManager','getRecordManager','getProncorrectionManager','getLearningCenterManager','getLookUpManager','getBrightnessManager','getProxy']
CAPT=['startCapt','stopCapt','getCaptServiceState','requestCaptWord','requestCaptSentence','requestCaptEvaluate','setThresholdScore','setAccent','onRecordFileSaved','onCaptResultChanged','onAsrFollowResultChanged','followResultChanged','serviceStateChanged','setUseYDOnlineCAPT','updatePronCorrectionResult']
STORE=['getStorage','setStorage','removeStorage','getStorageInfo']
NAV=['navTo','navigateTo','redirectTo','switchTab','reLaunch','navigateBack','$jump','finishApp']
NET=['sendHttpLog','request','fetch','XMLHttpRequest','WebSocket','EventSource','http','https']
RENDER=['render','staticRenderFns','_scopeId','__file','_compiled','_withStripped','themes','style']
LC=['onLoad','onShow','onHide','onUnload','onLaunch','onDestroy','onReady','pageShowing','pageHidden','beforeVueInstantiate','onNewOptions']

def present(mod, toks):
    A=set(at[mod]['atoms'])
    return [t for t in toks if t in A]

out={'services_total':{}, 'modules':{}}
for f,v in at.items():
    A=set(v['atoms'])
    # detect $service_proxy usage and likely service names anywhere in appendix/service tokens
    svc=[t for t in SERVICES if t in A]
    rec={'service_proxy_atoms':[a for a in v['atoms'] if a=='$service_proxy' or a=='$falcon'],
         'services_literal':svc,
         'getters':present(f,GETTERS),
         'capt':present(f,CAPT),
         'storage':present(f,STORE),
         'navigation':present(f,NAV),
         'network_or_log':present(f,NET),
         'render':present(f,RENDER),
         'lifecycle':present(f,LC),
         'appids':sorted({a for a in v['atoms'] if re.fullmatch(r'(8001|8002|8080)\d{12}',a)})}
    out['modules'][f]=rec
    for t in svc: out['services_total'][t]=out['services_total'].get(t,0)+1

# cross-app id constants in systemInfoManager: id followed by next name atom (convention verified against coverage/dump names)
sm=at['systemInfoManager-0a202f7a.js.bin']['atoms']
pairs=[]
for i,a in enumerate(sm):
    if re.fullmatch(r'(8001|8002|8080)\d{12}',a) and i+1<len(sm):
        pairs.append({'appid':a,'name':sm[i+1]})
VERIFIED={'8080212693101341':'跟读','8080262605498742':'拼读','8080212246010681':'单词本','8080212680903142':'英语写作','8080272425914438':'设置','8080282263329158':'个人中心','8080232418330628':'听力精选','8080222501178405':'下拉菜单','8080212335092787':'英语同步学','8080282888534774':'验证引导','8001707294117702':'??'}
pairs_out=[]
seen=set()
for p in pairs:
    if p['appid'] in seen: continue
    seen.add(p['appid'])
    q=dict(p)
    if q['appid'] in VERIFIED: q['verified_name']=VERIFIED[q['appid']]
    pairs_out.append(q)
ids_all=sorted({a for v in at.values() for a in v['atoms'] if re.fullmatch(r'(8001|8002|8080)\d{12}',a)})
json.dump({'pairs_adjacency_id_then_next_name':pairs_out,'pair_count':len(pairs_out),'distinct_ids_all_modules':len(ids_all),
           'ids_all_modules':ids_all,
           'method':'systemInfoManager atoms: 16-digit id followed by next atom; atom table is first-appearance ordered so adjacency is heuristic; used as navigation-surface candidate list only',
           'verified':VERIFIED}, open(os.path.join(ev,'cross_app_ids.json'),'w',encoding='utf-8'), ensure_ascii=False, indent=1)
json.dump(out, open(os.path.join(ev,'jsapi_usage.json'),'w',encoding='utf-8'), ensure_ascii=False, indent=1)
print('modules',len(out['modules']),'pair_count',len(pairs_out),'ids',len(ids_all))
for f,rec in out['modules'].items():
    print(f, 'getters=',rec['getters'],'capt=',len(rec['capt']),'svc=',rec['services_literal'],'nav=',rec['navigation'],'net=',rec['network_or_log'],'store=',rec['storage'])
print('services_total',out['services_total'])
