#!/usr/bin/env python3
# Build evidence/L6-03/manifest.json with content-addressed IDs E-<sha256[:12]>.
# Usage: python3 gen_manifest.py
import os, sys, json, hashlib

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)          # evidence/L6-03
BASE = os.path.dirname(os.path.dirname(ROOT))  # repo root (parent of evidence/)
DESC = {
    '01_inventory.txt': 'inventory.json 基线：asr/ 7 文件 + libyasr2/SoundRecord/speechasr.json 等的 bytes/mode/sha256 与合计',
    '02_conf.json': 'output/asr/conf.json 原文（wenet pipeline 模型配置，2302 B）',
    '03_speechasr_redacted.txt': 'speechasr.json 字段名（值全部脱敏）',
    '04_headers.txt': '4gram/onnx/npz/ncnn_bin 前 128 B hexdump 与 cnnblock/model.param 原文',
    '05_npz_structure.json': 'model-weight.npz 全部 293 个 .npy 条目（name/dtype/shape/size）与汇总（dtype/形状/层号/scale）',
    '06_onnx_graph.json': 'cnn.onnx protobuf 解析：ir/opset/输入输出/4 initializer/4 node/属性',
    '07_ncnn_model.json': 'cnnblock/model.model 布局、与 ONNX initializer 字节匹配、float 统计',
    '08_kenlm_header.txt': '4gram.bin KenLM magic/头字段/计数/排序哈希段观察',
    '09_words_txt.txt': 'words.txt 11639 行、id 0..11638 连续、特殊 token 与首尾样本',
    '10_libyasr2_strings.txt': 'libyasr2.so NEEDED/dynsym(ydasroffline 18) 与脱敏后的配置键/加载字符串',
    '11_soundrecord_probe.txt': 'SoundRecord NEEDED、导入的 12 个 ydasroffline 符号与相关路径/模式串',
    '12_live_pen.txt': '笔上只读：asr 目录/md5/libyasr2 maps/SoundRecord.log loader 行/已安装树查找',
    '13_amr_scan_summary.json': '39 个预设 .amr ZIP 扫描：无 ASR 模型文件；JS 原子/构建期串计数',
    'README.md': '证据包说明、复现命令、口径与限制',
}
for fn, d in {
    'probe_asr_static.py': '服务器只读采集脚本：产出 02-09（conf/npz/onnx/ncnn/kenlm/words）',
    'probe_elf_strings.sh': '服务器只读 ELF 采集脚本：产出 10-11（含构建路径剔除）',
    'scan_amr.py': '服务器只读脚本：扫描 39 个预设 .amr，产出 13',
    'gen_inventory.py': '本地脚本：从 inventory.json 产出 01',
    'live_pen.sh': '笔上只读探针（stdin 执行）：产出 12',
    'gen_manifest.py': '生成本 manifest 的脚本',
}.items():
    DESC['scripts/' + fn] = d

items = []
for dirpath, dirnames, filenames in os.walk(ROOT):
    dirnames[:] = sorted(d for d in dirnames if d != '__pycache__')
    for fn in sorted(filenames):
        full = os.path.join(dirpath, fn)
        rel = os.path.relpath(full, ROOT).replace(os.sep, '/')
        if rel == 'manifest.json':
            continue
        data = open(full, 'rb').read()
        h = hashlib.sha256(data).hexdigest()
        items.append({
            'id': 'E-' + h[:12],
            'sha256': h,
            'size_bytes': len(data),
            'path': 'evidence/L6-03/' + rel,
            'description': DESC.get(rel, rel),
            'replay': 'replay' if rel.startswith('scripts/') else 'recorded',
        })
manifest = {
    'bucket': 'L6-03',
    'title': 'ASR 模型与数据（wenet pipeline）',
    'snapshot': 'SNAP-2026-12-15',
    'generated_at': '2026-12-16',
    'tier': 'Tier 1 公开脱敏摘录',
    'note': '只读静态采集（服务器 rootfs_x + inventory.json 基线）与笔上只读探针；不含模型权重本体、固件、密钥/凭据值、完整 SN、设备 IP、本机绝对路径或构建路径。',
    'capture_method': 'ssh 只读（stat/sha256sum/md5sum/xxd/strings/readelf/wc）+ python3 解析（zipfile/npy 头/自写 protobuf/struct）+ 39 个 .amr zipfile 扫描 + 笔上只读 sh -s',
    'items': items,
}
out = os.path.join(ROOT, 'manifest.json')
with open(out, 'w', encoding='utf-8') as f:
    json.dump(manifest, f, ensure_ascii=False, indent=2)
    f.write('\n')
print('manifest OK', len(items), 'items ->', out)
for it in items:
    print(it['id'], it['size_bytes'], it['path'], it['replay'])
