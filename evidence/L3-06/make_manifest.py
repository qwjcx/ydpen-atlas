# -*- coding: utf-8 -*-
# Build evidence/L3-06/manifest.json (E-<sha256[:12]> content-addressed).
import os, hashlib, json
HERE = os.path.dirname(os.path.abspath(__file__))
DESC = {
  'README.md': '证据包说明（目录、重放步骤、脱敏与限制）',
  'out1_audio_inventory.tsv': 'inventory.json 中音频正则命中的 689 项（585 文件 + 104 链接）',
  'out2_elf_metadata.tsv': '74 个音频路径 ELF 的 ELF 元数据与 NEEDED/dynsym 计数（含 inventory 哈希一致性）',
  'out3_reverse_deps.tsv': '59 个音频 SONAME 的反向依赖表（DT_NEEDED 去重计数）',
  'out4_exports_summary.tsv': '本地解析 69 个 ELF（62 唯一 sha256）的导出/导入计数与 NEEDED',
  'out5_version_strings.txt': '69 个 ELF 的版本/版权字符串（构建路径已脱敏）',
  'out6_key_strings.txt': '69 个 ELF 的音频关键字符串摘录（每文件≤160 条，已脱敏）',
  'out7_needed_graph.tsv': '74 个音频路径 ELF 的 NEEDED 音频依赖子图',
  'out8_needed_detail.txt': '13 个关键二进制的完整 NEEDED 列表',
  'out9_exports_groups.txt': 'libasound 导出分组计数；厂商库全量导出；编解码库导出概览',
  'out10_import_usage.txt': '按导入符号统计的音频 API 调用者（snd_pcm/avcodec/opus/speex/FLAC/mad/rockaa 等）',
  'out11_asound_custom_strings.txt': '定制 libasound 的 ALSA_LIB_* 字符串与 speexrate 插件字符串',
  'out12_pen_runtime_maps.txt': '笔只读运行态：两守护进程 maps 音频库、/proc/asound/pcm、PCM status（recorded）',
  'out12b_pen_ps.txt': '笔只读运行态：音频守护进程 ps 链（recorded）',
  'out13_key_exports.txt': '关键库导出分组明细',
  'out14_audio_elf_list.txt': '74 个音频路径 ELF 清单与本地解析标记',
  'raw/elfscan_all.tsv': '服务器端全树 1069 个 ELF 的 NEEDED/dynsym 计数（底表）',
  'raw/audio_exports.json': '服务器端 74 个音频路径 ELF 的导出/导入/NEEDED 原样 JSON',
  'elfscan_server.py': '服务器端只读 ELF 扫描脚本（产出 raw/*）',
  'scan_inventory.py': 'inventory 音频条目筛选脚本（产出 out1）',
  'build_outputs.py': '构建 out2/out3/out4 与 exports/（需临时 _work/ 二进制）',
  'extract_strings.py': '脱敏字符串抽取（产出 out5/out6）',
  'import_usage.py': '导入符号调用者分析（产出 out10）',
  'asound_strings.py': 'libasound/speexrate 定制字符串抽取（产出 out11）',
  'summarize_exports.py': '导出分组/厂商库全量导出汇总（产出 out9）',
  'key_exports.py': '关键库导出分组（产出 out13）',
  'dump_needed.py': '关键二进制 NEEDED 明细（产出 out8）',
  'list_audio_elfs.py': '音频 ELF 清单（产出 out14）',
  'dump_imports.py': 'SoundPlayer/SoundRecord 导入符号转储（辅助）',
  'dump_imports2.py': '两守护进程音频相关导入筛选（辅助）',
  'probe_extra.py': 'libbf/hal-audio/libfspTst/libyddal_base/adapter 字符串探查（辅助）',
  'probe_pen.sh': '笔只读探针脚本（产出 out12）',
  'print_sets.py': '依赖集合/目录分布打印（辅助）',
  'query_inv2.py': 'inventory 额外音频路径查询（辅助）',
  'make_manifest.py': '本 manifest 生成脚本',
}
RECORDED = {'out12_pen_runtime_maps.txt', 'out12b_pen_ps.txt'}
entries = []
for dp, dn, fn in os.walk(HERE):
    for f in sorted(fn):
        p = os.path.join(dp, f)
        rel = os.path.relpath(p, HERE).replace('\\', '/')
        if rel == 'manifest.json': continue
        data = open(p, 'rb').read()
        h = hashlib.sha256(data).hexdigest()
        if rel in DESC:
            desc = DESC[rel]
        elif rel.startswith('exports/'):
            lib = os.path.basename(rel)[:-len('.exports.tsv')]
            desc = '完整定义导出表（bind/type/shndx/value/size/name）：' + lib
        else:
            desc = 'L3-06 证据文件'
        entries.append({'id': 'E-' + h[:12], 'sha256': h, 'path': rel, 'bytes': len(data), 'description': desc, 'tier': 'Tier 1', 'replay': rel not in RECORDED})
entries.sort(key=lambda e: e['path'])
man = {
  'bucket': 'L3-06',
  'title': '音频前端（rubric B）',
  'snapshot': 'SNAP-2026-12-15',
  'source': {
    'name': 'rootfs_x (system_a erofs unpack) + pen runtime (read-only /proc)',
    'in_repo': False,
    'note': '固件二进制不随公开仓库分发；本包仅保留元数据/哈希/符号名/脱敏字符串摘录'
  },
  'toolchain': {'python_local': '3.14.6', 'python_server': '3.12.3', 'server_kernel': 'Linux 6.8.0-151-generic'},
  'entries': entries,
}
open(os.path.join(HERE, 'manifest.json'), 'w', encoding='utf-8').write(json.dumps(man, ensure_ascii=False, indent=2) + '\n')
print('entries', len(entries), 'bytes', sum(e['bytes'] for e in entries), 'unique ids', len(set(e['id'] for e in entries)))
