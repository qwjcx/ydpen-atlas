#!/usr/bin/env node
// atoms_kw.js — 关键词 → 模块矩阵（精确 atom 匹配），输出 kw_matrix.txt
const fs=require('fs'), path=require('path');
const d=JSON.parse(fs.readFileSync(path.join(__dirname,'amr_analysis.json'),'utf8'));
const KW=['$falcon','$service_proxy','$am','$app','$npage','$toast','$log','$getIsOnline','$jump','$emit','$nextTick',
'beforeVueInstantiate','onNewOptions','onLaunch','onShow','onHide','onLoad','onUnload','onDestroy','pageShowing','pageHidden','created','mounted','beforeDestroy','watch','computed','methods','render','staticRenderFns','_scopeId','__file','isSingleJsBundle','useDefaultBasePageClass','__pages','__AppClazz','__loadModuleDefault',
'getGlobalManager','getLookUpManager','getBrightnessManager','getSoundPlayerManager','getRecordManager','getVolumeManager','getLogManager','getButtonEventManager',
'Global','Brightness','brightness','buttonEvent','ButtonEvent','logmanager','LogManager','SoundPlayer','volume','Volume','$service_proxy',
'falcon://8080252464522508/lookup','falcon://8001670668055425/record-service','8080252464522508','8001670668055425','8080222437664451','8001670042434355',
'imHidden','imHiddenCalled','requestIMAppShow','requestIMAppClose','requestIMAppClearContent','sendTextEditFinishedSignal','sendApolloTextEditClosedSignal','sendLangChangedSignal','sendImPanelVisbileChangedSignal','setSupportTopPanel','setSupportBack','getLastAppId','currentAppId','topAppChanged','topPanelShowingStatusChanged','homeButtonPress','powerButtonPress','volumeUpButtonPress','volumeDownButtonPress',
'lookupWord','doSearchWord','searchWord','queryAssociation','moreWordsShowingChanged','selectFirstWord','appendLetter','checkLimitedAndAppendText','autoInputText','recordingTextChanged','recordingStatusShowing','recordingStatusClosed',
'recordManager','lookupServiceManager','getRecordManager','getLookUpManager','zh-CHS','ZhCNPreferred','EnUSPreferred','PunctuationPreferred','NumberPreferred','RecordPreferred','SymbolsPreferred',
'dict_pinyin','ime_res','pinyin','Pinyin','user_dict.dat','inputMethod','InputMethod','ime_pinyin','search_keyInput_confirm','multi_lines_edit','textarea','tmp','user_dict'];
const out=[];
for(const w of KW){ const hits=Object.entries(d.js_bins).filter(([k,v])=>v.atoms.includes(w)).map(([k])=>k).sort(); if(hits.length) out.push(w+' ('+hits.length+') :: '+hits.map(x=>x.replace(/\.js\.bin$/,'')).join(', ')); else out.push(w+' (0)'); }
fs.writeFileSync(path.join(__dirname,'kw_matrix.txt'), out.join('\n')+'\n');
console.log(out.join('\n'));