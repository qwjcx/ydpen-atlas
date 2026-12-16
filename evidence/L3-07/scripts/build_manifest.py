#!/usr/bin/env python3
# build_manifest.py -- rebuild evidence/L3-07/manifest.json (E-ID = E-<sha256[:12]>, path repo-relative).
# Usage: python3 evidence/L3-07/scripts/build_manifest.py
import hashlib, json, os

BUCKET = "L3-07"
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))          # .../evidence/L3-07
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # repo root

DESC = {
 "README.md": ("doc", True, "证据包说明：采集条件、文件清单、重放命令、限制与脱敏"),
 "summary.json": ("json", True, "25 个网络/TLS 库的 ELF 元数据、SHA-256、版本串、CA/TLS 关键串、dynsym 计数与完整导出分组表"),
 "revdeps.json": ("json", True, "按 SONAME 汇总的 DT_NEEDED 反向依赖（全树 1069 个 ELF64）"),
 "needed_network_index.tsv": ("tsv", True, "全树涉及网络/TLS 的 99 个 ELF 的完整 DT_NEEDED 列表"),
 "consumer_imports.json": ("json", True, "消费者未定义符号与 25 库导出符号的交集（按库分组）"),
 "dyninfo_key_consumers.txt": ("txt", True, "15 个关键 ELF 的 SONAME/NEEDED/RPATH(构建路径已脱敏)/相关未定义符号"),
 "embedded_stack_scan.txt": ("txt", True, "全树静态 banner 扫描：libdmgr.so.1 内嵌 libcurl 7.54.1 + OpenSSL 1.0.2l；OTA 二进制 NEEDED/导入计数"),
 "libcpr_exports_demangled.txt": ("txt", True, "libcpr 318 个已定义导出的 demangle 名称"),
 "server_version_mentions.txt": ("txt", True, "版本字面量定点探测 + soname 提及扫描（构建路径行已替换）"),
 "pen_probe.txt": ("txt", False, "笔上只读探测：15 库 sha256、符号链接、进程 maps、socket 状态计数、CA 文件（主机名已替换）"),
 "pen_sslstore.txt": ("txt", False, "笔上只读探测：/etc/ssl/certs/ca-certificates.crt 与 openssl.cnf 的大小/sha256/证书块数"),
 "pen_ldcache_env.txt": ("txt", False, "笔上只读探测：/etc/ld.so.cache 不存在；miniapp 环境 LD_LIBRARY_PATH 含 OEM libs 目录"),
 "ca_store_compare.txt": ("txt", False, "快照 rootfs 与运行态 CA 包对比（148 vs 149 证书；bind mount 覆写）"),
 "scripts/netlib_scan.py": ("script", True, "主解析脚本：ELF64/.dynamic/.dynsym/版本串/关键串/全树反向依赖与导入交集"),
 "scripts/unpack_bundle.py": ("script", True, "解包 netlib_scan.py --bundle 输出"),
 "scripts/needed_index.py": ("script", True, "全树 DT_NEEDED 网络库索引"),
 "scripts/dyninfo.py": ("script", True, "单 ELF 动态段与未定义符号明细"),
 "scripts/probe_pen.sh": ("script", True, "笔上只读运行期探测脚本（经 stdin 执行）"),
 "scripts/probe_pen_sslstore.sh": ("script", True, "笔上只读 CA 库探测脚本"),
 "scripts/probe_pen_ldcache.sh": ("script", True, "笔上只读 ld cache/进程环境探测脚本"),
 "scripts/probe_server_strings.sh": ("script", True, "服务器版本串与 soname 提及扫描脚本"),
 "scripts/build_manifest.py": ("script", True, "生成 manifest.json"),
 "scripts/selfcheck.py": ("script", True, "自检：哈希、E-ID、孤儿、脱敏 token"),
 "scripts/verify_card_numbers.py": ("script", True, "从 summary.json/dynsym TSV 复算卡内头条数字并断言其出现在卡中"),
}

LIBS_FULL = ["libcurl","libcpr","libssl","libcrypto","libmbedtls","libmbedcrypto","libmbedx509",
             "libgnutls","libgnutlsxx","libsoup","librtmp","libuwsc","libnanomsg","libevent",
             "libevent_core","libevent_extra","libevent_openssl","libev","libcares"]

def sha256_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()

def main():
    entries = []
    for dp, dn, fn in os.walk(HERE):
        dn[:] = sorted(d for d in dn if d != "__pycache__")
        for f in sorted(fn):
            if dp == HERE and f == "manifest.json":
                continue
            p = os.path.join(dp, f)
            rel = os.path.relpath(p, HERE).replace(os.sep, "/")
            sha = sha256_file(p)
            size = os.path.getsize(p)
            if rel in DESC:
                kind, replay, desc = DESC[rel]
            elif rel.startswith("dynsym_") and rel.endswith(".tsv"):
                lid = rel[len("dynsym_"):-4]
                kind, replay, desc = "tsv", True, "dynsym 全表：%s（idx/value/size/bind/type/shndx/ver/name；已定义+未定义）" % lid
            else:
                kind, replay, desc = "other", False, "未分类文件，待补描述"
            entries.append({
                "id": "E-" + sha[:12],
                "sha256": sha,
                "path": "evidence/L3-07/" + rel,
                "bytes": size,
                "kind": kind,
                "tier": "Tier 1",
                "replay": bool(replay),
                "replay_mode": "replayable" if replay else "recorded",
                "description": desc,
            })
    entries.sort(key=lambda e: e["path"])
    doc = {
        "bucket": BUCKET,
        "title": "网络库（rubric B）",
        "rubric": "B",
        "snapshot": "SNAP-2026-12-15",
        "source": {
            "static": "rootfs_x (system_a.img erofs unpack, read-only snapshot); inventory.json (4035 files / 1114 links)",
            "live": "same pen, root read-only SSH probe via stdin scripts (no writes on device)",
            "binaries_in_repo": False,
            "note": "第三方固件库本体不入库；仅元数据、符号名与字符串摘录"
        },
        "toolchain": {
            "pc_python": "3.14.6 (aggregate/build)",
            "server_python": "3.12.3 (parser, stdlib only)",
            "binutils": "readelf / strings / c++filt (server)"
        },
        "address_rule": "E-ID = E-<sha256[:12]>；sha256 为整文件哈希；path 相对仓库根。",
        "redaction": "无本机绝对路径、无内网 IP、无完整 SN、无密钥、无 CA 文件名、无构建路径；RPATH 构建路径替换为 <redacted-build-path>，主机名替换为 <pen-host>。",
        "entries": entries,
    }
    out = os.path.join(HERE, "manifest.json")
    with open(out, "w", encoding="utf-8", newline="\n") as f:
        json.dump(doc, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print("wrote", out, "entries", len(entries))

if __name__ == "__main__":
    main()
