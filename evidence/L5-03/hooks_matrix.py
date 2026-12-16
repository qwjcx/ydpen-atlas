import json,sys
a=json.load(open(sys.argv[1],encoding='utf-8'))
kws=['beforeVueInstantiate','onNewOptions','onShow','onLoad','onUnload','onLaunch','onHide','onDestroy','pageShowing','pageHidden','created','mounted','beforeDestroy','beforeCreate','render','staticRenderFns','watch','computed','methods','mixins','loadRootPage','isApolloFrame','onCreate','onCommand','onDisconnected','Service','$falcon','Page','App','beforeMount','activated','deactivated','updated']
for kw in kws:
    mods=[fn for fn,v in a.items() if kw in v['atoms']]
    print('%-22s %2d %s' % (kw,len(mods),', '.join(m.replace('.js.bin','') for m in mods[:24])))