#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build L4-04 derived tables from the binary evidence files.

Usage: python build_tables.py <outdir>
Inputs (in outdir): jq_registry_chain.json, jq_registration_events.json, jq_symbols.tsv
Outputs: jq_modules.tsv, jq_members.tsv, jq_security_boundaries.tsv, jq_verify_report.json
"""
import sys, os, json, csv, hashlib

OUT = sys.argv[1]
chain = json.load(open(os.path.join(OUT, "jq_registry_chain.json"), encoding="utf-8"))
events = json.load(open(os.path.join(OUT, "jq_registration_events.json"), encoding="utf-8"))
syms = {}
jq_sym_count = 0
with open(os.path.join(OUT, "jq_symbols.tsv"), encoding="utf-8") as f:
    for row in csv.DictReader(f, delimiter="\t"):
        syms.setdefault(row["demangled"].split("(...)")[0], []).append(row)
        if row["mangled"].startswith("_ZN2jq") or row["mangled"].startswith("_ZNK2jq"):
            jq_sym_count += 1

CHAIN = {r["module"]: r for r in chain}

def A(sym):
    for r in syms.get(sym, []):
        return r["addr"]
    return None

# (module, export shape, [(js_path, kind, registration, cpp_symbol, note)])
MODS = [
 ("fs", "instance(FileModule)", [
   ("fs.readdir","method/async","SetPromise","jq::JSFsModule::readdir","options.withFileTypes -> Dirent[]"),
   ("fs.stat","method/async","SetPromise","jq::JSFsModule::stat","stat64 字段 dev/mode/nlink/ino/uid/gid/size/rdev/blocks/blksize/atimeMs/mtimeMs/ctimeMs/birthtimeMs"),
   ("fs.exists","method/async","SetPromise","jq::JSFsModule::exists","bool"),
   ("fs.readFile","method/async","SetPromise","jq::JSFsModule::readFile","返回字符串"),
   ("fs.mkdir","method/async","SetPromise","jq::JSFsModule::mkdir","递归 mkdirs；不走 Sandbox::changePath"),
   ("fs.rm","method/async","SetPromise","jq::JSFsModule::rm","目录递归删除/文件删除；不走 Sandbox::changePath"),
   ("fs.statfs","method/async","SetPromise","jq::JSFsModule::statfs","statvfs64；不走 Sandbox::changePath"),
   ("Dirent.name","accessor","SetAccessor","jq::JSDirent::nameGetter","readdir({withFileTypes:true}) 返回对象；L3-01 未计"),
   ("Dirent.isBlockDevice","method/sync","Set(int,fn)","jq::JSDirent::isBlockDevice",""),
   ("Dirent.isCharacterDevice","method/sync","Set(int,fn)","jq::JSDirent::isCharacterDevice",""),
   ("Dirent.isDirectory","method/sync","Set(int,fn)","jq::JSDirent::isDirectory",""),
   ("Dirent.isFIFO","method/sync","Set(int,fn)","jq::JSDirent::isFIFO",""),
   ("Dirent.isFile","method/sync","Set(int,fn)","jq::JSDirent::isFile",""),
   ("Dirent.isSocket","method/sync","Set(int,fn)","jq::JSDirent::isSocket",""),
   ("Dirent.isSymbolicLink","method/sync","Set(int,fn)","jq::JSDirent::isSymbolicLink",""),
 ]),
 ("path", "instance(PathModule)", [
   ("path.join","method/sync","Set(int,fn)","jq::JSPathModule::join","pathjoin(vector<string>)，纯字符串拼接"),
 ]),
 ("zip", "object{ZipFile, ZIP_*}", [
   ("zip.ZipFile","class/ctor","Set(const char*,tpl)","jq::JSZipFile::OnCtor","构造函数入参=zip 文件路径"),
   ("ZipFile.extractall","method/async","SetPromise","jq::JSZipFile::extractall","目标目录经 Sandbox::changePath；zip 包路径不沙箱"),
   ("zip.ZIP_STORED","const","Set(int,int)","-","常量，L3-01 未计"),
   ("zip.ZIP_DEFLATED","const","Set(int,int)","-","常量，L3-01 未计"),
   ("zip.ZIP_BZIP2","const","Set(int,int)","-","常量，L3-01 未计"),
   ("zip.ZIP_LZMA","const","Set(int,int)","-","常量，L3-01 未计"),
 ]),
 ("sqlite3", "object{Database}", [
   ("sqlite3.Database","class/ctor","Set(const char*,tpl)","jq::JSDatabase::OnCtor","模块对象属性"),
   ("Database.open","method/async","SetPromise","jq::JSDatabase::open",":memory: 或 Sandbox::changePath + ensureFileDir 后 sqlite3_open"),
   ("Database.close","method/async","SetPromise","jq::JSDatabase::close",""),
   ("Database.exec","method/async","SetPromise","jq::JSDatabase::exec","sqlite3_exec，支持多语句"),
   ("Database.prepare","method/async","SetPromise","jq::JSDatabase::prepare","返回 Statement"),
   ("Database.path","accessor","SetAccessor","jq::JSDatabase::pathGetter","属 Database，不属 Statement（L3-01 表记在 Statement 下）"),
   ("Statement.columnNameList","method/async","SetPromise","jq::JSStatement::columnNameList","env 内登记名 sqlite3.Statement"),
   ("Statement.bindParameterList","method/async","SetPromise","jq::JSStatement::bindParameterList",""),
   ("Statement.bind","method/async","SetPromise","jq::JSStatement::bind","支持位置/命名参数"),
   ("Statement.step","method/async","SetPromise","jq::JSStatement::step",""),
   ("Statement.run","method/async","SetPromise","jq::JSStatement::run",""),
   ("Statement.all","method/async","SetPromise","jq::JSStatement::all",""),
   ("Statement.reset","method/async","SetPromise","jq::JSStatement::reset",""),
   ("Statement.clearBindings","method/async","SetPromise","jq::JSStatement::clearBindings",""),
   ("Statement.finalize","method/async","SetPromise","jq::JSStatement::finalize",""),
 ]),
 ("util", "instance(util)", [
   ("util.setObjectBaseProto","method/sync","Set(int,fn)","jq::JSUtil::setObjectBaseProto","subObject/protoObject 须为对象"),
 ]),
 ("http", "instance(Session)", [
   ("http.request","method/async","SetPromise","jq::JSHttp::request","libcurl；options: url/method/headers/data/timeout/connectTimeout/decompress/progressInterval/maxRedirects/progress/stream/contentType"),
   ("http.download","method/async","SetPromise","jq::JSHttp::download","options: url/outPath/stream/progress；outPath 不经 Sandbox"),
   ("http.postFormData","method/async","SetPromise","jq::JSHttp::postFormData","multipart/form-data；file_text/file_binary"),
 ]),
 ("storage", "instance(Storage)", [
   ("storage.setStorage","method/async","SetPromise","jq::JSStorage::setStorage",""),
   ("storage.getStorage","method/async","SetPromise","jq::JSStorage::getStorage","缺省返回字符串 __null__"),
   ("storage.getStorageKeys","method/async","SetPromise","jq::JSStorage::getStorageKeys",""),
   ("storage.removeStorage","method/async","SetPromise","jq::JSStorage::removeStorage",""),
   ("storage.clearStorage","method/async","SetPromise","jq::JSStorage::clearStorage",""),
 ]),
 ("crypto", "object{Hash, base64Encode, base64Decode}", [
   ("crypto.Hash","class/ctor","Set(const char*,tpl)","jq::JSHash::OnCtor","构造参数仅 md5 | sha256"),
   ("Hash.update","method/sync","Set(int,fn)","jq::JSHash::update","入参 ArrayBuffer"),
   ("Hash.digest","method/sync","Set(int,fn)","jq::JSHash::digest","finalise 后不可复用"),
   ("Hash.hexdigest","method/sync","Set(int,fn)","jq::JSHash::hexdigest","%02x 小写十六进制"),
   ("Hash.hashFile","method/async","SetPromise","jq::JSHash::hashFile","直接 fopen 任意路径，不经 Sandbox"),
   ("Hash.updateFile","method/async","SetPromise","jq::JSHash::updateFile","直接 fopen 任意路径，不经 Sandbox"),
   ("crypto.base64Encode","method/sync","Set(int,PFv)","jq::Base64Encode","入参 ArrayBuffer"),
   ("crypto.base64Decode","method/sync","Set(int,PFv)","jq::Base64Decode","入参 String"),
 ]),
 ("miniapp", "instance(miniapp accessor template)", [
   ("miniapp.dataDir","accessor","SetAccessor","jq::JSMiniapp::getDataDir","JS 侧是属性 dataDir（非 getDataDir() 方法）"),
   ("miniapp.appid","accessor","SetAccessor","jq::JSMiniapp::getAppid","JS 侧是属性 appid"),
   ("miniapp.appDir","accessor","SetAccessor","jq::JSMiniapp::getAppDir","JS 侧是属性 appDir"),
   ("miniapp.topApp","accessor","SetAccessor","jq::JSMiniapp::getTopApp","JS 侧是属性 topApp"),
 ]),
 ("wpa", "object{WpaMonitor, start*, stop*}", [
   ("wpa.WpaMonitor","class/ctor","Set(const char*,tpl)","jq::JSWpaMonitor::OnCtor","构造函数入参=interface 名"),
   ("WpaMonitor.doCommand","method/async","_SetAsync","jq::doCommand","WpaClient::doStringCommand(cmd) 原样下发 wpa 控制命令"),
   ("wpa.startWpaMonitorManager","method/sync","Set(int,PFv)","jq::startWpaMonitorManager","入参=wpa socket 路径（任意字符串）"),
   ("wpa.stopWpaMonitorManager","method/sync","Set(int,PFv)","jq::stopWpaMonitorManager",""),
 ]),
 ("network", "instance(NetworkModule)", [
   ("network.getStatus","method/async","SetPromise","jq::JSNetwork::getStatus","返回 connect / disconnect；探针 8.8.8.8:53"),
 ]),
 ("net", "object{Socket}", [
   ("net.Socket","class/ctor","JS_SetPropertyStr","jq::JSNet::OnCtor","模板名 NetModule，导出属性名 Socket；options{host,port,type}"),
   ("Socket.connect","method/async","SetPromise","jq::JSNet::connect","socket/getaddrinfo/connect/fcntl O_NONBLOCK/IOPoll"),
   ("Socket.close","method/async","SetPromise","jq::JSNet::close",""),
   ("Socket.send","method/async","SetPromise","jq::JSNet::send","string 或 ArrayBuffer/TypedArray/DataView"),
   ("Socket.localAddress","accessor","SetAccessor","jq::JSNet::localAddressGetter",""),
   ("Socket.localPort","accessor","SetAccessor","jq::JSNet::localPortGetter",""),
   ("Socket.remoteAddress","accessor","SetAccessor","jq::JSNet::remoteAddressGetter",""),
   ("Socket.remotePort","accessor","SetAccessor","jq::JSNet::remotePortGetter",""),
 ]),
 ("process", "instance(ProcessModule)", [
   ("process.exec","method/async","SetPromise","jq::JSProcess::exec","options: maxBuffer/cwd/argv0/timeout/killSignal/env；openpty+fork+chdir+waitpid；PATH=/bin:/usr/bin"),
   ("ChildProcess.kill","method/sync","Set(int,fn)","jq::JSChildProcess::kill","exec 返回对象；env 内登记名 ChildProcess"),
   ("ChildProcess.killed","accessor","SetAccessor","jq::JSChildProcess::killed",""),
   ("ChildProcess.pid","accessor","SetAccessor","jq::JSChildProcess::pid",""),
   ("ChildProcess.exitCode","accessor","SetAccessor","jq::JSChildProcess::exitCode",""),
   ("ChildProcess.signalCode","accessor","SetAccessor","jq::JSChildProcess::signalCode",""),
 ]),
]

L3 = {"fs":14,"path":1,"zip":1,"sqlite3":14,"util":1,"http":3,"storage":5,"crypto":9,"miniapp":4,"wpa":3,"network":1,"net":7,"process":6}

with open(os.path.join(OUT, "jq_members.tsv"), "w", encoding="utf-8", newline="") as f:
    w = csv.writer(f, delimiter="\t")
    w.writerow(["module","member","kind","registration","cpp_symbol","addr","note"])
    for mod, shape, members in MODS:
        for js, kind, reg, cpp, note in members:
            addr = A(cpp) if cpp and cpp != "-" else ""
            w.writerow([mod, js, kind, reg, cpp, addr or "", note])

with open(os.path.join(OUT, "jq_modules.tsv"), "w", encoding="utf-8", newline="") as f:
    w = csv.writer(f, delimiter="\t")
    w.writerow(["module","js_module_entry","export_shape","init_symbol","init_addr","init_size","register_pc","wrapper","cmod_init","members_recovered","l3_01_count","delta","classes_ctors_consts"])
    for mod, shape, members in MODS:
        c = CHAIN[mod]
        ev = events["storage_body"] if mod == "storage" else events.get(c["init_symbol"].replace("_ZN2jq", "").split("E")[0] + "", [])
        # count members excluding class/const entries
        mc = sum(1 for m in members if (not m[1].startswith("class")) and (m[1] != "const"))
        classes = ";".join(m[0] for m in members if m[1].startswith("class") or m[1] == "const")
        init_fn = [s for s in syms if syms[s] and syms[s][0]["mangled"] == c["init_symbol"]]
        size = syms[init_fn[0]][0]["size"] if init_fn else ""
        w.writerow([mod, mod, shape, c["init_symbol"], c["init_addr"], size, c["register_pc"], c["wrapper"], c["cmod_init"], mc, L3[mod], mc - L3[mod], classes])

SEC = [
 ("fs","读文件/列目录/stat：Sandbox::changePath(path)","changePath: path 以沙箱根前缀开头→原样；否则 pathjoin(根,path)。四方法走沙箱：exists/readFile/readdir/stat","jq_callers/PLT: JSFsModule::exists 0x76d41c, readFile 0x76d65c, readdir 0x76f9f0+0x76fccc, stat 0x770f80 -> jq::Sandbox::changePath"),
 ("fs","写/删/statfs 不调用 Sandbox::changePath","mkdir/rm/statfs 直接把入参 path 交 mkdirs/removeDir/removeFile/statvfs64；无路径校验字符串被引用","jq_calls.json: JSFsModule::mkdir/rm/statfs 的 PLT 调用列表不含 changePath"),
 ("fs","rm 可递归删目录、rm 可删单文件","isDir(path)? removeDir(path): removeFile(path)（无 sandbox 映射）","jq::JSFsModule::rm PLT call list"),
 ("fs","对象类型判定：readdir({withFileTypes:true}) -> Dirent","Dirent 判定基于 lstat 类型：7 谓词 + name accessor","fs_init 0x76dc70..0x76e1c8 注册事件"),
 ("path","纯字符串拼接 pathjoin(vector<string>)","无文件系统访问；仅 string append/replace","jq::pathjoin PLT calls: _M_append/_M_replace_aux/reserve"),
 ("zip","extractall 目标目录沙箱化；zip 文件路径不沙箱","dest -> Sandbox::changePath；zip 路径来自 ZipFile 构造/入参；miniUnzip 内部是否校验 ../（zip slip）未定位","jq::JSZipFile::extractall PLT: changePath, exists, mkdirs, miniUnzip"),
 ("sqlite3","Database.open 路径沙箱化并自动建父目录（:memory: 例外）","compare(':memory:') -> changePath + ensureFileDir -> sqlite3_open；exec/prepare 在该库上执行任意 SQL","jq::JSDatabase::open PLT call list"),
 ("sqlite3","SQL 能力：exec（多语句）/prepare+bind+step/run/all","无 SQL 白名单；仅 db 有效性检查 _checkDbValid","jq::JSDatabase::exec / JSStatement::all PLT calls"),
 ("util","原型链改写 setObjectBaseProto","参数须为 object；可改变任意 JS 对象原型（原型污染面）","jq::JSUtil::setObjectBaseProto 字符串 'subObject and protoObject should be object type'"),
 ("http","任意 URL HTTP(S) 请求（libcurl）","未发现域名/协议白名单字符串；method 支持 GET/POST/HEAD/OPTIONS/PATCH 等（CurlLooper）；支持 headers/data/timeout/maxRedirects/decompress","jq::JSHttp::_createRequest 字符串 + CurlLooper::_tryAddNextTaskLocked"),
 ("http","download outPath 不经过 Sandbox","JSHttp 系列无 Sandbox::changePath 调用；outPath 由 options 提供","jq_calls.json 中 changePath 调用者仅 fs/sqlite3/zip"),
 ("http","postFormData multipart 支持 file_text/file_binary 字段","multipart/form-data；文件名/内容来自 options","jq::JSHttp::_createRequest 字符串 file_text; file_binary; filename"),
 ("storage","KV 存储命名空间 'storage/'，走 SharedPreferences 单例","_getSp(): 取环境路径字符串 + append 'storage/' -> SharedPreferences::getInstance(name, path)；缺省 getStorage 返回字符串 '__null__'","jq::JSStorage::_getSp 0x78ad64 'storage/' + 0x284860 SharedPreferences::getInstance"),
 ("crypto","Hash 仅 'md5'|'sha256'；hashFile/updateFile 直接 fopen 任意路径","JSHash::OnCtor 比较 md5/sha256，否则抛 'hash method invalid %s'；hashFile/updateFile 调 exists/fopen64('rb')，无 Sandbox","jq::JSHash::OnCtor / hashFile PLT call list"),
 ("crypto","base64 编解码入参类型限定","base64Encode 仅 ArrayBuffer；base64Decode 仅 String","jq::Base64Encode / Base64Decode 字符串"),
 ("miniapp","暴露 appid/appDir/dataDir/topApp 四个只读属性","SetAccessor 只读 getter（无 setter 回调）","jq::miniapp_init 事件流（4 个 set_accessor）"),
 ("wpa","WpaMonitor.doCommand 原样下发 wpa 控制命令；startWpaMonitorManager 接受任意 socket 路径","WpaClient::doStringCommand；WpaMonitorManager::startMonitoring(iface, WpaEnv*)；start 参数 'arg0 should be string of wpa socket path'","jq::doCommand / startWpaMonitorManager 0x78d180 / JSWpaMonitor::OnCtor 0x78db04"),
 ("network","getStatus 探针 8.8.8.8:53，返回 'connect'/'disconnect'","check_internet_connection(): getaddrinfo('8.8.8.8','53') socket/connect(fcntl O_NONBLOCK)/select/getsockopt；0=成功→'connect'","jq::check_internet_connection 0x77b4b0: strings 8.8.8.8, 53; getStatus 0x77b6e0: cbnz + 'connect'/'disconnect'"),
 ("net","任意 host/port TCP/UDP socket，无白名单/TLS","new net.Socket(options{host,port,type:'udp'?}); connect(): getaddrinfo/connect/fcntl O_NONBLOCK/IOPoll；send(): string 或二进制","jq::JSNet::OnCtor 字符串 host/port/type/'udp'；JSNet::connect PLT call list"),
 ("process","任意命令执行（exec）","options: maxBuffer/cwd/argv0/timeout/killSignal/env；openpty + fork + chdir + waitpid；PATH 默认 /bin:/usr/bin；无 sandbox/prison 调用","jq::JSProcess::exec 字符串/PLT: openpty, fork, chdir, waitpid, PATH /bin:/usr/bin"),
 ("process","ChildProcess.kill 发信号；超时用 killSignal","killSignal(%d) should be > 0; subprocess(pid:%d) already exited","jq::JSChildProcess::kill 字符串"),
 ("global","权限门：13 个 C 模块在进程级 registerCModuleLoader 注册；未见按 appid 的模块白名单","libfalcon 无按 app 的 allowlist 字符串；是否由上层策略限制 require 未验证","register_jq_jsapi 13x registerCModuleLoader；libjsapi_proxy loadQJSModule 仅查全局 map"),
]
with open(os.path.join(OUT, "jq_security_boundaries.tsv"), "w", encoding="utf-8", newline="") as f:
    w = csv.writer(f, delimiter="\t")
    w.writerow(["module","capability","boundary_or_enforcement","evidence"])
    for row in SEC: w.writerow(row)

# verify report
total_recovered = 0; total_l3 = 0; per = {}
for mod, shape, members in MODS:
    mc = sum(1 for m in members if (not m[1].startswith("class")) and (m[1] != "const"))
    total_recovered += mc; total_l3 += L3[mod]; per[mod] = {"recovered_members": mc, "l3_01_count": L3[mod], "delta": mc - L3[mod]}
classes = sum(1 for mod, shape, members in MODS for m in members if m[1].startswith("class"))
consts = sum(1 for mod, shape, members in MODS for m in members if m[1] == "const")
rep = {
  "jq_defined_symbols": jq_sym_count,
  "modules": len(MODS),
  "jsapi_l3_01": {"jq_component": 69, "other_components": "93+53+46=192", "total": 261, "numbers_json_falcon_jsapi": 261, "consistent": True},
  "recount": {"recovered_members_excl_ctors_consts": total_recovered, "l3_01_listed": total_l3, "delta": total_recovered - total_l3,
              "classes_ctors": classes, "constants": consts, "per_module": per},
  "discrepancies": [
    "crypto: L3-01 lists md5/sha256 as members; 0x7a70b0 crypto_init only registers Hash(class), base64Encode, base64Decode; 'md5'/'sha256' are strings compared in JSHash::OnCtor (constructor argument) / hashFile method selection -> -2",
    "miniapp: L3-01 lists getAppDir/getAppid/getDataDir/getTopApp (C++ getter symbol names); JS names are accessor properties dataDir/appid/appDir/topApp (SetAccessor in 0x775bc0) -> count unchanged (4), JS names corrected",
    "sqlite3: L3-01 puts path under Statement; path is SetAccessor on Database (JSDatabase::pathGetter 0x788ad0) -> count unchanged (14), attribution corrected",
    "fs: Dirent.name accessor (JSDirent::nameGetter 0x7732e0, atom 'name' at 0x86a448) is not in L3-01's 14 -> +1 if accessors are counted",
    "class constructors/constants not in the 69: zip.ZipFile + 4 ZIP_* constants, sqlite3.Database (sqlite3.Statement env-registered), crypto.Hash, wpa.WpaMonitor, net.Socket, process ChildProcess (env-registered)"
  ],
  "proposal": "numbers.json falcon_jsapi=261 的 jq 分量 69 若按同一「JS 可见成员(含 accessor，不含类构造器/常量)」口径应为 68（69 - crypto.md5 - crypto.sha256 + Dirent.name）；不补 Dirent.name 为 67。总 API 相应 260 或 259。建议整合编辑复核并登记 conflict。"
}
json.dump(rep, open(os.path.join(OUT, "jq_verify_report.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(json.dumps({k: rep[k] for k in ("modules","recount")}, ensure_ascii=False)[:800])
