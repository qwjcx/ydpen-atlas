#!/usr/bin/env python3
"""L8-05 disclosure ledger builder (defensive, read-only).

Reads conflicts.md (single source of truth for conflicts), classifies each
C-row into a disclosure priority (高/中/低/信息), theme and recommendation,
and writes disclosure_ledger.tsv / disclosure_ledger.json plus
recommendations.tsv.  No credential values, no exploit steps, no absolute
host paths are stored in the outputs.
"""
import csv
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
OUT_DIR = os.path.abspath(os.path.join(HERE, ".."))
CONFLICTS = os.path.join(ROOT, "conflicts.md")

SEV_ORDER = ["高", "中", "低", "信息"]
THEME_LABELS = {
    "cred": "凭据/签名材料",
    "integrity": "安装态完整性（cert 对账）",
    "ota": "引导/OTA 与恢复",
    "network": "测试开关/明文端点/信任锚",
    "localperm": "本地权限与安全相关工具错",
    "scope": "行为/证据口径（低）",
    "info": "口径/术语/勘误/过期（信息）",
}

LABELS = {
    "C-001": "OCR 行数/标签映射口径差异（23247 vs 23376）",
    "C-002": "rk3562.cfg 引用缺失模型档",
    "C-003": "version.info 记录 md5 与盘上不一致",
    "C-004": "拍照朗读 cert 166/166 与安装树 2 个 .so 不一致（裁定）",
    "C-005": "appName 拍照朗读 vs 常量名 PhotoAlbum",
    "C-006": "CSS 具名色 148 vs getColor 映射 145",
    "C-007": "falcon_export_symbols 19828 统计口径",
    "C-008": "四套签名栈非穷尽，另有签名/凭据模板",
    "C-009": "preflight 分区块单位 512B vs 1KiB（工具错）",
    "C-010": "/etc/fstab 根挂载行过期",
    "C-011": "DMC OPP 表 vs 运行态频点",
    "C-012": "JSCameraProxy 8 方法口径",
    "C-013": "asound.conf 原盘 vs 运行态",
    "C-014": "hook_speaker_ctrl 与 pcm 名/音量控件",
    "C-015": "bes2600_wlan 驱动目录链接 vs insmod",
    "C-016": "GPU 节点存在但 disabled",
    "C-017": "DT compatible 计数 169 vs 170",
    "C-018": "inventory/rootfs_x 丢 SUID 位（busybox 4755）",
    "C-019": "rootfs.tar 缺 EOF 截断（工具错）",
    "C-020": "check_ota_version 读旧 swap 路径",
    "C-021": "recovery 4.8.3 vs 主系统 4.8.7",
    "C-022": "dmesg 与 tick 时钟轴偏移",
    "C-023": "ADB 开关方法归属 JSystemInfoProxy",
    "C-024": "inventory 漏计顶层目录软链",
    "C-025": "libfalcon QuickJS 依赖措辞",
    "C-026": "OpenCV 3.4.3/3.4.15 双栈并存",
    "C-027": "libpcre32 双构建与 SONAME 归一口径",
    "C-028": "mbed/rockchip 文件名与 SONAME 不一致",
    "C-029": "CA 信任库快照 148 vs 运行态 149",
    "C-030": "localdict 路径拼写/旧路径",
    "C-031": "/openccconfig 路径缺失",
    "C-032": "icudt56l.dat 消费方未定位",
    "C-033": "fuzzy_search 符号解析依赖未列 NEEDED",
    "C-034": "inventory_usr_lib_files 口径（条目非纯文件）",
    "C-035": "libMobileAPI_SHARED 实为 AAC 库",
    "C-036": "jsapi_secondary 10 类/122 成员口径",
    "C-037": "JScreenCastProxy 类名勘误",
    "C-038": "jq 模块 69→68/67 口径",
    "C-039": "运行态 ubus.sock 缺失异常",
    "C-040": "falcon_events 24 与 fireEvent 调用者 47",
    "C-041": "appid 与名称配对口径",
    "C-042": "quickjs framework js.bin 5 vs 6",
    "C-043": "cloudmusic 固定路径 vs 实际 data 目录",
    "C-044": "L5-01 安装态 .so 改名不在 cert",
    "C-045": "L5-02 2.8.10 vs 2.8.11 cert 5 条内容不同",
    "C-046": "L5-03 安装态 reciter .so 改名（节一致）",
    "C-047": "L5-04 安装态 translator .so 改名",
    "C-048": "L5-06 安装态 .so 名称/大小/哈希不同",
    "C-049": "L5-07 softvideo 安装态 .so 不匹配 cert",
    "C-050": "L5-09 clouddisk 安装态 .so 不匹配 cert",
    "C-051": "L5-10 record 安装态 .so 改名增大",
    "C-052": "L5-11 parentcontrol 安装态 .so 改名增大",
    "C-053": "L5-12 studygroup 安装态 .so 改名",
    "C-054": "L5-13 multidisciplinary 安装态 .so 全不同",
    "C-055": "L5-14 appkey/appSecret 硬编码候选",
    "C-056": "L5-15 dictation 安装态 .so 改名增大",
    "C-057": "L5-15 keyId 形态 atom 与 11 字符口令样串",
    "C-058": "L5-16 universal_scan 安装态 .so 改名",
    "C-059": "L5-16 明文 http corp 测试端点（zj181x:15937）",
    "C-060": "L5-17 entrance_exam_sprint 安装态 .so 改名",
    "C-061": "L5-18 ai_camera 安装态 .so 改名增大",
    "C-062": "L5-18 cut.js.bin 凭据三元组字面量",
    "C-063": "L5-19 预设/安装态/设备 cert 三方不一致",
    "C-064": "L5-19 JS 与 native 同值 dictpen_keyid/secretKey",
    "C-065": "L5-10 日志格式串明文打印 appkey/appSecret",
    "C-066": "L5-12 固定 db 路径 vs 实际 data 目录",
    "C-067": "L5-10 依赖图双口径（0 vs 1 边）",
    "C-068": "L5-12 size_kb du 口径 vs 文件字节",
    "C-069": "L5-18 points-service 直连 appid 不一致",
    "C-070": "L5-18 picturePath 模板路径过期",
    "C-071": "L5-20 hiecho 安装态 .so 改名放大",
    "C-072": "L5-20 libjsapi/libbusiness 凭据样字面量",
    "C-073": "L5-21 mathbook 安装态 .so 名称/大小/哈希全不同",
    "C-074": "L5-22 newtextbook 安装态 .so 改名（哈希未取）",
    "C-075": "L5-23 chinese_article 安装态 .so 改名放大",
    "C-076": "L5-23 JS 与 business 凭据样字面量",
    "C-077": "L5-25 youdao_openear 安装态 .so 改名放大",
    "C-078": "L5-25 OpenAPI 凭据样字面量",
    "C-079": "L5-27 2.8.11 差异与安装态 .so 改名",
    "C-080": "L5-28 textbook 安装态 .so 改名放大",
    "C-081": "L5-29 article 安装态 .so 改名增大",
    "C-082": "L5-29 appName 英语写作 vs 写作指导",
    "C-083": "L5-29 预设 .so 4 个凭据样字面量",
    "C-084": "L5-29 AiCamera 与 global camera 两套入口",
    "C-085": "L3-08 patch .dat 37 vs 35",
    "C-086": "L3-08 117 项分类补全（11 项非 .dat）",
    "C-087": "L5-32 listening 安装态 .so 名称/大小/md5 不同",
    "C-088": "L5-33 spell 安装态 .so 改名、DT_NEEDED 改写",
    "C-089": "L5-34 settings 2.8.11 安装态 .so 改名",
    "C-090": "L5-35 user_center 安装态 .so 放大",
    "C-091": "L5-36 verify 安装态 .so 改名放大",
    "C-092": "L5-37 仅 dump；18 机型 .so 不在盘",
    "C-093": "L5-38 history 安装态 .so 改名放大",
    "C-094": "L5-38 business_history 内嵌上传签名凭据字面量",
    "C-095": "L5-35 .so 2 条高熵字面量（用途未知）",
    "C-096": "L6-08 speechasr/poemrecite 配置 appKey/appSecret",
    "C-097": "L7-04 两条签名函数 secret 来源与位置未知",
    "C-098": "L7-04 ubus 接收主题 4 vs L4-07 文字 5",
    "C-099": "L5-22 api_paths 20 vs 19",
    "C-100": "L5-16 /ws/scanner 公开证据 0 命中",
    "C-101": "L5-09 api_paths 30 含 4 条本地串",
    "C-102": "/etc/hosts 本地覆盖（项目期 MITM 来源未定位）",
    "C-103": "L7-03 明文 http/corp 域名与 USE_* 开关语义",
}

CLASS = {}
def add(cids, severity, theme, recs, routing, timing, note=""):
    for c in cids.split():
        if c in CLASS:
            raise SystemExit("duplicate class for " + c)
        CLASS[c] = dict(severity=severity, theme=theme, recs=recs,
                        routing=routing, timing=timing, note=note)

# 高（10）：凭据/签名材料硬编码候选
add("C-055 C-057 C-062 C-064 C-072 C-076 C-078 C-083 C-094 C-096",
    "高", "cred", "V-01", "vendor", "立即私报(0-7d)", "凭据候选：立即私报并评估轮换")
# 中（4）：签名材料/日志泄露
add("C-008 C-095", "中", "cred", "V-01", "vendor", "协调披露(≤90d)", "凭据/签名面待验证")
add("C-065", "中", "cred", "V-01;V-09", "vendor", "协调披露(≤90d)", "日志明文泄露风险")
add("C-097", "中", "cred", "V-01;V-03", "vendor", "协调披露(≤90d)", "签名 secret 来源待证")
# 中（32）：安装态完整性（cert 对账）
add("C-004 C-044 C-045 C-046 C-047 C-048 C-049 C-050 C-051 C-052 C-053 C-054 "
    "C-056 C-058 C-060 C-061 C-063 C-071 C-073 C-074 C-075 C-077 C-079 C-080 C-081 "
    "C-087 C-088 C-089 C-090 C-091 C-092 C-093",
    "中", "integrity", "V-02;V-08", "vendor", "协调披露(≤90d)", "安装态与 cert 不一致家族")
# 中（1）：OTA/恢复
add("C-021", "中", "ota", "V-03", "vendor", "协调披露(≤90d)", "旧 recovery 用户态")
# 中（1）：本地权限/安全相关工具错
add("C-018", "中", "localperm", "V-04", "vendor", "协调披露(≤90d)", "SUID 清单失真；setuid busybox 为真")
# 中（2）：网络/测试开关
add("C-059 C-103", "中", "network", "V-06", "vendor", "协调披露(≤90d)", "测试/corp 明文端点与开关语义")
# 低（13）
add("C-010 C-019 C-024 C-100", "低", "scope", "", "doc", "内部处理(不披露)", "证据/文档口径")
add("C-020", "低", "ota", "V-03;V-08", "vendor", "协调披露(低优先,≤90d)", "OTA 空间检查旧路径")
add("C-023", "低", "localperm", "V-05", "doc", "内部处理(不披露)", "ADB 方法归属勘误")
add("C-026 C-039 C-040 C-069 C-084", "低", "scope", "", "observe", "仅观察(不披露)", "行为/运行观察")
add("C-029", "低", "network", "V-07", "vendor", "协调披露(低优先,≤90d)", "信任库来源差异")
add("C-102", "低", "network", "V-07", "exclude_project", "不披露(项目期注入)", "运行态 hosts 覆盖为项目期改动")
# 信息（40）：口径/术语/勘误/过期
add("C-001 C-002 C-003 C-005 C-006 C-007 C-009 C-011 C-012 C-013 C-014 C-015 C-016 C-017 "
    "C-022 C-025 C-027 C-028 C-030 C-031 C-032 C-033 C-034 C-035 C-036 C-037 C-038 C-041 "
    "C-042 C-043 C-066 C-067 C-068 C-070 C-082 C-085 C-086 C-098 C-099 C-101",
    "信息", "info", "", "doc", "内部勘误(不披露)", "口径/术语/勘误/过期")

RECOMMENDATIONS = [
    dict(id="V-01", side="厂商", title="凭据去硬编码与全量轮换",
         actions="将台账中凭据候选视为已暴露，服务端确认有效性并轮换；撤销共享长期 appKey/appSecret/secretKey，改设备唯一短期令牌；日志/配置脱敏；移除 adbd_auth.sh 共享口令哈希",
         acceptance="重放旧包不再获得有效会话；静态扫描凭据候选清零；日志样本零密钥", refs="C-055 C-057 C-062 C-064 C-065 C-072 C-076 C-078 C-083 C-094 C-095 C-096 C-097 C-008"),
    dict(id="V-02", side="厂商", title="AMR 安装签名与清单强化",
         actions="manifest+cert 加签（Ed25519 或 RSA-PSS/SHA-256），verifyAmrContent 强制验签并覆盖全部成员；cert 改 SHA-256 并绑定签名；确认 pubkey.pem 用途；失败即拒装并告警",
         acceptance="篡改任一成员/清单/证书或未签名包被拒装；测试样本 100% 拒绝", refs="C-004 C-044 C-045 C-046 C-047 C-048 C-049 C-050 C-051 C-052 C-053 C-054 C-056 C-058 C-060 C-061 C-063 C-071 C-073 C-074 C-075 C-077 C-079 C-080 C-081 C-087 C-088 C-089 C-090 C-091 C-092 C-093"),
    dict(id="V-03", side="厂商", title="OTA 与引导链验签及回滚防护",
         actions="下载与安装前强制 OTA 包签名校验（不得只做 MD5）；启用 FIT/AVB 强制验签与防回滚；recovery 与主系统同基线；修正 OTA 空间检查路径；通道仅 HTTPS",
         acceptance="注入篡改包/旧版本被拒；回滚尝试有日志；recovery 版本对齐", refs="C-021 C-020 C-097 C-008"),
    dict(id="V-04", side="厂商", title="最小权限与本地攻击面收敛",
         actions="取消不必要的 SUID（含 busybox 或配置白名单）；服务以专用非 root uid 运行并清空 capabilities；socket 收为 0660/0600；/dev/shm 设 1777+noexec,nosuid,nodev；可写分区挂 nosuid,nodev",
         acceptance="SUID 面降到最小集；uid0 常驻进程显著减少；越权连接 socket 失败", refs="C-018"),
    dict(id="V-05", side="厂商", title="调试口/工厂模式/ADB 门禁",
         actions="量产固件编译期关闭 miniapp-dbg.socket、rockchip-test、core 开关与工厂钩子；ADB 默认关且移除隐藏手势；必要时仅物理按键+临时窗口+硬件授权公钥；禁用网络 adb；移除共享口令校验脚本",
         acceptance="量产机隐藏手势无效、adb 端口无监听、miniapp-dbg.socket 不存在；调试键改动被拒", refs="C-023"),
    dict(id="V-06", side="厂商", title="环境开关与测试/明文端点收口",
         actions="getenv 严格解析为 1 才启用；feature 名白名单；移除或签名门禁 JS setEnvValue/debugmodeMixin；量产包剔除明文 http/corp 测试 URL；生产接口仅 HTTPS 并去掉 isCheckSign=false 与 URL 明文 sn；证书固定",
         acceptance="量产包测试/corp 主机扫描 0 命中；开关值 0 不启用测试；生产请求全 TLS", refs="C-059 C-103 C-008"),
    dict(id="V-07", side="厂商", title="可写分区不承载信任文件",
         actions="避免 /etc/hosts、CA 包、input-event-daemon.conf 等由可写分区 bind 覆盖；如必须，先校验完整性/签名；/userdata/cfg 与 /userdisk 配置白名单",
         acceptance="重启后信任文件来自只读根或签名校验通过；篡改被拒", refs="C-029 C-102"),
    dict(id="V-08", side="厂商", title="安装态一致性与可审计性",
         actions="文档化安装期 .so 改名/重排规则；安装后生成与签名清单绑定的安装态 attestation；对 .so 做安装后哈希校验并告警；审计 jsapi_dump 来源与权限",
         acceptance="安装态 .so 与签名清单可对账；异常变更产生日志", refs="C-004 C-044 C-045 C-046 C-047 C-048 C-049 C-050 C-051 C-052 C-053 C-054 C-056 C-058 C-060 C-061 C-063 C-071 C-073 C-074 C-075 C-077 C-079 C-080 C-081 C-087 C-088 C-089 C-090 C-091 C-092 C-093 C-020"),
    dict(id="V-09", side="厂商", title="日志与敏感数据保护",
         actions="日志脱敏过滤器（key/secret/sign/token/imei/sn）；关闭签名源串与密钥调试打印；license/loginCookie 等 0600 并加密存储；生产默认禁止 core dump",
         acceptance="日志样本不含密钥；敏感配置文件权限 0600；core 默认关闭", refs="C-065 C-094 C-096"),
    dict(id="U-01", side="用户", title="只装官方来源",
         actions="仅升级官方固件与官方商店应用；不安装来源不明 .amr；不 root/解锁", acceptance="无法直接验证；降低恶意包暴露面", refs=""),
    dict(id="U-02", side="用户", title="关闭调试与物理管控",
         actions="不使用 ADB/调试/工程模式与隐藏手势；不连接不可信 USB 主机；不外借设备", acceptance="降低物理接触触发的调试面", refs=""),
    dict(id="U-03", side="用户", title="网络侧防护",
         actions="使用受信 Wi-Fi/路由并开启访客网络隔离；避免公共 Wi-Fi；关注厂商公告并尽快升级", acceptance="降低明文/内网端点的网络暴露", refs=""),
    dict(id="U-04", side="用户", title="账号与凭据卫生",
         actions="设备账号不与高价值账号共用密码；发现异常登录/扣费/数据变化及时改密与解绑；不向他人发送 SN/日志/二维码", acceptance="降低凭据复用与社交工程风险", refs=""),
    dict(id="U-05", side="用户", title="丢失/转手处置",
         actions="及时解绑账号、远程擦除（如支持）、恢复出厂；必要时改密", acceptance="降低设备丢失后的数据暴露", refs=""),
    dict(id="U-06", side="用户", title="研究者/测评者负责任测试与披露（防御性建议）",
         actions="隔离实验网络与账号；不复制、不发布密钥与利用细节；按协调披露流程；测试结束恢复设备并清除项目期注入", acceptance="证据可审计且不扩散风险", refs=""),
    dict(id="D-01", side="披露", title="T0 私报（0-7 天）",
         actions="经厂商安全响应渠道私报：脱敏摘要、影响面、C 编号与相对路径证据；不附密钥原值/SN/完整利用步骤；请求确认与轮换", acceptance="获得回执与联系人", refs=""),
    dict(id="D-02", side="披露", title="T1 确认与应急（7-30 天）",
         actions="高危凭据立即轮换；约定沟通渠道与修复计划；提供临时用户缓解口径", acceptance="厂商确认或书面反馈；轮换完成回执", refs=""),
    dict(id="D-03", side="披露", title="T2 结构整改窗口（30-90 天）",
         actions="完成签名/权限/调试面修复；可申请一次延期（≤30 天）并说明理由", acceptance="修复版本可验证", refs=""),
    dict(id="D-04", side="披露", title="T3 公开与公告（90 天或修复后）",
         actions="公开防御性摘要：影响版本、修复版本、用户缓解；不含密钥/SN/固件/内网主机/利用步骤；同步编号与致谢", acceptance="公告经脱敏复核", refs=""),
    dict(id="D-05", side="披露", title="T4 复测与关闭（修复后 30 天内）",
         actions="复测关键项：凭据候选清零、测试开关不可达、篡改包被拒、调试口关闭；更新台账状态由整合编辑裁定", acceptance="关键项复测通过；台账闭环", refs=""),
]

REC_IDS = {r["id"] for r in RECOMMENDATIONS}


def parse_conflicts(path):
    rows = []
    with open(path, encoding="utf-8") as f:
        for lineno, line in enumerate(f, 1):
            if not line.startswith("| C-"):
                continue
            cols = [c.strip() for c in line.strip().strip("|").split("|")]
            if len(cols) < 8:
                raise SystemExit("bad row at line %d" % lineno)
            cid = cols[0]
            buckets = sorted(set(re.findall(r"(?:L[0-7]|X)-[0-9]{2}", line)))
            ev_b = re.findall(r"(?:L[0-7]|X)-[0-9]{2}", cols[4])
            rows.append(dict(cid=cid, type=cols[1], status=cols[6], owner=cols[5],
                             buckets=buckets, primary_bucket=(ev_b[0] if ev_b else (buckets[0] if buckets else "")),
                             line=lineno))
    return rows


def main():
    if not os.path.isfile(CONFLICTS):
        raise SystemExit("conflicts.md not found relative to repo root")
    rows = parse_conflicts(CONFLICTS)
    got = {r["cid"] for r in rows}
    if len(rows) != len(got):
        raise SystemExit("duplicate cid in conflicts.md")
    if got != set(CLASS):
        raise SystemExit("classification mismatch: missing=%s extra=%s" % (
            sorted(got - set(CLASS)), sorted(set(CLASS) - got)))
    if got != set(LABELS):
        raise SystemExit("label mismatch: missing=%s extra=%s" % (
            sorted(got - set(LABELS)), sorted(set(LABELS) - got)))

    out_rows = []
    for r in rows:
        c = CLASS[r["cid"]]
        for rec in [x for x in c["recs"].split(";") if x]:
            if rec not in REC_IDS:
                raise SystemExit("unknown recommendation %s for %s" % (rec, r["cid"]))
        out_rows.append(dict(
            cid=r["cid"], type=r["type"], conflicts_status=r["status"],
            severity=c["severity"], theme=c["theme"],
            theme_label=THEME_LABELS[c["theme"]], buckets=";".join(r["buckets"]),
            primary_bucket=r["primary_bucket"],
            recommendations=c["recs"], routing=c["routing"], disclosure_timing=c["timing"],
            label=LABELS[r["cid"]], note=c["note"], source_row=r["line"]))
    out_rows.sort(key=lambda x: (SEV_ORDER.index(x["severity"]), x["cid"]))

    # TSV
    tsv_path = os.path.join(OUT_DIR, "disclosure_ledger.tsv")
    cols = ["cid", "severity", "theme", "theme_label", "type", "conflicts_status",
            "primary_bucket", "buckets", "recommendations", "routing", "disclosure_timing", "label", "note"]
    with open(tsv_path, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, delimiter="\t", lineterminator="\n")
        w.writerow(cols)
        for r in out_rows:
            w.writerow([r[c] for c in cols])

    # recommendations TSV
    rec_path = os.path.join(OUT_DIR, "recommendations.tsv")
    with open(rec_path, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, delimiter="\t", lineterminator="\n")
        w.writerow(["id", "side", "title", "actions", "acceptance", "refs"])
        for rec in RECOMMENDATIONS:
            w.writerow([rec["id"], rec["side"], rec["title"], rec["actions"],
                        rec["acceptance"], rec["refs"]])

    # summary
    by_sev = {s: 0 for s in SEV_ORDER}
    by_theme = {}
    by_sev_theme = {}
    by_routing = {}
    by_timing = {}
    rec_counts = {}
    high_buckets = set()
    high_primary = set()
    for r in out_rows:
        by_sev[r["severity"]] += 1
        by_theme[r["theme"]] = by_theme.get(r["theme"], 0) + 1
        key = r["severity"] + "|" + r["theme"]
        by_sev_theme[key] = by_sev_theme.get(key, 0) + 1
        by_routing[r["routing"]] = by_routing.get(r["routing"], 0) + 1
        by_timing[r["disclosure_timing"]] = by_timing.get(r["disclosure_timing"], 0) + 1
        for rec in [x for x in r["recommendations"].split(";") if x]:
            rec_counts[rec] = rec_counts.get(rec, 0) + 1
        if r["severity"] == "高":
            for b in r["buckets"].split(";"):
                if b:
                    high_buckets.add(b)
            if r["primary_bucket"]:
                high_primary.add(r["primary_bucket"])

    summary = dict(
        snapshot="SNAP-2026-12-15",
        source="conflicts.md",
        total=len(out_rows),
        by_severity=by_sev,
        by_theme={k: by_theme[k] for k in THEME_LABELS if k in by_theme},
        theme_labels=THEME_LABELS,
        by_severity_theme=by_sev_theme,
        by_routing=by_routing,
        by_timing=by_timing,
        recommendation_row_counts={k: rec_counts[k] for k in sorted(rec_counts)},
        high_related_buckets=sorted(high_buckets),
        high_primary_buckets=sorted(high_primary),
        high_primary_bucket_count=len(high_primary),
        recommendation_counts=dict(
            vendor=sum(1 for r in RECOMMENDATIONS if r["side"] == "厂商"),
            user=sum(1 for r in RECOMMENDATIONS if r["side"] == "用户"),
            disclosure=sum(1 for r in RECOMMENDATIONS if r["side"] == "披露")),
        ledger_rows=out_rows,
    )
    json_path = os.path.join(OUT_DIR, "disclosure_ledger.json")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=1)
        f.write("\n")

    print("conflicts=%d" % len(out_rows))
    print("by_severity=%s" % json.dumps(by_sev, ensure_ascii=False))
    print("by_theme=%s" % json.dumps(summary["by_theme"], ensure_ascii=False))
    print("high_primary_buckets(%d)=%s" % (len(high_primary), ",".join(sorted(high_primary))))
    print("high_related_buckets(%d)=%s" % (len(high_buckets), ",".join(sorted(high_buckets))))
    print("recommendations=%d (vendor=%d user=%d disclosure=%d)" % (
        len(RECOMMENDATIONS), summary["recommendation_counts"]["vendor"],
        summary["recommendation_counts"]["user"], summary["recommendation_counts"]["disclosure"]))
    print("rec_row_counts=%s" % json.dumps(summary["recommendation_row_counts"], ensure_ascii=False, sort_keys=True))
    print("wrote=%s,%s,%s" % (os.path.basename(tsv_path), os.path.basename(json_path), os.path.basename(rec_path)))


if __name__ == "__main__":
    main()
