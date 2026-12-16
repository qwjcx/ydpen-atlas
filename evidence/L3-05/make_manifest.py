import os, json, hashlib
B = os.path.dirname(os.path.abspath(__file__))
DESC = [
 ('01_image_inventory.tsv', '图像相关 inventory 项 95 条（54 文件 + 41 链接）：路径/类型/大小/sha256/SONAME/NEEDED/导出/导入', 'replay'),
 ('02_revdeps.tsv', '图像 SONAME 的 DT_NEEDED 反向依赖（1,069 ELF 全树扫描）', 'replay'),
 ('03_dynsym_opencv343_core.tsv', 'OEM libopencv_core.so.3.4.3 全量 .dynsym（2,166 项）', 'replay'),
 ('04_dynsym_opencv343_imgproc.tsv', 'OEM libopencv_imgproc.so.3.4.3 全量 .dynsym（793 项）', 'replay'),
 ('05_dynsym_opencv343_imgcodecs.tsv', 'OEM libopencv_imgcodecs.so.3.4.3 全量 .dynsym（346 项）', 'replay'),
 ('06_dynsym_opencv343_objdetect.tsv', 'OEM libopencv_objdetect.so.3.4.3 全量 .dynsym（375 项）', 'replay'),
 ('07_dynsym_jpeg8.tsv', 'usr/lib/libjpeg.so.8.2.2 全量 .dynsym（161 项）', 'replay'),
 ('08_dynsym_png16.tsv', 'usr/lib/libpng16.so.16.37.0 全量 .dynsym（292 项）', 'replay'),
 ('09_dynsym_turbojpeg0.tsv', 'usr/lib/libturbojpeg.so.0.2.0 全量 .dynsym（89 项）', 'replay'),
 ('10_dynsym_qrencode4.tsv', 'usr/lib/libqrencode.so.4.1.1 全量 .dynsym（94 项）', 'replay'),
 ('11_dynsym_opencv3415_core.tsv', '系统 libopencv_core.so.3.4.15 全量 .dynsym（2,177 项）', 'replay'),
 ('12_dynsym_opencv3415_imgproc.tsv', '系统 libopencv_imgproc.so.3.4.15 全量 .dynsym（732 项）', 'replay'),
 ('13_exports_grouped_opencv.tsv', '6 个 OpenCV 模块导出按类/命名空间分组计数与样本', 'replay'),
 ('14_version_diff_core.tsv', 'core 导出符号差集 3.4.3 vs 3.4.15（only_3.4.3 152 / only_3.4.15 178）', 'replay'),
 ('15_version_diff_imgproc.tsv', 'imgproc 导出符号差集 3.4.3 vs 3.4.15（only_3.4.3 52 / only_3.4.15 21）', 'replay'),
 ('16_symbol_users.tsv', '全树 ELF 中有 cv/jpeg/png/QRcode/tj 未定义符号引用的 27 个文件与计数', 'replay'),
 ('17_dep_imports.tsv', '9 个关键使用者（libyocr/libYoudaoStitch/libyscreen_class/yuyv2bmp/libvhumanoffline/libfalcon/miniapp/hal-ccamera/libydhal_devices）图像符号明细', 'replay'),
 ('18_runtime_maps_opencv.tsv', '逐 PID libopencv 映射（引自 L2-04/01_ps.txt 与 L0-06/out3，附行号）', 'recorded'),
 ('19_version_strings.txt', '版本串摘录（构建机路径替换为 <build-src>）', 'recorded'),
 ('20_codec_and_format_strings.txt', '编解码源码名/格式标识/导出 API 摘录', 'recorded'),
 ('elf_scan_srv.py', '服务器只读：全树 ELF 元数据扫描（argv[1]=rootfs_x）', 'replay'),
 ('dump_libs_srv.py', '服务器只读：11 主库 + 9 使用者 .dynsym 导出（argv[1]=rootfs_x）', 'replay'),
 ('symusers_srv.py', '服务器只读：全树 ELF 图像符号引用扫描（argv[1]=rootfs_x）', 'replay'),
 ('srv_strings_probe.py', '服务器只读：版本/格式串过滤（argv[1]=rootfs_x；剔除构建路径）', 'replay'),
 ('build_evidence.py', '本地：inventory + 扫描 JSON → 01/02 + dynsym 表', 'replay'),
 ('analyze_exports.py', '本地：导出分组 + 版本差集', 'replay'),
 ('finalize_evidence.py', '本地：编号改名 + 16/17/18', 'replay'),
 ('make_manifest.py', '本地：生成本 manifest.json', 'replay'),
 ('README.md', '证据包说明与复现步骤', 'replay'),
]
items=[]
for fn, desc, replay in DESC:
    p=os.path.join(B,fn)
    b=open(p,'rb').read()
    h=hashlib.sha256(b).hexdigest()
    items.append({'id':'E-'+h[:12],'sha256':h,'bytes':len(b),'path':'evidence/L3-05/'+fn,'description':desc,'tier':'Tier 1','replay':replay})
m={'bucket':'L3-05','title':'图像库（rubric B）','snapshot':'SNAP-2026-12-15','generated_at':'2026-12-15','tier':'Tier 1 公开脱敏证据包',
   'note':'只读静态采集（rootfs_x + 既有 /proc maps 快照）；不含二进制本体、SN、密钥、本机路径、构建机绝对路径。中间大文件（elf_scan.json 等）不入包，可由 srv_*.py 重建。',
   'capture_method':'服务器 sudo python3 + pyelftools 0.33 只读解析 rootfs_x；本地 Windows Python 3.14 汇总；运行态 maps 复用 evidence/L2-04、L0-06 既有只读快照',
   'items':items}
json.dump(m, open(os.path.join(B,'manifest.json'),'w',encoding='utf-8'), ensure_ascii=False, indent=2)
print('entries', len(items), 'total bytes', sum(i['bytes'] for i in items))