#!/usr/bin/env python3
import sys, json, struct, bisect, hashlib, os
from elftools.elf.elffile import ELFFile
from capstone import Cs, CS_ARCH_ARM64, CS_MODE_LITTLE_ENDIAN
from capstone.arm64 import ARM64_OP_REG, ARM64_OP_IMM

path = sys.argv[1]
fdata = open(path,'rb').read()
f = open(path,'rb'); elf = ELFFile(f)
segs = [(s['p_vaddr'], s['p_vaddr']+s['p_filesz'], s['p_offset']) for s in elf.iter_segments() if s['p_type']=='PT_LOAD']
def vread(va,n):
    for a,b,off in segs:
        if a<=va<b: return fdata[off+va-a:off+va-a+n]
    return b''
def cstr(va, maxn=240):
    d = vread(va, maxn)
    if not d: return None
    z = d.find(b'\x00'); d = d[:z] if z>=0 else d
    try: s = d.decode('utf-8')
    except Exception: s = d.decode('latin1')
    if len(s) < 2: return None
    return ''.join(ch if (32 <= ord(ch) < 127 or 0x4e00 <= ord(ch) <= 0x9fff) else '.' for ch in s)[:180]
dyn = elf.get_section_by_name('.dynsym')
sym_by_idx = {i: s.name for i,s in enumerate(dyn.iter_symbols())}
sym_by_val = {}
funcs = []
for s in dyn.iter_symbols():
    if s['st_value'] and s['st_info']['type']=='STT_FUNC':
        sym_by_val[s['st_value']] = s.name
        if isinstance(s['st_shndx'], int) and s['st_shndx'] != 0 and s['st_size'] > 0:
            funcs.append((s['st_value'], s['st_size'], s.name))
funcs.sort(); faddrs=[x[0] for x in funcs]
byname = {n:(v,sz) for v,sz,n in funcs}
def func_at(pc):
    i = bisect.bisect_right(faddrs, pc) - 1
    if i >= 0:
        v,sz,n = funcs[i]
        if v <= pc < v+sz: return n, pc-v
    return None, 0
got_sym = {}
rela = {}
for sn in ('.rela.plt', '.rela.dyn'):
    sec = elf.get_section_by_name(sn)
    if not sec: continue
    for r in sec.iter_relocations():
        idx = r['r_info_sym']
        if idx and idx in sym_by_idx:
            got_sym[r['r_offset']] = sym_by_idx[idx]
        if sn == '.rela.dyn' and hasattr(r, 'r_addend'):
            rela[r['r_offset']] = (r['r_info_type'], idx, r['r_addend'])
md = Cs(CS_ARCH_ARM64, CS_MODE_LITTLE_ENDIAN); md.detail = True
def plt_target(addr):
    ins = list(md.disasm(vread(addr,16), addr))
    if len(ins) >= 2 and ins[0].mnemonic == 'adrp' and ins[1].mnemonic == 'ldr':
        got = ins[0].operands[1].imm + ins[1].operands[1].mem.disp
        return got_sym.get(got), got
    return None, None
def annotate(i):
    ex = ''
    if i.mnemonic in ('bl','b') and i.operands and i.operands[0].type == ARM64_OP_IMM:
        t = i.operands[0].imm
        s,got = plt_target(t)
        fa = func_at(t)
        if s: ex = ' ; -> ' + s
        elif fa and fa[1] == 0: ex = ' ; -> ' + fa[0]
        else: ex = ' ; -> ' + hex(t)
    return '%x: %s %s%s' % (i.address, i.mnemonic, i.op_str, ex)
def dis_window(fn, a, b):
    if fn not in byname: return []
    v,sz = byname[fn]
    return [annotate(i) for i in md.disasm(vread(v,sz), v) if a <= i.address <= b]
def string_refs(fn):
    if fn not in byname: return []
    v,sz = byname[fn]; out=[]; adrp={}
    for i in md.disasm(vread(v,sz), v):
        ops = i.operands
        if i.mnemonic == 'adrp' and len(ops)>=2 and ops[1].type == ARM64_OP_IMM:
            adrp[ops[0].reg] = ops[1].imm
        elif i.mnemonic == 'add' and len(ops)>=3 and ops[1].type==ARM64_OP_REG and ops[2].type==ARM64_OP_IMM and ops[1].reg==ops[0].reg and ops[1].reg in adrp:
            va = adrp[ops[0].reg] + ops[2].imm; s = cstr(va)
            if s and any(c.isalpha() for c in s):
                s = ''.join(ch for ch in s if 32 <= ord(ch) < 127 or ord(ch) >= 0x4e00)
                if any(k in s.lower() for k in ('permission','author','denied','debug_service','falcon://','not allowed','system app','phone','enable','package not found')) or len(s) < 80:
                    out.append({'pc': hex(i.address), 'str': s[:140]})
    return out
# linear xref scan for relevant rodata strings
targets = {
 0x888e18: 'permissionIds', 0x888e28: 'permission_denied_fmt', 0x8b12c0: 'permissionId',
 0x858bf0: 'Permission denied.', 0x85e7a8: 'Navigator closeApp permission denied.',
 0x859610: 'SystemApp', 0x859620: 'ForceUninstall', 0x886ce0: 'remove system app not allowed',
 0x885310: 'debug_service', 0x885320: 'startService not authorized', 0x8852d0: 'startService package not found',
 0x8852f8: 'Phone appid 8001729069392689', 0x856278: 'enable', 0x888ef0: '/etc/miniapp/resources/cfg.json',
}
tdata = elf.get_section_by_name('.text').data(); taddr = elf.get_section_by_name('.text')['sh_addr']
xrefs = {}
for off in range(0, len(tdata)-3, 4):
    w = struct.unpack_from('<I', tdata, off)[0]
    if (w & 0x9F000000) == 0x90000000:
        pc = taddr + off
        ins = list(md.disasm(tdata[off:off+40], pc))
        if not ins or ins[0].mnemonic != 'adrp': continue
        rd = ins[0].operands[0].reg; page = ins[0].operands[1].imm
        for j in ins[1:9]:
            ops = j.operands
            if j.mnemonic == 'add' and len(ops)>=3 and ops[0].type==ARM64_OP_REG and ops[1].type==ARM64_OP_REG and ops[2].type==ARM64_OP_IMM and ops[0].reg==rd and ops[1].reg==rd:
                va = page + ops[2].imm
                if va in targets:
                    fn, d = func_at(j.address)
                    xrefs.setdefault(targets[va], []).append({'pc': hex(j.address), 'func': fn})
                break
            try: _, writes = j.regs_access()
            except Exception: break
            if rd in writes: break
# vtable slots for IotPackageManager via relocations
vt = []
for off in range(0xa02048, 0xa020c0, 8):
    sym = None
    if off in rela:
        t, idx, add = rela[off]
        sym = sym_by_idx.get(idx) or sym_by_val.get(add)
    vt.append({'slot': hex(off-0xa02048), 'sym': sym})
out = {
 'file': {'sha256': hashlib.sha256(fdata).hexdigest(), 'bytes': len(fdata)},
 'symbols': {k: {'addr': hex(byname[k][0]), 'size': byname[k][1]} for k in [
   '_ZN6falcon5JSAms15checkPermissionER22JQFunctionCallbackInfoRNSt7__cxx1112basic_stringIcSt11char_traitsIcESaIcEEE',
   '_ZN6falcon5JSAms8closeAppER22JQFunctionCallbackInfo',
   '_ZN6falcon5JSAms10moveToBackER22JQFunctionCallbackInfo',
   '_ZN6falcon5JSAms4hideER22JQFunctionCallbackInfo',
   '_ZN2pm16JSPackageManager15checkPermissionEv',
   '_ZN2pm16JSPackageManager6OnCtorER22JQFunctionCallbackInfo',
   '_ZN2pm16JSPackageManager14installPackageER19JQAsyncCallbackInfo',
   '_ZN2pm16JSPackageManager13removePackageER19JQAsyncCallbackInfo',
   '_ZN6falcon12ServiceStack12startServiceERKNSt7__cxx1112basic_stringIcSt11char_traitsIcESaIcEEES8_RKSt3mapIS6_S6_St4lessIS6_ESaISt4pairIS7_S6_EEE',
   '_ZN6falcon12ServiceStack13startProviderERKNSt7__cxx1112basic_stringIcSt11char_traitsIcESaIcEEES8_RKSt3mapIS6_S6_St4lessIS6_ESaISt4pairIS7_S6_EEE',
   '_ZN6falcon7JSDLink11linkToPointER22JQFunctionCallbackInfo',
   '_ZN6falcon15ServiceProvider21linkToPointAsProviderER22JQFunctionCallbackInfo',
   '_ZN6falcon12ServiceStack11stopServiceERKNSt7__cxx1112basic_stringIcSt11char_traitsIcESaIcEEES8_',
   '_ZN6JQuick17IotPackageManager20executeRemovePackageERKNSt7__cxx1112basic_stringIcSt11char_traitsIcESaIcEEESt8functionIFviRKNS_11PackageInfoEEEb',
   '_ZN6JQuick17IotPackageManager21executeInstallPackageERKNSt7__cxx1112basic_stringIcSt11char_traitsIcESaIcEEESt8functionIFviRKNS_11PackageInfoEEEi',
   '_ZN6JQuick9getConfigERKNSt7__cxx1112basic_stringIcSt11char_traitsIcESaIcEEE',
   '_ZN6JQuick10loadConfigEv',
   '_ZNK6JQuick4Json10bool_valueEv',
   '_ZNK6JQuick9JsonValue10bool_valueEv',
   '_ZNK6JQuick11JsonBoolean10bool_valueEv',
   '_ZNK6JQuick14PackageManager8instanceEv',
   '_ZNK6falcon9FalconApp11isSystemAppEv',
   '_ZNK6falcon10ServiceApp11isSystemAppEv',
 ] if k in byname},
 'executable_segments_note': 'PIE shared object, .text + .rodata strings from file',
 'vtable_IotPackageManager': vt,
 'xrefs': xrefs,
 'disasm': {
   'JSPackageManager::checkPermission': dis_window('_ZN2pm16JSPackageManager15checkPermissionEv', 0x62c7c0, 0x62c7cc),
   'JSPackageManager::OnCtor_guard_set': dis_window('_ZN2pm16JSPackageManager6OnCtorER22JQFunctionCallbackInfo', 0x62c08c, 0x62c0c0),
   'JSPackageManager::installPackage_entry_check': dis_window('_ZN2pm16JSPackageManager14installPackageER19JQAsyncCallbackInfo', 0x62e450, 0x62e460) + dis_window('_ZN2pm16JSPackageManager14installPackageER19JQAsyncCallbackInfo', 0x62e964, 0x62e984),
   'JSPackageManager::removePackage_entry_check': dis_window('_ZN2pm16JSPackageManager13removePackageER19JQAsyncCallbackInfo', 0x62d920, 0x62d930) + dis_window('_ZN2pm16JSPackageManager13removePackageER19JQAsyncCallbackInfo', 0x62de28, 0x62de50),
   'ServiceStack::startService_authorization': dis_window('_ZN6falcon12ServiceStack12startServiceERKNSt7__cxx1112basic_stringIcSt11char_traitsIcESaIcEEES8_RKSt3mapIS6_S6_St4lessIS6_ESaISt4pairIS7_S6_EEE', 0x5f93c0, 0x5f9578) + dis_window('_ZN6falcon12ServiceStack12startServiceERKNSt7__cxx1112basic_stringIcSt11char_traitsIcESaIcEEES8_RKSt3mapIS6_S6_St4lessIS6_ESaISt4pairIS7_S6_EEE', 0x5f960c, 0x5f9704),
   'ServiceStack::startService_allow_entry': dis_window('_ZN6falcon12ServiceStack12startServiceERKNSt7__cxx1112basic_stringIcSt11char_traitsIcESaIcEEES8_RKSt3mapIS6_S6_St4lessIS6_ESaISt4pairIS7_S6_EEE', 0x5f9090, 0x5f90c8),
   'Json_bool_value': dis_window('_ZNK6JQuick9JsonValue10bool_valueEv', 0x65c8c0, 0x65c8c8) + dis_window('_ZNK6JQuick11JsonBoolean10bool_valueEv', 0x662df0, 0x662df8),
 },
 'string_refs': {
   'JSDLink::linkToPoint': string_refs('_ZN6falcon7JSDLink11linkToPointER22JQFunctionCallbackInfo'),
   'ServiceProvider::linkToPointAsProvider': string_refs('_ZN6falcon15ServiceProvider21linkToPointAsProviderER22JQFunctionCallbackInfo'),
   'ServiceStack::startProvider': string_refs('_ZN6falcon12ServiceStack13startProviderERKNSt7__cxx1112basic_stringIcSt11char_traitsIcESaIcEEES8_RKSt3mapIS6_S6_St4lessIS6_ESaISt4pairIS7_S6_EEE'),
   'JSAms::closeApp': [x for x in string_refs('_ZN6falcon5JSAms8closeAppER22JQFunctionCallbackInfo') if len(x['str'])<80],
   'JSAms::moveToBack': [x for x in string_refs('_ZN6falcon5JSAms10moveToBackER22JQFunctionCallbackInfo') if len(x['str'])<80],
   'JSAms::hide': [x for x in string_refs('_ZN6falcon5JSAms4hideER22JQFunctionCallbackInfo') if len(x['str'])<80],
 },
 'loader_strings': [cstr(va) for va in (0x857d38, 0x85a1e0, 0x8860b8, 0x886220, 0x154081, 0x154088)],
}
cfg_path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(path))), 'etc/miniapp/resources/cfg.json')
if os.path.exists(cfg_path):
    try: out['cfg_json'] = json.load(open(cfg_path))
    except Exception as e: out['cfg_json_error'] = str(e)
print(json.dumps(out, ensure_ascii=False, indent=1))
