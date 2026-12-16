# L3-05 图像库 · 证据包（Tier 1 公开脱敏）

- bucket: L3-05　layer: L3　rubric: B　snapshot: SNAP-2026-12-15
- 对象：rootfs_x（system_a.img 的 erofs 解包树）中与图像相关的 ELF 共享库/可执行文件，主线为 OEM OpenCV 3.4.3 四模块与 /usr/lib OpenCV 3.4.15 六模块双栈，以及 libjpeg-turbo / libpng / libturbojpeg / libqrencode / libfreetype 等。
- 原始物（只读、未改）：fw_dump/system_a.img → 服务器解包树 rootfs_x（4,035 文件 + 1,114 链接，见 inventory.json）；本目录不复制任何二进制。
- 本目录全部为 Tier 1 公开脱敏：脚本 + 摘录 + 输出；不含完整 SN、密钥、本机绝对路径、设备 IP 或构建机源码绝对路径（均已剔除）。

## 1. 方法（全部只读）
1. 枚举：inventory.json（4035 文件/1114 链接）按路径正则匹配图像相关名（opencv|jpeg|png|yuv|webp|gif|bmp|tiff|…）→ 95 条（54 文件 + 41 链接）。
2. 全树 ELF 扫描：服务器侧 sudo python3（pyelftools 0.33）遍历 rootfs_x，解析 ELF 头、DT_NEEDED/DT_SONAME、DT_RPATH/DT_RUNPATH 计数、.dynsym 计数 → 1,069 个 ELF，0 错误。
3. 定向 dynsym 导出：对 11 个主库（OEM OpenCV×4、系统 OpenCV×2、libjpeg、libpng、libturbojpeg、libqrencode、libfreetype）+ 9 个关键使用者导出 .dynsym 全表并用 c++filt 还原修饰名。
4. 反向依赖两层：①DT_NEEDED 图（全树 ELF）；②符号级（全树 ELF 的未定义符号按 openssl 风格前缀归类：cv::(Itanium)/cvXxx/jpeg_/png_/QRcode/tjXxx）。
5. 运行态（复用既有只读快照，不新连线）：evidence/L2-04/01_ps.txt、evidence/L0-06/out3_proc_fd_maps_dt.txt 的逐 PID maps，提取 libopencv 行。
6. 版本/格式串：服务器侧只读正则过滤；构建机源码绝对路径不入公开证据。

## 2. 文件索引
| 文件 | 内容 |
|---|---|
| 01_image_inventory.tsv | 95 条图像相关 inventory 项（路径/类型/大小/sha256/soname/NEEDED/导出/导入/ELF 标记） |
| 02_revdeps.tsv | 各图像 SONAME 的 DT_NEEDED 反向依赖行 |
| 03–06_dynsym_opencv343_*.tsv | OEM OpenCV 3.4.3 core/imgproc/imgcodecs/objdetect 全量 .dynsym（有名符号） |
| 07–10_dynsym_*.tsv | libjpeg8 / libpng16 / libturbojpeg0 / libqrencode4 全量 .dynsym |
| 11–12_dynsym_opencv3415_*.tsv | 系统 OpenCV 3.4.15 core/imgproc 全量 .dynsym |
| 13_exports_grouped_opencv.tsv | 6 个 OpenCV 模块的导出按类/命名空间分组计数 + 样本 |
| 14_version_diff_core.tsv、15_version_diff_imgproc.tsv | 3.4.3 vs 3.4.15 导出符号差集（mangled 名） |
| 16_symbol_users.tsv | 全树 27 个有图像符号未定义引用的 ELF（cv/jpeg/png/qrencode/turbojpeg 计数 + cv 样本） |
| 17_dep_imports.tsv | 9 个关键使用者的图像相关未定义符号明细（cv::、jpeg_、png_、QRcode 等） |
| 18_runtime_maps_opencv.tsv | 逐 PID 的 libopencv 映射行（来源与行号） |
| 19_version_strings.txt | 版本串摘录（构建路径已替换为 <build-src>） |
| 20_codec_and_format_strings.txt | 编解码源码/格式标识/导出 API 摘录 |
| srv_elf_scan.py / srv_dump_libs.py / srv_symbol_users.py / srv_strings_probe.py | 服务器侧只读采集脚本（ROOTFS_X 由 argv 传入） |
| build_evidence.py / analyze_exports.py / finalize_evidence.py | 本地表格构建脚本（读 inventory.json + 服务器 JSON 输出） |

## 3. 复现（服务器只读；不写设备）
```sh
# 在服务器（rootfs_x 路径由调用方给出；通过 stdin 传脚本，避免引号事故）
python3 - < srv_elf_scan.py      <ROOTFS_X> > elf_scan.json
python3 - < srv_dump_libs.py     <ROOTFS_X> > libs_detail.json
python3 - < srv_symbol_users.py  <ROOTFS_X> > symbol_users.json
python3 - < srv_strings_probe.py <ROOTFS_X>   # 人工节选 → 19/20（构建路径剔除）
# 本地（Windows + Python 3.14；inventory.json 在 atlas 根）
python build_evidence.py     # 生成 01/02 + 原始名 dynsym/exports/diff 表
python analyze_exports.py    # 生成 exports_grouped_opencv.tsv + version_diff_*.tsv
python finalize_evidence.py  # 改名 01–15，生成 16/17/18
```
说明：elf_scan.json / libs_detail.json / symbol_users.json 为中间大文件（约 8.7 MB），不随证据包入库，按上列命令可重建。

## 4. 限制与脱敏
- 只读静态：未运行图像编解码、未调用 OpenCV API、未打开小程序；深度为 II。
- 运行态只引用既有快照 maps（/proc 只证明库被映射，不证明调用）。
- 构建机源码路径、本机路径、设备 IP、SN、密钥均不在本包。