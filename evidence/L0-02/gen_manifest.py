import hashlib, json, os
root = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
evdir = os.path.join(root, 'evidence', 'L0-02')
def sha(p):
    h=hashlib.sha256()
    with open(p,'rb') as f:
        while True:
            b=f.read(8*1024*1024)
            if not b: break
            h.update(b)
    return h.hexdigest()
meta = {
 'EVIDENCE.md': ('doc','recorded','本桶证据说明：采集条件、复现命令、脱敏与局限'),
 'gen_manifest.py': ('script','replayable','生成本 manifest：逐文件 sha256 与 E 编号'),
 'probe_storage.sh': ('script','replayable','只读探针 1：sysfs/queue/分区/by-name/mounts/df/blkid/dumpe2fs/fdisk'),
 'probe_storage2.sh': ('script','replayable','只读探针 2：boot0/boot1/rpmb、sysfs 分区 size/start/ro、/proc/mounts、/proc/swaps、fstab'),
 'out1_storage_runtime.txt': ('output','replayable','探针 1 输出：eMMC 容量/sysfs、12 分区、by-name、mounts、df、blkid、dumpe2fs -h p11/p12、fdisk GPT'),
 'out2_boot_rpmb.txt': ('output','replayable','探针 2 输出：boot0/boot1 force_ro、rpmb 节点、queue、/proc/swaps、fstab/fstab_userdisk 原文'),
 'out3_image_headers.json': ('output','replayable','镜像头部：FIT magic d00dfeed、erofs superblock magic 0xe0f5e1e2、ext4 参数、大小'),
 'out4_image_blank_check.txt': ('output','replayable','镜像零区检查：trust_b 全零、misc 非零区、userdata ext4 superblock 0xef53'),
 'out5_image_strings.txt': ('output','replayable','镜像头部可打印字符串与 FDT totalsize：FIT 描述、misc version_a/version_b'),
 'out6_sha256_verify.txt': ('output','replayable','SHA256SUMS 逐项复算：24/24 OK，mismatch=0，elapsed 206.3s'),
 'out7_size_calc.txt': ('output','replayable','由 512B 扇区与 GPT 复算各分区字节/KiB/MiB/GiB 与间隙'),
 'inspect_images.py': ('script','replayable','读取镜像头部的 Python 脚本'),
 'inspect_blanks.py': ('script','replayable','统计零区与 ext4 superblock 的 Python 脚本'),
 'inspect_strings.py': ('script','replayable','提取镜像头部字符串/FDT totalsize 的 Python 脚本'),
 'verify_sha256.py': ('script','replayable','对 SHA256SUMS 24 项逐文件 sha256 复算的 Python 脚本'),
 'calc_numbers.py': ('script','replayable','容量/分区大小换算脚本'),
 'query_inventory.py': ('script','recorded','inventory.json 中存储相关路径查询脚本'),
 'sources/SHA256SUMS': ('source','recorded','fw_dump/SHA256SUMS 的未改动副本（24 行）'),
 'sources/proc_partitions.txt': ('source','recorded','fw_dump/proc_partitions.txt 未改动副本（/proc/partitions 实测）'),
 'sources/by_name.txt': ('source','recorded','fw_dump/by_name.txt 未改动副本（/dev/block/by-name 12 条软链）'),
 'sources/meta_storage_dmesg_excerpt.txt': ('excerpt','recorded','fw_dump/meta/dmesg.txt 的存储相关行摘录（已剔除 Serial/MAC 行）'),
 'sources/rootfs_fstab_blocklink_excerpt.txt': ('excerpt','recorded','从 rootfs.tar 提取的 /etc/fstab、fstab_userdisk、S20blocklink 全文与 S21mountall 关键行'),
 'sources/meta/cmdline.txt': ('source','recorded','fw_dump/meta/cmdline.txt 未改动副本'),
 'sources/meta/devices.txt': ('source','recorded','fw_dump/meta/devices.txt 未改动副本（含 248 rpmb）'),
 'sources/meta/df.txt': ('source','recorded','fw_dump/meta/df.txt 未改动副本'),
 'sources/meta/initd_ls.txt': ('source','recorded','fw_dump/meta/initd_ls.txt 未改动副本（含 S20blocklink、S21mountall、S10async_commit）'),
 'sources/meta/mounts.txt': ('source','recorded','fw_dump/meta/mounts.txt 未改动副本'),
}
entries=[]
for dp,dn,fn in os.walk(evdir):
    for n in sorted(fn):
        full=os.path.join(dp,n)
        rel=os.path.relpath(full, evdir).replace('\\','/')
        if rel=='manifest.json': continue
        if rel not in meta:
            print('UNMAPPED', rel); continue
        kind,replay,desc=meta[rel]
        h=sha(full)
        entries.append({'id':'E-'+h[:12],'sha256':h,'path':'evidence/L0-02/'+rel,'kind':kind,'tier':'Tier1','replay':replay,'description':desc})
extra=[
 ('report/preflight.txt','source','recorded','P0.5 预检原始输出（含分区/by-name/df/mounts；本桶未改动）'),
 ('report/preflight.md','source','recorded','P0.5 预检报告（本桶未改动）'),
 ('inventory.json','source','recorded','根文件树清单：fstab、S20blocklink、S21mountall、/usr/bin/mount 等路径与哈希（本桶未改动）'),
]
for rel,kind,replay,desc in extra:
    full=os.path.join(root, rel.replace('/', os.sep))
    h=sha(full)
    entries.append({'id':'E-'+h[:12],'sha256':h,'path':rel,'kind':kind,'tier':'Tier1','replay':replay,'description':desc,'owned_by_bucket':False})
entries.sort(key=lambda e: e['path'])
ids=[e['id'] for e in entries]
assert len(ids)==len(set(ids)), 'duplicate E id'
manifest={
 'bucket':'L0-02',
 'title':'存储(eMMC/分区)',
 'rubric':'C',
 'snapshot':'SNAP-2026-12-15',
 'captured_at':'2026-12-16T00:20+08:00',
 'capture_condition':'设备运行态（Linux 5.10.160 #6 SMP aarch64）；root 只读 SSH 2222 执行 probe_storage.sh / probe_storage2.sh（sh -s，exit 0）；另在 PC 对 fw_dump 快照做静态头部/哈希分析；未写块设备、未 mount/umount、未 fsck。',
 'replay_command':'Get-Content -Raw evidence/L0-02/probe_storage.sh | ssh -i <key> -p 2222 root@<pen-ip> "sh -s"（cwd=仓库根）；静态复算见 EVIDENCE.md §2',
 'address_rule':'证据 ID = E-<sha256[:12]>；sha256 为对应文件整文件哈希；path 相对仓库根。',
 'redaction':'无设备 SN、无完整密钥、无本机绝对路径、无 192.168.x.x；探针主机名替换为 <hostname>，blkid UUID 替换为 <redacted>；未复制含 CPU Serial / WLAN MAC 的原始 dmesg 与 cpuinfo。',
 'entries':entries,
}
out=os.path.join(evdir,'manifest.json')
with open(out,'w',encoding='utf-8') as f:
    json.dump(manifest,f,ensure_ascii=False,indent=2)
    f.write('\n')
print('entries',len(entries))
for e in entries: print(e['id'], e['path'])