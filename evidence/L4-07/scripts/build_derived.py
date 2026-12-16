import json, os, re, hashlib
D = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
J = json.load(open(os.path.join(D, "02_static_ipc_elf.json"), encoding="utf-8"))
def W(name, text):
    open(os.path.join(D, name), "w", encoding="utf-8", newline="\n").write(text)
# 03b summary
L = []
L.append("L4-07 static summary (derived from 02_static_ipc_elf.json; rootfs_x on server)")
L.append("elf_scanned=%d elf_parse_errors=%d capstone=%s" % (J["elf_scanned"], J["elf_parse_errors"], J["capstone"]))
L.append("")
for f in J["files"]:
    if f.get("missing"): L.append("MISSING\t" + f["path"]); continue
    L.append("FILE\t%s\tsize=%d\tsha256=%s\tsoname=%s\tdefined=%d\tundef=%d" % (f["path"], f["size"], f["sha256"], f["soname"], f["defined_count"], f["undef_count"]))
    L.append("  needed: " + ",".join(f["needed"]))
    if f["path"].endswith("libfalcon.so"): L.append("  note: libfalcon defined list filtered to IPC-relevant symbols (total 18820)")
L.append("")
L.append("REVDEP counts (DT_NEEDED, 1068 ELF parsed on rootfs_x):")
for k, v in J["revdeps"].items(): L.append("  %s\t%d" % (k, v["count"]))
W("03b_static_summary.txt", "\n".join(L) + "\n")
# 04 exports
E = ["file\tname\ttype\tbind"]
for f in J["files"]:
    if f.get("missing"): continue
    for d in f.get("defined", []):
        E.append("%s\t%s\t%s\t%s" % (f["path"], d[0], d[1], d[2]))
W("04_exports_defined.tsv", "\n".join(E) + "\n")
# 05 undef
U = ["file\tname\tnote"]
for f in J["files"]:
    if f.get("missing"): continue
    note = "full" if f["undef_count"] <= 700 or f["path"].endswith("libfalcon.so") is False else "filtered(IPC)"
    if f["path"].endswith("libfalcon.so"): note = "filtered(IPC); total=%d" % f["undef_count"]
    for u in f.get("undef", []): U.append("%s\t%s\t%s" % (f["path"], u, note))
W("05_undefined_symbols.tsv", "\n".join(U) + "\n")
# 05b revdeps
R = ["target\tcount\tconsumer"]
for k, v in J["revdeps"].items():
    R.append("%s\t%d\t(count-row)" % (k, v["count"]))
    for c in v["consumers"]: R.append("%s\t%d\t%s" % (k, v["count"], c))
W("05b_revdeps.tsv", "\n".join(R) + "\n")
# 08 strings
S = []
for f in J["files"]:
    if f.get("missing"): continue
    S.append("## %s strings_ipc_total=%s shown=%d" % (f["path"], f.get("strings_ipc_total"), len(f.get("strings_ipc", []))))
    for s in f.get("strings_ipc", []): S.append("  " + s[:200])
W("08_strings_ipc.txt", "\n".join(S) + "\n")
# 11 signal decode
names={1:"SIGHUP",2:"SIGINT",3:"SIGQUIT",4:"SIGILL",5:"SIGTRAP",6:"SIGABRT",7:"SIGBUS",8:"SIGFPE",9:"SIGKILL",10:"SIGUSR1",11:"SIGSEGV",12:"SIGUSR2",13:"SIGPIPE",14:"SIGALRM",15:"SIGTERM",16:"SIGSTKFLT",17:"SIGCHLD",18:"SIGCONT",19:"SIGSTOP",20:"SIGTSTP",21:"SIGTTIN",22:"SIGTTOU",23:"SIGURG",24:"SIGXCPU",25:"SIGXFSZ",26:"SIGVTALRM",27:"SIGPROF",28:"SIGWINCH",29:"SIGIO",30:"SIGPWR",31:"SIGSYS"}
def dec(h):
    v=int(h,16); out=[]
    for i in range(64):
        if v>>i & 1:
            n=i+1; out.append(names.get(n, "SIGRT%d"%n))
    return ",".join(out) or "-"
lines=open(os.path.join(D,"01_live_probe.txt"),encoding="utf-8").read().splitlines()
out=["L4-07 live signal mask decode (from 01_live_probe.txt; 2026-12-16 04:33 CST)","format: PID comm | SigIgn | SigCgt | SigBlk"]
cur=None; buf={}
def flush():
    if cur: out.append(cur + " | Ign=" + dec(buf.get("SigIgn","0")) + " | Cgt=" + dec(buf.get("SigCgt","0")) + " | Blk=" + dec(buf.get("SigBlk","0")))
for ln in lines:
    if ln.startswith("--- PID "):
        flush(); cur=ln[4:]; buf={}
    elif cur and ln.startswith(("SigIgn:","SigCgt:","SigBlk:")):
        k,val=ln.split(":",1); buf[k]=val.split()[0]
flush()
out.append("")
out.append("note: SigIgn for guardian_run (INT,QUIT,PIPE) is inherited from the rcS/init parent; static L2-02 shows guardian_run installs only SIGPIPE ignore.")
W("11_signal_decode.txt", "\n".join(out) + "\n")
print("derived files written")
for n in ["03b_static_summary.txt","04_exports_defined.tsv","05_undefined_symbols.tsv","05b_revdeps.tsv","08_strings_ipc.txt","11_signal_decode.txt"]:
    p=os.path.join(D,n); print(n, os.path.getsize(p))