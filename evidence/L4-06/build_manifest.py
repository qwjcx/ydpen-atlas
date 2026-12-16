import os, json, hashlib, datetime
HERE = os.path.dirname(os.path.abspath(__file__))
DESC = {
 'README.md': '证据包说明（对象/锚定哈希/复现命令/期望值/限制）',
 'amr_scan.json': '39 个预设 .amr 全量扫描：ZIP 结构、manifest 字段、cert 逐条 size+md5 校验；含拍照朗读 166 条 cert 全表',
 'summary.json': '卡内数字复算基线（由 summarize_amr.py 生成）',
 'amr_table.tsv': '39 个 .amr 清单：appid/名称/版本/字节/sha256/成员数/cert 数/校验通过数/未入 cert 的文件',
 'photo_manifest.json': '拍照朗读 8001735023580768 的 manifest.json 原文（纯清单，无可执行内容）',
 'local_packages_primary.json': '包索引快照 etc/miniapp/resources/local_packages.json（PackageList 2 条）',
 'local_packages_secondary.json': '包索引快照 oem/secondary/etc/miniapp/resources/local_packages.json（PackageList 33 条）',
 'local_packages_thirdparty.json': '包索引快照 etc/miniapp/resources/local_packages_thirdparty.json（PackageList 8 条）',
 'dump_vs_amr.json': '已安装 manifest dump（38 段）与 39 个 .amr 内 manifest 的对账摘要',
 'custom_amr_check.json': '3 个自建/改包 .amr 结构对照（仅计数/摘要，不含密钥/证书文件名）',
 'pms_analysis.json': 'libfalcon ELF 元数据、PMS 字符串地址、xref 函数、导出 PMS 相关符号与关键函数引用',
 'pms_disasm.json': 'executeInstallPackage/verifyAmrContent/processArchLibs 等关键函数 BL 目标与字符串引用指令窗口',
 'pms_windows.json': 'verifyAmrContent cert/md5 引用处与 processArchLibs 改名处的指令窗口',
 'bl_callers.json': '原始 BL 调用者扫描：若干 PMS 方法无直接 BL 调用者（间接/虚派发）',
 'scan_amr_remote.py': '生成 amr_scan.json 的服务器脚本（仅标准库）',
 'analyze_pms_remote.py': '生成 pms_analysis.json 的服务器脚本（pyelftools+capstone）',
 'disasm_pms_remote.py': '生成 pms_disasm.json 的服务器脚本',
 'disasm_windows_remote.py': '生成 pms_windows.json 的服务器脚本',
 'bl_callers_remote.py': '生成 bl_callers.json 的服务器脚本',
 'summarize_amr.py': '本地复算 summary.json 与 amr_table.tsv',
 'dump_vs_amr.py': '本地对账 dump/manifests.txt 与 amr_scan.json（参数为 dump 路径）',
 'custom_amr_check.py': '本地对 3 个自建/改包 .amr 做结构对照（参数为 .amr 路径）',
 'build_manifest.py': '生成本 manifest（计算各文件 sha256/bytes，生成 E-<sha256[:12]>）',
 'addrcheck_remote.py': '核对 libfalcon .rodata 目标串（libs/、__templibs、extract arch libs 等）的虚拟地址',
}
files = sorted(f for f in os.listdir(HERE) if f != 'manifest.json' and not f.startswith('_') and os.path.isfile(os.path.join(HERE, f)))
unknown = [f for f in files if f not in DESC]
if unknown: print('WARN no desc', unknown)
entries = []
for f in files:
    b = open(os.path.join(HERE, f), 'rb').read()
    h = hashlib.sha256(b).hexdigest()
    entries.append({'id': 'E-' + h[:12], 'sha256': h, 'path': f, 'bytes': len(b), 'description': DESC.get(f, f), 'tier': 'Tier 1', 'replay': True})
scan = json.load(open(os.path.join(HERE, 'amr_scan.json'), encoding='utf-8-sig'))
photo = next(x for x in scan['apps'] if x['appid_file'] == '8001735023580768')
manifest = {
 'bucket': 'L4-06',
 'title': 'amr_manifest_cert（rubric B）',
 'rubric': 'B',
 'snapshot': 'SNAP-2026-12-15',
 'generated': '2026-12-15',
 'source': {
   'libfalcon': {'rootfs_rel': 'usr/lib/libfalcon.so', 'bytes': 10559696, 'sha256': '96f5b1f99c4c69edf8237ffe9f0bd64dfca74a0d34f2b81a6b7b5b4316fcb7e5', 'in_repo': False, 'note': '第三方固件库；公开仓库不收录二进制本体，复现时从快照解包树或设备只读取'},
   'amr_scope': 'rootfs_x: etc/miniapp/resources/presetpkgs/*.amr (2) + oem/secondary/etc/miniapp/resources/presetpkgs/*.amr (37) = 39',
   'photo_reading_amr': {'rootfs_rel': photo['rel'], 'bytes': photo['file_size'], 'sha256': photo['sha256'], 'in_repo': False},
   'manifests_dump': {'bytes': 2050104, 'segments': 38, 'in_repo': False, 'note': 'Tier 0 输入；仅摘要 dump_vs_amr.json 公开'},
   'custom_amr': '3 个自建/改包样本（Tier 0 输入；仅摘要 custom_amr_check.json 公开）'
 },
 'toolchain': {'server_python': '3.12.3', 'pyelftools': '0.33', 'capstone': '5.0.7', 'local_python': '3.14.6'},
 'redaction': ['不含二进制/固件/私钥/证书主体', '不含完整设备 SN', '不含内网地址', '不含构建路径', '脚本以参数接收 rootfs_x 路径，不固化本机绝对路径'],
 'entries': entries
}
open(os.path.join(HERE, 'manifest.json'), 'w', encoding='utf-8').write(json.dumps(manifest, ensure_ascii=False, indent=1))
print('entries', len(entries), 'ids unique', len(set(e['id'] for e in entries)))
for e in entries: print(e['id'], e['bytes'], e['path'])