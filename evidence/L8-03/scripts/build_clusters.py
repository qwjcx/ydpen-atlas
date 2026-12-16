#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build L8-03 Tier-1 metadata files (no credential values)."""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.dirname(HERE)

clusters = {
 'bucket': 'L8-03', 'title': '凭据样字面量共享簇（仅长度/形态/位置；无值）', 'snapshot': 'SNAP-2026-12-15',
 'method': 'rootfs_x 预设 .amr 成员与配置只读提取；同值比较仅输出相等关系，不输出值/哈希/指纹',
 'clusters': [
  {'id': 'K01', 'len': 13, 'shape': 'lower+upper+digit+symbol; 含 @ 与 #', 'distinct_values': 1,
   'app_buckets': ['L5-16','L5-18','L5-19','L5-20','L5-23','L5-24'],
   'locations': ['L5-16 libbusiness_universal_scan.so@0x31ce0','L5-18 cut.js.bin secretKey 邻接','L5-19 index-bedd6193.js.bin secretKey 邻接','L5-19 libbusiness_littlep.so@0xc266a (dictpen_keyid 后第1条)','L5-20 libbusiness_hiecho.so@0x3f4db','L5-23 index-763c07dc.js.bin keyId/secretKey 邻接','L5-24 index-e10c9db1.js.bin keyId/secretKey 邻接'],
   'role_inference': '邻接 keyId/secretKey 或被原生库引用；疑为跨 app 共用的密钥/盐值', 'confidence': '同值关系【确证】；角色【推断】'},
  {'id': 'K02', 'len': 13, 'shape': 'lower+upper+digit+symbol; 含 @ 不含 #', 'distinct_values': 1,
   'app_buckets': ['L5-15','L5-16','L5-21','L5-23','L5-25'],
   'locations': ['L5-15 wordInput.js.bin keyId/secretKey 邻接','L5-16 libbusiness_universal_scan.so@0x31cd2','L5-21 libbusiness_mathbook.so@0xb805 (L8-03 新检出)','L5-23 libbusiness_chinese_article.so@0x7a837','L5-25 index.js.bin keyId/secretKey 邻接','系统库 libjsapi_export_core.so@0xeb57c (L8-03 新归属)'],
   'role_inference': '同型 13 字符符号混合固定串；L5-16 判为 keyid/secret 对候选', 'confidence': '同值关系【确证】；角色【推断】'},
  {'id': 'K03', 'len': 13, 'shape': 'lower+upper+digit+symbol; 含 @ 与 #', 'distinct_values': 1,
   'app_buckets': ['L5-11','L5-35','L5-38'],
   'locations': ['L5-11 libbusiness_parentcontrol.so@0x3e53e (key= 值)','L5-35 libbusiness_user_center.so@0x13fca (dictpen_keyid 邻接)','L5-38 libbusiness_history.so@0x19939 (dictpen_keyid 邻接)'],
   'role_inference': 'L5-11 中作为 key= 签名盐值出现；L5-35/38 中邻接 dictpen_keyid', 'confidence': '同值关系【确证】；签名用途【确证】；有效性【未知】'},
  {'id': 'K04', 'len': 16, 'shape': 'lowercase hex [0-9a-f]{16}', 'distinct_values': 1,
   'app_buckets': ['L5-14','L5-18','L5-19','L5-24'],
   'locations': ['L5-14 index.js.bin atom 2041 (appkey 邻接)','L5-18 cut.js.bin appId/dictpen_keyid 邻接','L5-19 index-bedd6193.js.bin appId/dictpen_keyid 邻接','L5-24 detailMixin-9250948c.js.bin appSecret 后第 1 条','L6-08 poemrecite.json appKey (同值)'],
   'role_inference': 'poemrecite 配置 appKey 同值；属标识类（密钥标识）', 'confidence': '同值关系【确证】；角色【推断】'},
  {'id': 'K05', 'len': 32, 'shape': 'alnum; lower+upper+digit', 'distinct_values': 1,
   'app_buckets': ['L5-14','L5-18','L5-19','L5-24'],
   'locations': ['L5-14 index.js.bin atom 2043 (appkey/appSecret 邻接)','L5-18 cut.js.bin keyId 邻接','L5-19 index-bedd6193.js.bin keyId 邻接','L5-24 detailMixin-9250948c.js.bin appSecret 后第 2 条 (idx235)','L6-08 poemrecite.json appSecret (同值)'],
   'role_inference': 'poemrecite 配置 appSecret 同值；疑为朗读评测/录音服务远端鉴权密钥', 'confidence': '同值关系【确证】；用途【推断】'},
  {'id': 'K06', 'len': 35, 'shape': 'key= + 31 字符 alnum/symbol', 'distinct_values': 1,
   'app_buckets': ['L5-18','L5-29'],
   'locations': ['L5-18 libbusiness_ai_camera.so@0x46de3 (L8-03 新检出)','L5-29 libbusiness_article.so@0x62802'],
   'role_inference': 'key= 形式签名/校验用共享串；L5-29 卡推断为请求签名 key', 'confidence': '同值关系【确证】；用途【推断】'},
  {'id': 'K10', 'len': 13, 'shape': 'lower+upper+digit+symbol; 含 @ 不含 #', 'distinct_values': 1,
   'app_buckets': ['L5-24'], 'locations': ['L5-24 libbusiness_photograph_reading.so@0x2e655 (L8-03 新检出)'],
   'role_inference': '同型 13 字符符号混合固定串；不在 L5-24 卡所列 5 条 JS atom 内', 'confidence': '存在性/长度【确证】；角色【未知】'},
 ],
 'singletons_of_interest': [
  {'id': 'S13', 'bucket': 'L5-24', 'len': 16, 'shape': 'lowercase hex', 'location': 'detailMixin-9250948c.js.bin STREAM_TTS 后 (idx230)'},
  {'id': 'S14', 'bucket': 'L5-24', 'len': 32, 'shape': 'alnum lower+upper+digit', 'location': 'detailMixin-9250948c.js.bin appKey 后 (idx232)'},
  {'id': 'S15', 'bucket': 'L5-35', 'len': 16, 'shape': 'alnum+symbol lower+upper+digit', 'location': 'libbusiness_user_center.so@0x14195 (from=dictpen&yid= 邻接)'},
  {'id': 'S16', 'bucket': 'L5-20', 'len': 32, 'shape': 'alnum lower+upper+digit', 'location': 'libjsapi_hiecho.so@0x147ef'},
  {'id': 'S17', 'bucket': 'L5-29', 'len': 32, 'shape': 'alnum lower+upper+digit', 'location': 'libbusiness_article.so@0x6347c'},
  {'id': 'S18', 'bucket': 'L5-29', 'len': 16, 'shape': 'alnum lower+upper+digit', 'location': 'libbusiness_article.so@0x6349d'},
  {'id': 'S19', 'bucket': 'L5-29', 'len': 16, 'shape': 'alnum lower+upper+digit', 'location': 'libjsapi_article.so@0x17bbd'},
  {'id': 'S20', 'bucket': 'L5-02', 'len': 16, 'shape': 'lowercase hex', 'location': 'libbusiness_mediaplayer.so@0xa0934 (mediaIdKey= 邻接)'},
  {'id': 'S21', 'bucket': 'L5-02', 'len': 16, 'shape': 'alnum+digit (非 hex)', 'location': 'libbusiness_mediaplayer.so@0xa0945 (mediaIdKey= 邻接)'},
  {'id': 'S22', 'bucket': 'L5-03', 'len': 32, 'shape': 'alnum; hasdigit=False', 'location': 'libbusiness_reciter.so 偏移 372173 (0x5adcd)'},
  {'id': 'S23', 'bucket': 'L5-03', 'len': 32, 'shape': 'alnum; hasdigit=True', 'location': 'libbusiness_reciter.so 偏移 397971 (0x61293)'},
  {'id': 'S24', 'bucket': 'L5-09', 'len': 36, 'shape': 'alnum+symbol; 含 = ; base64 风格', 'location': 'libbusiness_clouddisk.so@0x12c21a (Apollo secret 候选之一；具体归属见 L5-09#13)'},
  {'id': 'S25', 'bucket': 'L5-11', 'len': 14, 'shape': 'lower+upper+digit+symbol; 含 #', 'location': 'libbusiness_parentcontrol.so@0x3e550 (key= 值)'},
  {'id': 'S26', 'bucket': 'L5-11', 'len': 14, 'shape': 'lower+upper+digit+symbol; 含 @ 与 #', 'location': 'libbusiness_parentcontrol.so@0x3e563 (key= 值)'},
  {'id': 'S27', 'bucket': 'L5-15', 'len': 11, 'shape': 'lowercase+digit; 两份 .so 同值', 'location': 'libjsapi_dictation.so@308988 (0x4b6fc) 与 libbusiness_dictation.so@428651 (0x68a6b)'},
  {'id': 'S28', 'bucket': 'L5-16', 'len': 21, 'shape': 'lower+upper+digit+symbol; 不含 @/#', 'location': 'libbusiness_universal_scan.so@0x327df'},
  {'id': 'S29', 'bucket': 'L5-18', 'len': 11, 'shape': 'lowercase+symbol; 无数字/大写', 'location': 'libbusiness_ai_camera.so keyid= 后值 @0x46d60'},
  {'id': 'S30', 'bucket': 'L5-17', 'len': 11, 'shape': 'lowercase+digit', 'location': 'libbusiness .so .rodata (L5-17#10)'},
  {'id': 'S31', 'bucket': 'L5-17', 'len': 14, 'shape': '含符号 @#', 'location': 'libbusiness .so .rodata (L5-17#10)'},
  {'id': 'S32', 'bucket': 'L6-08', 'len': 8, 'shape': 'lowercase+digit', 'location': 'speechasr.json appKey'},
  {'id': 'S33', 'bucket': 'L6-08', 'len': 32, 'shape': 'lowercase+digit (无大写)', 'location': 'speechasr.json appSecret (与 K05 不同值)'},
 ],
 'cross_relations': [
  'K04 与 L6-08 poemrecite.json appKey 同值；K05 与 poemrecite.json appSecret 同值（【确证】）',
  'K01/K02/K03/K10 四条 13 字符符号混合串互不相同（【确证】）；K01 与 K03 含 @ 与 #，K02/K10 含 @ 不含 #',
  'K06 与 K05（32 字符）不同值；K06 值长 31、总串长 35',
  'L5-24 detailMixin 四个值：idx230=独立 16hex；idx232=独立 32 字符；idx234=K04；idx235=K05',
  'L5-19 JS 三个值 = K04/K05/K01；native libbusiness_littlep.so 仅见 K01 同值',
 ],
}
open(os.path.join(OUT, 'cred_clusters.json'), 'w', encoding='utf-8').write(json.dumps(clusters, ensure_ascii=False, indent=1) + '\n')
print('clusters written', len(clusters['clusters']))