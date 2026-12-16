
# -*- coding: utf-8 -*-
"""gen_mindmap.py - build the whole-system mind map (bottom -> top) from docs/ + ledgers."""
import os, re, json, html

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOCS = os.path.join(ROOT, "docs")
CROSS = os.path.join(DOCS, "cross")

LAYERS = [
 ("L0", "L0 硬件与 SoC", "物理与芯片底层：SoC/总线、存储、电源、显示触摸、音频、摄像头、无线、外设、设备树"),
 ("L1", "L1 引导与内核", "上电到 Linux：U-Boot FIT / A-B / recovery / 内核 / cmdline / 根文件系统 / 日志"),
 ("L2", "L2 系统运行", "init 体系 / guardian 守护 / run* 壳 / 启动时序 / 权限与身份 / 工厂模式"),
 ("L3", "L3 系统库", "libfalcon / libquickjs / 平台层 / 引擎库 / 图像 / 音频 / 网络 / 检索 / usr-lib"),
 ("L4", "L4 运行时与 API", "JSAPI core+secondary / falcon API/事件/样式 / jq 模块 / 页面栈 / amr 契约 / IPC"),
 ("L5", "L5 应用", "通用框架 + 37 个原厂小程序（L5-26 小P控制台 已按用户裁定剔除）"),
 ("L6", "L6 模型与数据", "OCR / ASR / TTS / NMT / LLM / vhuman / localdict / configs 与推理调用链"),
 ("L7", "L7 云端与协议", "域名端点 / 签名栈 / 生产测试开关 / 协议细节 / 上报与埋点"),
 ("L8", "L8 安全", "权限模型 / 命令执行通道 / 凭据硬编码 / 攻击面矩阵 / 披露建议"),
 ("X", "X 横切", "用户数据与持久化 / OTA / 资源与本地化 / 构建与溯源 / 外设固件 / init 外自动化"),
]

def parse_fm(t):
    fm = {}
    if not t.startswith("---"): return fm
    lines = t.splitlines()
    i = 1
    while i < len(lines) and lines[i].strip() != "---":
        m = re.match(r'^([A-Za-z_]+):\s*(.*)$', lines[i])
        if m:
            v = m.group(2).strip()
            if v.startswith('"') and v.endswith('"') and len(v) >= 2: v = v[1:-1]
            fm[m.group(1)] = v
        i += 1
    return fm

def strip_md(s):
    s = re.sub(r'\*\*|__', '', s)
    s = s.replace(chr(96), '')
    s = re.sub(r'\[([^\]]+)\]\([^)]+\)', r'\1', s)
    s = re.sub(r'\s+', ' ', s).strip()
    return s

def cut(s, n=150):
    s = strip_md(s)
    return s if len(s) <= n else s[:n-1].rstrip() + "…"

def first_summary(t, limit=3):
    lines = t.splitlines()
    start = 0
    for i, l in enumerate(lines[:40]):
        if l.strip() == "---" and i > 0: start = i + 1; break
    hs = [i for i in range(start, len(lines)) if lines[i].startswith("## ")]
    pick = None
    for i in hs:
        if re.match(r'^##\s*0[\.、\s]', lines[i]): pick = i; break
    if pick is None:
        for i in hs[:6]:
            h = lines[i].lower()
            if any(k in h for k in ["结论", "速览", "摘要", "一句话", "tldr", "总览"]):
                pick = i; break
    if pick is None:
        pick = hs[0] if hs else start
    out = []
    j = pick + 1
    while j < len(lines) and len(out) < limit:
        l = lines[j].strip()
        if l.startswith("## "): break
        if l.startswith("- ") and len(l) > 12:
            s = l[2:].strip()
            if s and not s.startswith("|"): out.append(cut(s, 165))
        j += 1
    if not out:
        for l in lines[start:]:
            s0 = l.strip()
            if s0.startswith('- ') and len(s0) > 24:
                out.append(cut(s0[2:].strip(), 165))
                if len(out) >= limit: break
    return out

def main():
    buckets = []
    for f in sorted(os.listdir(DOCS)):
        if not f.endswith(".md"): continue
        t = open(os.path.join(DOCS, f), encoding="utf-8").read()
        fm = parse_fm(t)
        bid = fm.get("id", "")
        if not bid: continue
        buckets.append({"id": bid, "title": fm.get("title", bid), "rubric": fm.get("rubric", ""), "doc": "docs/" + f, "lines": first_summary(t)})
    def key(b):
        m = re.match(r'([A-Za-z]+)(\d+)-(\d+)', b["id"])
        return (m.group(1), int(m.group(2)), int(m.group(3))) if m else (b["id"], 0, 0)
    buckets.sort(key=key)

    chapters = []
    if os.path.isdir(CROSS):
        for f in sorted(os.listdir(CROSS)):
            if not f.endswith(".md"): continue
            t = open(os.path.join(CROSS, f), encoding="utf-8").read()
            fm = parse_fm(t)
            chapters.append({"id": (fm.get("id", f.split("-")[0]) + " " + fm.get("title", "")).strip(), "title": fm.get("title", f), "doc": "docs/cross/" + f, "lines": first_summary(t)})

    stats = {"buckets": len(buckets), "chapters": len(chapters)}
    try:
        nb = json.load(open(os.path.join(ROOT, "numbers.json"), encoding="utf-8"))["numbers"]; stats["numbers"] = len(nb)
    except Exception: stats["numbers"] = 0
    try:
        stats["conflicts"] = sum(1 for l in open(os.path.join(ROOT, "conflicts.md"), encoding="utf-8") if l.startswith("| C-"))
    except Exception: stats["conflicts"] = 0
    try:
        g = [l for l in open(os.path.join(ROOT, "glossary.md"), encoding="utf-8") if l.startswith("| ") and not l.startswith("|---") and "术语" not in l.split("|")[1]]
        stats["glossary"] = len(g)
    except Exception: stats["glossary"] = 0
    try:
        stats["evidence"] = json.load(open(os.path.join(ROOT, "evidence_index.json"), encoding="utf-8")).get("count", 0)
    except Exception: stats["evidence"] = 0

    kids = []
    for prefix, label, note in LAYERS:
        mem = [b for b in buckets if b["id"].split("-")[0] == prefix]
        if not mem: continue
        kids.append({"id": prefix, "label": label + "（" + str(len(mem)) + " 桶）", "note": note, "children": [
            {"id": b["id"], "label": b["id"] + " " + b["title"], "rubric": b["rubric"], "doc": b["doc"], "lines": b["lines"]} for b in mem]})
    if chapters:
        kids.append({"id": "C", "label": "跨层综合章（" + str(len(chapters)) + " 篇）", "note": "端到端横切叙事：把各层串成一条链", "children": [
            {"id": "C" + str(i+1), "label": c["id"], "doc": c["doc"], "lines": c["lines"]} for i, c in enumerate(chapters)]})

    data = {"meta": {"title": "词典笔全系统解剖 · 超大整体思维导图（底层 → 顶层）",
                     "subtitle": "X7 · Rockchip RK3562 · 4×Cortex-A53 · 固件 2.8.11 · 快照 SNAP-2026-12-15",
                     "generated": "2026-12-16", "by": "tools/gen_mindmap.py", "stats": stats},
            "root": {"id": "root", "label": "词典笔全系统解剖", "note": "从 SoC 到云端：100 张部件卡 + 7 篇跨层章的全景图（每卡取结论段前 3 条要点：优先 §0，无 §0 取结论/摘要/总览段，再退化为正文前 3 条）", "children": kids}}
    os.makedirs(os.path.join(ROOT, "report"), exist_ok=True)
    json.dump(data, open(os.path.join(ROOT, "report", "mindmap-data.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    md = []
    md.append("# " + data["meta"]["title"])
    md.append("")
    md.append("> " + data["meta"]["subtitle"])
    md.append("> 生成：tools/gen_mindmap.py · " + data["meta"]["generated"] + " · 桶 " + str(stats["buckets"]) + " · 章 " + str(stats["chapters"]) + " · 数字 " + str(stats["numbers"]) + " · 冲突 " + str(stats["conflicts"]) + " · 术语 " + str(stats["glossary"]) + " · 证据条目 " + str(stats["evidence"]))
    md.append("")
    md.append("怎么读：自下而上（L0 硬件 → L8 安全 → X 横切 → 跨层章）。每个桶节点下是该卡结论段的前 3 条（优先 §0；已截断）；回原看 docs/<桶>.md。可直接拖进 markmap 渲染。")
    md.append("")
    md.append("## 总览 · 数字底座")
    md.append("")
    md.append("- 部件卡 **" + str(stats["buckets"]) + "** 张（100 桶，depth 全 II）+ 跨层章 **" + str(stats["chapters"]) + "** 篇")
    md.append("- 数字台账 **" + str(stats["numbers"]) + "** 键 · 冲突台账 **" + str(stats["conflicts"]) + "** 条 · 术语 **" + str(stats["glossary"]) + "** 条 · 证据条目 **" + str(stats["evidence"]) + "**")
    md.append("- 快照 SNAP-2026-12-15；设备 X7（RK3562 / 4×A53 / 992 MB / 固件 2.8.11）")
    md.append("")
    for layer in kids:
        md.append("- **" + layer["label"] + "** — " + layer["note"])
        for b in layer["children"]:
            md.append("  - **" + b["label"] + "**" + ((" · rubric " + b["rubric"]) if b.get("rubric") else ""))
            for ln in b.get("lines", []):
                md.append("    - " + ln)
    open(os.path.join(ROOT, "MINDMAP.md"), "w", encoding="utf-8").write(chr(10).join(md) + chr(10))

    payload = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    css = "*{box-sizing:border-box}body{margin:0;font-family:-apple-system,'Segoe UI','Microsoft YaHei',sans-serif;background:#0e1726;color:#e6edf7}header{padding:18px 22px 10px;border-bottom:1px solid #24344d;position:sticky;top:0;background:#0e1726;z-index:5}h1{margin:0 0 4px;font-size:20px}.sub{color:#8fa6c4;font-size:12px}.bar{display:flex;gap:8px;align-items:center;margin-top:10px;flex-wrap:wrap}input#q{flex:1;min-width:180px;padding:7px 10px;border-radius:7px;border:1px solid #2e4463;background:#131f32;color:#e6edf7;font-size:13px}button{padding:6px 11px;border-radius:7px;border:1px solid #2e4463;background:#16243a;color:#cfe0f5;cursor:pointer;font-size:12px}button:hover{background:#1d3150}.stat{color:#8fa6c4;font-size:12px;margin-left:auto}#tree{padding:14px 18px 80px;font-size:13px}.node{margin:2px 0}.row{display:flex;gap:6px;align-items:baseline;padding:3px 4px;border-radius:6px}.row:hover{background:#15253c}.tg{width:16px;display:inline-block;color:#7d93b2;cursor:pointer;user-select:none;flex:none}.lbl{font-weight:600}.note{color:#8fa6c4;font-weight:400;font-size:12px;margin-left:6px}.kids{margin-left:16px;border-left:1px solid #22344e;padding-left:8px}.collapsed>.kids{display:none}.lay>.row .lbl{font-size:14px;color:#7dd3fc}.lay[data-l='L0']>.row .lbl{color:#fca5a5}.lay[data-l='L1']>.row .lbl{color:#fdba74}.lay[data-l='L2']>.row .lbl{color:#fde68a}.lay[data-l='L3']>.row .lbl{color:#86efac}.lay[data-l='L4']>.row .lbl{color:#5eead4}.lay[data-l='L5']>.row .lbl{color:#93c5fd}.lay[data-l='L6']>.row .lbl{color:#c4b5fd}.lay[data-l='L7']>.row .lbl{color:#f0abfc}.lay[data-l='L8']>.row .lbl{color:#fda4af}.lay[data-l='X']>.row .lbl{color:#fcd34d}.lay[data-l='C']>.row .lbl{color:#e2e8f0}.leaf>.row .lbl{font-weight:500;color:#dbe7f7}.bullet{color:#9fb3cd;margin:1px 0 1px 26px;font-size:12px;line-height:1.5}.tag{font-size:10px;color:#7d93b2;border:1px solid #2e4463;border-radius:4px;padding:0 4px;margin-left:6px}.hidden{display:none}footer{position:fixed;bottom:0;left:0;right:0;padding:6px 18px;background:#0b1320;border-top:1px solid #22344e;color:#7d93b2;font-size:11px}"
    js = """
(function(){
var DATA=__DATA__;
var tree=document.getElementById('tree');
function mk(node, depth){
  var d=document.createElement('div'); d.className='node '+(node.children?'branch':'leaf');
  d._node=node;
  var row=document.createElement('div'); row.className='row';
  var tg=document.createElement('span'); tg.className='tg'; tg.textContent=node.children?'▾':'·';
  var lb=document.createElement('span'); lb.className='lbl'; lb.textContent=node.label;
  row.appendChild(tg); row.appendChild(lb);
  if(node.rubric){var t=document.createElement('span'); t.className='tag'; t.textContent='rubric '+node.rubric; row.appendChild(t);}
  if(node.note){var nt=document.createElement('span'); nt.className='note'; nt.textContent=node.note; row.appendChild(nt);}
  d.appendChild(row);
  if(node.children){
    var kd=document.createElement('div'); kd.className='kids';
    for(var i=0;i<node.children.length;i++){ kd.appendChild(mk(node.children[i], depth+1)); }
    d.appendChild(kd);
    tg.addEventListener('click', function(ev){ ev.stopPropagation(); d.classList.toggle('collapsed'); tg.textContent=d.classList.contains('collapsed')?'▸':'▾'; });
    if(depth>=2){ d.classList.add('collapsed'); tg.textContent='▸'; }
  }
  if(node.lines){ for(var j=0;j<node.lines.length;j++){ var b=document.createElement('div'); b.className='bullet'; b.textContent='• '+node.lines[j]; d.appendChild(b); } }
  return d;
}
var rootEl=mk(DATA.root,0); rootEl.classList.add('lay'); rootEl.setAttribute('data-l','root'); tree.appendChild(rootEl);
var layers=rootEl.querySelector('.kids').children;
for(var i=0;i<layers.length;i++){ var el=layers[i]; el.classList.add('lay'); el.setAttribute('data-l', el._node.id); }
document.getElementById('all').onclick=function(){ var all=tree.querySelectorAll('.collapsed'); for(var i=0;i<all.length;i++) all[i].classList.remove('collapsed'); var ts=tree.querySelectorAll('.tg'); for(var k=0;k<ts.length;k++) if(ts[k].textContent==='▸') ts[k].textContent='▾'; };
function setAll(collapse){ var bs=tree.querySelectorAll('.branch'); for(var i=0;i<bs.length;i++){ if(i===0) continue; bs[i].classList.toggle('collapsed', collapse); var t=bs[i].querySelector(':scope > .row > .tg'); if(t) t.textContent=collapse?'▸':'▾'; } }
document.getElementById('none').onclick=function(){ setAll(true); };
document.getElementById('reset').onclick=function(){ setAll(false); setAll(true); var lay=tree.querySelectorAll('.lay'); for(var i=0;i<lay.length;i++){ if(i>0){ lay[i].classList.remove('collapsed'); var t=lay[i].querySelector(':scope > .row > .tg'); if(t) t.textContent='▾'; } } };
document.getElementById('q').addEventListener('input', function(){
  var q=this.value.trim().toLowerCase();
  var all=tree.querySelectorAll('.node'); var bl=tree.querySelectorAll('.bullet');
  for(var i=0;i<bl.length;i++){ bl[i].classList.toggle('hidden', !!q && bl[i].textContent.toLowerCase().indexOf(q)<0); }
  for(var i=all.length-1;i>=0;i--){ var n=all[i]; var hit=!q || n.textContent.toLowerCase().indexOf(q)>=0;
    n.classList.toggle('hidden', !hit);
    if(q && hit && n.classList.contains('collapsed')){ n.classList.remove('collapsed'); var t=n.querySelector(':scope > .row > .tg'); if(t) t.textContent='▾'; }
  }
});
})();
""".strip().replace("__DATA__", payload)
    H = []
    H.append("<!doctype html><html lang='zh-CN'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'>")
    H.append("<title>" + html.escape(data["meta"]["title"]) + "</title><style>" + css + "</style></head><body>")
    H.append("<header><h1>" + html.escape(data["meta"]["title"]) + "</h1>")
    H.append("<div class='sub'>" + html.escape(data["meta"]["subtitle"]) + " · 桶 " + str(stats["buckets"]) + " · 章 " + str(stats["chapters"]) + " · 数字 " + str(stats["numbers"]) + " · 冲突 " + str(stats["conflicts"]) + " · 证据 " + str(stats["evidence"]) + "</div>")
    H.append("<div class='bar'><input id='q' placeholder='搜索…（桶号 / 关键词，如 RK3562、签名、localdict）'><button id='all'>全部展开</button><button id='none'>全部折叠</button><button id='reset'>层展开</button><span class='stat'>离线自包含 · tools/gen_mindmap.py</span></div></header>")
    H.append("<div id='tree'></div><footer>《词典笔全系统解剖》· 自下而上 L0 → L8 → X → 跨层章 · 每桶节选结论段前 3 条 · 详见 docs/</footer>")
    H.append("<script>" + js + "</script></body></html>")
    open(os.path.join(ROOT, "MINDMAP.html"), "w", encoding="utf-8").write(chr(10).join(H))
    print("buckets", len(buckets), "chapters", len(chapters), "stats", stats)
    print("wrote report/mindmap-data.json, MINDMAP.md, MINDMAP.html")

if __name__ == "__main__":
    main()
