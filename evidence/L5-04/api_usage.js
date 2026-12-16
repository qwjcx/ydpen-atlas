const fs=require('fs');
const A=JSON.parse(fs.readFileSync('atom_tables.json','utf8'));
const mods=Object.keys(A);
const core=['addUseOcrAppId','currentAppId','isHaveChinese','isOnline','resetFactory','showToast','translate','playOnlineAudioByMoreTransApp','queryUserInfo','userAvatarPath','userGender','userGradeKey','userGradeName','userIdentity','userName'];
const trans=['OnGCCollect','addWordIntoFavorites','addWordIntoFavoritesFinished','checkAlreadyInFavorites','checkAlreadyInFavoritesFailed','checkAlreadyInFavoritesFinished','disableOcr','enableOcr','getHistory','getLanguageList','getLanguageListFailed','getLanguageListFinished','initModule','initObserver','isJaKoOffline','loadAllWordsInFavorites','loadAllWordsInFavoritesFailed','loadAllWordsInFavoritesFinished','offLineSubmitSentence','onOffLineSubmitSentence','onTranslatorFeedback','onlineOCRFinished','removeWordFromFavorites','removeWordFromFavoritesFinished','resetOcr','startOnlineOcr','submitSentence','submitSentenceFinished','syncAllWordsInFavorites','syncFinished','translatorFeedback','updateHistory'];
const out={core:{},translator:{},other:{}};
for(const k of core){ const hit=mods.filter(m=>A[m].atoms.includes(k)); out.core[k]=hit.map(x=>x.replace('.js.bin','')); }
for(const k of trans){ const hit=mods.filter(m=>A[m].atoms.includes(k)); out.translator[k]=hit.map(x=>x.replace('.js.bin','')); }
for(const k of ['getTranslatorManager','$service_proxy','service_proxy','$falcon','translator','translatorFeedback','requestTranslatorFeedBackChanged','translate','submitSentence']){ out.other[k]=mods.filter(m=>A[m].atoms.includes(k)).map(x=>x.replace('.js.bin','')); }
fs.writeFileSync('api_usage.json',JSON.stringify(out,null,1));
for(const [g,o] of Object.entries(out)){ console.log('## '+g); for(const [k,v] of Object.entries(o)) console.log('  '+k+' ['+v.length+']: '+v.join(', ')); }
console.log('---- context around getTranslatorManager in index.js.bin ----');
const at=A['index.js.bin'].atoms; const i=at.indexOf('getTranslatorManager'); console.log(JSON.stringify(at.slice(Math.max(0,i-25), i+30)));
console.log('---- context around getTranslatorManager in ResultDetail-395a2e9b ----');
const rt=A['ResultDetail-395a2e9b.js.bin'].atoms; const j=rt.indexOf('getTranslatorManager'); console.log(JSON.stringify(rt.slice(Math.max(0,j-20), j+25)));
console.log('---- context around translator in ResultDetail.js.bin ----');
console.log(JSON.stringify(A['ResultDetail.js.bin'].atoms));