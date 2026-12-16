#!/usr/bin/env python3
# build_manifest.py - regenerate evidence/L6-06/manifest.json (no absolute paths)
import hashlib, json, os

HERE = os.path.dirname(os.path.abspath(__file__))
BUCKET_DIR = os.path.dirname(HERE)
ROOT = os.path.dirname(os.path.dirname(BUCKET_DIR))  # ydpen-atlas

DESC = {
    "01_inventory.txt": "7 文件清单/字节/sha256/md5 交叉与 cnnblock 重复投放",
    "02_conf_json.txt": "conf.json 全文（2294 B）与字段口径",
    "03_rknn_specs.json": "vhuman_96x96_fp16.rknn 头字段、attrs/quant_tab、尾部图 JSON 字段",
    "04_npz_model_weight.txt": "model-weight-hash.npz: 204 成员、dtype/shape 统计、与 asr NPZ payload 204/204 重叠、文件名混淆",
    "05_npz_frames.txt": "frames_weight_h256_w256.npz: 75×(coords+frames) 规格与样本统计",
    "06_cnnblock_and_tmp.txt": "cnnblock ncnn 图与哈希、scaling_frequency.sh.tmp 概况",
    "07_strings_and_callchain.txt": "libvhumanoffline/libjsapi_export 关键字符串、JSProxyVHuman 符号、静态调用链",
    "08_live_probe.txt": "笔上只读探针：md5 6/6、/proc maps、/userdisk、日志关键字计数",
    "README.md": "证据包说明、复现命令、口径与限制",
    "scripts/remote_scan.sh": "服务器解包树只读采集脚本（ROOTFS_X 环境变量）",
    "scripts/pad_probe.sh": "笔上只读探针脚本（无地址字面量）",
    "scripts/build_manifest.py": "本 manifest 生成脚本（__dirname 相对路径）",
}

def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()

items = []
for rel, desc in DESC.items():
    p = os.path.join(BUCKET_DIR, rel)
    if not os.path.isfile(p):
        continue
    h = sha256(p)
    items.append({
        "id": "E-" + h[:12],
        "sha256": h,
        "size_bytes": os.path.getsize(p),
        "path": "evidence/L6-06/" + rel,
        "description": desc,
        "replay": "recorded",
    })

manifest = {
    "bucket": "L6-06",
    "title": "vhuman 模型与数据（libvhumanoffline）",
    "snapshot": "SNAP-2026-12-15",
    "generated_at": "2026-12-16",
    "tier": "Tier 1 公开脱敏摘录",
    "note": "只读静态采集（服务器 rootfs_x 解包树 + inventory.json + 笔上只读探针）；不含模型权重/原始二进制/密钥/完整 SN/内网 IP/本机路径/构建路径。",
    "capture_method": "read-only ssh（sha256sum/md5sum/ls/strings/readelf/zipfile/struct 解析）+ inventory.json 基线",
    "items": items,
    "scripts": [i["id"] for i in items if i["path"].endswith((".sh", ".py"))],
}

with open(os.path.join(BUCKET_DIR, "manifest.json"), "w", encoding="utf-8") as f:
    json.dump(manifest, f, ensure_ascii=False, indent=2)
    f.write("\n")
print("items", len(items))
for i in items:
    print(i["id"], i["size_bytes"], i["path"])
