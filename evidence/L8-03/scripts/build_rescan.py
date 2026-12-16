#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import json, os
OUT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
defs = {'lower':'lowercase','upper':'uppercase','digit':'digit','non_alnum':'symbol','at':'@','hash':'#','hex':'hex'}
rootfs = {
 'bucket':'L8-03','source':'rootfs_x preset .amr (ZIP) + configs; read-only server probe','snapshot':'SNAP-2026-12-15','generated':'2026-12-16',
 'method':'scripts/server_cred_metadata.py logic executed read-only (no extraction to disk); metadata only, no values/hashes stored',
 'presets_scanned':{'L5-02':'8001650599023931','L5-03':'8001654057944134','L5-09':'8001667273038889','L5-11':'8001671616562847','L5-14':'8001678699362882','L5-15':'8001679380845889','L5-16':'8001684209830578','L5-18':'8001699004677776','L5-19':'8001707294117702','L5-20':'8001712908385557','L5-21':'8001730445555047','L5-23':'8001733817189797','L5-24':'8001735023580768','L5-25':'8001736586947101','L5-29':'8080212680903142','L5-35':'8080282263329158','L5-38':'8080292157485624'},
 'hash_verification':{'adbd_auth.sh':{'bytes':374,'hex32_token_count':1},'etc_passwd':{'bytes':505,'lines':12,'root_field_len':1,'root_field_has_dollar':False},'etc_shadow':{'bytes':237,'readable_by_nonroot':False}},
 'findings':[
  {'bucket':'L5-14','artifact':'index.js.bin','items':[{'what':'atom 2041','len':16,'flags':'lower,hex','adjacent':'appkey','value_distinct':1},{'what':'atom 2043','len':32,'flags':'lower,upper,digit','adjacent':'appkey/appSecret','value_distinct':1},{'what':'atom 2045','len':15,'flags':'lower,upper,digit,symbol,colon','adjacent':'appSecret(next)','cred_shape':False}]},
  {'bucket':'L5-18','artifact':'cut.js.bin','items':[{'what':'16hex','len':16,'flags':'lower,hex','adjacent':'appId/dictpen_keyid'},{'what':'32alnum','len':32,'flags':'lower,upper,digit','adjacent':'keyId'},{'what':'13sym','len':13,'flags':'lower,upper,digit,@,#','adjacent':'secretKey'}]},
  {'bucket':'L5-18','artifact':'libbusiness_ai_camera.so','items':[{'what':'keyid= 值','offset':'0x46d60','len':11,'flags':'lower,symbol'},{'what':'key= 串','offset':'0x46de3','len':35,'flags':'lower,upper,digit,symbol','note':'值长 31；与 L5-29 key= 串同值（K06）'}]},
  {'bucket':'L5-23','artifact':'index-763c07dc.js.bin','items':[{'what':'13sym','len':13,'flags':'lower,upper,digit,@,#','adjacent':'keyId/secretKey'}]},
  {'bucket':'L5-23','artifact':'libbusiness_chinese_article.so','items':[{'what':'13sym','offset':'0x7a837','len':13,'flags':'lower,upper,digit,@','adjacent':'dictpen_keyid'}]},
  {'bucket':'L5-25','artifact':'index.js.bin','items':[{'what':'13sym','len':13,'flags':'lower,upper,digit,@','adjacent':'keyId/secretKey'}]},
  {'bucket':'L5-29','artifact':'libbusiness_article.so','items':[{'what':'key= 串','offset':'0x62802','len':35,'value_len':31,'flags':'lower,upper,digit,symbol'},{'what':'high-entropy 32','offset':'0x6347c','len':32,'flags':'lower,upper,digit'},{'what':'high-entropy 16','offset':'0x6349d','len':16,'flags':'lower,upper,digit'}]},
  {'bucket':'L5-29','artifact':'libjsapi_article.so','items':[{'what':'high-entropy 16','offset':'0x17bbd','len':16,'flags':'lower,upper,digit'}]},
  {'bucket':'L5-35','artifact':'libbusiness_user_center.so','items':[{'what':'13sym','offset':'0x13fca','len':13,'flags':'lower,upper,digit,@,#','adjacent':'dictpen_keyid'},{'what':'16sym','offset':'0x14195','len':16,'flags':'lower,upper,digit,symbol','adjacent':'from=dictpen&yid='}]},
  {'bucket':'L5-35','artifact':'libjsapi_user_center.so','items':[{'len':14,'flags':'lower,upper,digit'},{'len':13,'flags':'lower,upper,digit'},{'len':19,'flags':'lower,upper,digit'}],'note':'未邻接凭据字段，未确认'},
  {'bucket':'L5-38','artifact':'libbusiness_history.so','items':[{'what':'13sym','offset':'0x19939','len':13,'flags':'lower,upper,digit,@,#','adjacent':'dictpen_keyid / keyid=...&key=%s 模板'},{'what':'looksSecret 其余命中','lengths':[6,7,32,45,50,216],'note':'非凭据噪声，未计入'}],'note':'libjsapi_history.so looksSecret=0'},
  {'bucket':'L5-02','artifact':'libbusiness_mediaplayer.so','items':[{'what':'16hex','offset':'0xa0934','len':16,'flags':'lower,digit,hex'},{'what':'16alnum','offset':'0xa0945','len':16,'flags':'lower,digit'}]},
  {'bucket':'L5-03','artifact':'libbusiness_reciter.so','items':[{'what':'32alnum hasdigit=False','offset':'0x5adcd','len':32},{'what':'32alnum hasdigit=True','offset':'0x61293','len':32},{'what':'28/45 alnum 非凭据','len':[28,45],'note':'L5-03 卡判为非凭据'}]},
  {'bucket':'L5-09','artifact':'libbusiness_clouddisk.so','items':[{'what':'36 字符 alnum/base64 候选','count':7,'lengths':[36],'note':'L5-09#13 反汇编指定其中 1 条为 getHardwareCloudDiskSignApolloSecretkey 引用；26 字符小写连字符标识 1 条（非密钥）'}]},
  {'bucket':'L5-11','artifact':'libbusiness_parentcontrol.so','items':[{'what':'key= 值 1','offset':'0x3e53e','total_len':17,'value_len':13,'flags':'lower,upper,digit,@,#','same_as':'K03'},{'what':'key= 值 2','offset':'0x3e550','total_len':18,'value_len':14,'flags':'lower,upper,digit,#'},{'what':'key= 值 3','offset':'0x3e563','total_len':18,'value_len':14,'flags':'lower,upper,digit,@,#'}]},
  {'bucket':'L5-15','artifact':'wordInput.js.bin','items':[{'what':'13sym','len':13,'flags':'lower,upper,digit,@','adjacent':'keyId/secretKey'}]},
  {'bucket':'L5-15','artifact':'dictation .so 两库','items':[{'what':'11 字符小写字母数字同值','len':11,'flags':'lower,digit','offsets':{'libjsapi_dictation.so':'308988','libbusiness_dictation.so':'428651'}}]},
  {'bucket':'L5-16','artifact':'libbusiness_universal_scan.so','items':[{'offset':'0x31cd2','len':13,'flags':'lower,upper,digit,@','same_as':'K02'},{'offset':'0x31ce0','len':13,'flags':'lower,upper,digit,@,#','same_as':'K01'},{'offset':'0x327df','len':21,'flags':'lower,upper,digit,symbol'}]},
  {'bucket':'L5-19','artifact':'index-bedd6193.js.bin','items':[{'what':'16hex','len':16,'adjacent':'appId/dictpen_keyid'},{'what':'32alnum','len':32,'adjacent':'keyId'},{'what':'13sym','len':13,'flags':'lower,upper,digit,@,#','adjacent':'secretKey'}],'same_as':['K04','K05','K01']},
  {'bucket':'L5-19','artifact':'libbusiness_littlep.so','items':[{'what':'13sym','offset':'0xc266a','len':13,'flags':'lower,upper,digit,@,#','adjacent':'dictpen_keyid +1'}]},
  {'bucket':'L5-20','artifact':'libjsapi_hiecho.so','items':[{'what':'32alnum','offset':'0x147ef','len':32,'flags':'lower,upper,digit'}]},
  {'bucket':'L5-20','artifact':'libbusiness_hiecho.so','items':[{'what':'13sym','offset':'0x3f4db','len':13,'flags':'lower,upper,digit,@,#','adjacent':'dictpen_keyid +1','same_as':'K01'}]},
  {'bucket':'L5-21','artifact':'libbusiness_mathbook.so','items':[{'what':'13sym (L8-03 新检出)','offset':'0xb805','len':13,'flags':'lower,upper,digit,@','same_as':'K02'}]},
  {'bucket':'L5-24','artifact':'index-e10c9db1.js.bin','items':[{'what':'13sym','len':13,'flags':'lower,upper,digit,@,#','adjacent':'keyId/secretKey'}]},
  {'bucket':'L5-24','artifact':'detailMixin-9250948c.js.bin','items':[{'what':'STREAM_TTS 后 16hex','len':16,'flags':'lower,digit,hex','idx_0based':230},{'what':'appKey 后 32alnum','len':32,'flags':'lower,upper,digit','idx_0based':232},{'what':'appSecret 后 16hex (=K04)','len':16,'flags':'lower,digit,hex','idx_0based':234},{'what':'随后 32alnum (=K05)','len':32,'flags':'lower,upper,digit','idx_0based':235}]},
  {'bucket':'L5-24','artifact':'libbusiness_photograph_reading.so','items':[{'what':'13sym (L8-03 新检出)','offset':'0x2e655','len':13,'flags':'lower,upper,digit,@'}]},
  {'bucket':'L7-02/export_core','artifact':'etc/miniapp/jsapis/libjsapi_export_core.so','items':[{'what':'13sym','offset':'0xeb57c','len':13,'flags':'lower,upper,digit,@','same_as':'K02'},{'what':'L7-04 宽规则命中 offsets','offsets':['0xef8c0(len29)','0xefaed(len31)','0xefb0d(len11)','0xefb19(len19)','0xefb2d(len78)'],'note':'未证实为凭据'}]},
  {'bucket':'L6-08','artifact':'configs','items':[{'file':'speechasr.json','bytes':79,'appKey':{'len':8,'flags':'lower,digit'},'appSecret':{'len':32,'flags':'lower,digit'}},{'file':'poemrecite.json','bytes':87,'appKey':{'len':16,'flags':'lower,hex','same_as':'K04'},'appSecret':{'len':32,'flags':'lower,upper,digit','same_as':'K05'}}]},
 ],
}
vault = {
 'bucket':'L8-03','source':'private raw vault (relative names vault_evidence_raw/<id>/)','generated':'2026-12-16',
 'method':'scripts/raw_cred_metadata.py; metadata only, no values stored',
 'checks':[
  {'bucket':'L5-18','artifact':'cut.js.bin','atoms':430,'window':[{'idx_0based':332,'what':'appId label'},{'idx_0based':333,'value_len':16,'flags':'lower,digit,hex'},{'idx_0based':334,'what':'dictpen_keyid label'},{'idx_0based':335,'what':'keyId label'},{'idx_0based':336,'value_len':32,'flags':'lower,upper,digit'},{'idx_0based':337,'value_len':13,'flags':'lower,upper,digit,@,#'},{'idx_0based':338,'what':'secretKey label'}]},
  {'bucket':'L5-18','artifact':'libbusiness_ai_camera.so','keyid_eq':[{'value_len':11,'flags':'lower,symbol'}]},
  {'bucket':'L5-23','artifact':'index-763c07dc.js.bin','atoms':463,'atoms_451':{'len':13,'flags':'lower,upper,digit,@'} ,'note':'vault raw atoms_raw.json 已将同位置替换为 [REDACTED-CRED]，长度取自 .amr 原始成员复核'},
  {'bucket':'L5-23','artifact':'libbusiness_chinese_article.so','hits':[{'offset':'0x7a837','len':13,'flags':'lower,upper,digit,@'}]},
  {'bucket':'L5-25','artifact':'index.js.bin','atoms':1739,'atoms_1482':{'len':13,'flags':'lower,upper,digit,@'}},
  {'bucket':'L5-29','artifact':'libbusiness_article.so','tokens':[{'kind':'key= form','value_len':31,'total_len':35,'offset':'0x62802'},{'kind':'standalone high-entropy','value_len':32,'offset':'0x6347c'},{'kind':'standalone high-entropy','value_len':16,'offset':'0x6349d'}]},
  {'bucket':'L5-29','artifact':'libjsapi_article.so','tokens':[{'kind':'standalone high-entropy','value_len':16,'offset':'0x17bbd'}]},
  {'bucket':'L5-35','artifact':'libbusiness_user_center.so','hits':[{'offset':'0x13fca','len':13,'flags':'lower,upper,digit,@,#'},{'offset':'0x14195','len':16,'flags':'lower,upper,digit,symbol'}],'installed_copy':'same lengths/offsets'},
  {'bucket':'L5-38','artifact':'libbusiness_history.so','hits':[{'offset':'0x19939','len':13,'flags':'lower,upper,digit,@,#'},{'other_looksSecret_hits':6}]},
 ],
}
open(os.path.join(OUT,'rescan_rootfs_metadata.json'),'w',encoding='utf-8').write(json.dumps(rootfs,ensure_ascii=False,indent=1)+'\n')
open(os.path.join(OUT,'rescan_vault_metadata.json'),'w',encoding='utf-8').write(json.dumps(vault,ensure_ascii=False,indent=1)+'\n')
print('written rescan metadata')