import re, json, subprocess, bisect
from elftools.elf.elffile import ELFFile
from capstone import Cs, CS_ARCH_ARM64, CS_MODE_LITTLE_ENDIAN
from capstone.arm64 import ARM64_OP_REG, ARM64_OP_IMM, ARM64_OP_MEM

import sys; P = sys.argv[1] if len(sys.argv) > 1 else 'rootfs_x/usr/lib/libfalcon.so'
f = open(P,'rb'); data = f.read()
elf = ELFFile(open(P,'rb'))
out = {}
out['elf'] = {'class': elf.elfclass, 'machine': elf.header.e_machine, 'type': elf.header.e_type, 'entry': hex(elf.header.e_entry)}
secs = {}
for s in elf.iter_sections():
    if s['sh_type'] != 'SHT_NOBITS':
        secs[s.name] = {'addr': s['sh_addr'], 'off': s['sh_offset'], 'size': s['sh_size']}
out['sections'] = {k: {'addr': hex(v['addr']), 'size': v['size']} for k,v in secs.items() if k in ('.text','.rodata','.data','.data.rel.ro','.dynstr','.dynsym')}
dyn = elf.get_section_by_name('.dynamic')
if dyn is not None:
    needed = []; soname = []
    for t in dyn.iter_tags():
        try:
            if t.entry.d_tag == 'DT_NEEDED': needed.append(t.needed)
            if t.entry.d_tag == 'DT_SONAME': soname.append(t.soname)
        except Exception:
            pass
    out['dt'] = {'needed': needed, 'soname': soname}
# symbols
symtab = elf.get_section_by_name('.dynsym')
funcs = []
all_syms = []
for i, sym in enumerate(symtab.iter_symbols()):
    if sym['st_info']['type'] == 'STT_FUNC' and sym['st_value'] and sym['st_size']:
        funcs.append((sym['st_value'], sym['st_value'] + sym['st_size'], sym.name))
        all_syms.append((sym['st_value'], sym.name))
funcs.sort()
starts = [x[0] for x in funcs]
def func_at(a):
    i = bisect.bisect_right(starts, a) - 1
    if i >= 0 and funcs[i][0] <= a < funcs[i][1]:
        return funcs[i]
    return None
# strings in rodata
ro = secs['.rodata']
rodata = data[ro['off']:ro['off']+ro['size']]
smap = {}
for m in re.finditer(rb'[\x20-\x7e]{4,}', rodata):
    smap[ro['addr'] + m.start()] = m.group().decode('ascii')
needles = [
 b'[PMS]unzip amr failed.', b'manifest.json', b'[PMS]parse manifest.json failed.',
 b'[PMS]appid(%s) or version(%s) invalid.', b'[PMS]md5 check failed.',
 b'[PMS]processArchLibs failed.', b'[PMS]%s not exist',
 b'[PMS]%s size = %d, not equal describe size %d',
 b'[PMS]%s md5 = %s, not equal describe md5 %s',
 b'[PMS]processArchLibs rename archLibs to libs failed',
 b'[PMS]processArchLibs rename archLibs to temps failed',
 b'[PMS]install package (%s) begin.', b'[PMS]install package(%s) failed, res=%d.',
 b'[PMS]install package (%s) success.', b'[PMS]installPath is empty.',
 b'[PMS]rename(%s, %s) failed, try CopyDir.', b'[PMS]gc(%s) path(%s)',
 b'[PrimaryStartup]bootStrap installApp warning!!!!! appId(%s, amr:%s) not match.',
 b'[PrimaryStartup]bootStrap installApp failed. appId(%s) path(%s) ret:%d',
 b'[SecondaryStartup]PMS Second Package List is empty, install.',
 b'data/download/tmp.amr', b'miniUnzip error %d',
]
needle_addr = {}
for n in needles:
    i = rodata.find(n)
    if i >= 0:
        # verify start-aligned printable
        a = ro['addr'] + i
        needle_addr[n.decode('ascii','replace')] = a
    else:
        needle_addr[n.decode('ascii','replace')] = None
out['needle_addrs'] = {k: (hex(v) if v else None) for k,v in needle_addr.items()}
targets = {v:k for k,v in needle_addr.items() if v}
# also all printable strings of interest
md = Cs(CS_ARCH_ARM64, CS_MODE_LITTLE_ENDIAN); md.detail = True
def dis_func(addr, size):
    code = None
    # get file offset
    for s in elf.iter_sections():
        if s['sh_type'] != 'SHT_NOBITS' and s['sh_addr'] <= addr < s['sh_addr'] + s['sh_size']:
            off = s['sh_offset'] + (addr - s['sh_addr'])
            code = data[off:off+size]
            break
    if code is None: return None
    return list(md.disasm(code, addr))
def analyze(addr, size):
    insns = dis_func(addr, size)
    if insns is None: return {'error': 'no section'}
    adrp = {}
    strrefs = {}
    bls = {}
    bad = 0
    seq = 0
    for ins in insns:
        seq += 1
        if ins.mnemonic == 'adrp' and len(ins.operands) >= 2 and ins.operands[0].type == ARM64_OP_REG and ins.operands[1].type == ARM64_OP_IMM:
            adrp[ins.reg_name(ins.operands[0].reg)] = ins.operands[1].imm
        elif ins.mnemonic in ('add','ldr') and len(ins.operands) >= 2:
            base = None; off = 0
            if ins.operands[1].type == ARM64_OP_MEM:
                base = ins.reg_name(ins.operands[1].mem.base); off = ins.operands[1].mem.disp
            elif ins.operands[1].type == ARM64_OP_REG and len(ins.operands) >= 3 and ins.operands[2].type == ARM64_OP_IMM:
                base = ins.reg_name(ins.operands[1].reg); off = ins.operands[2].imm
            if base and base in adrp:
                a = adrp[base] + off
                s = smap.get(a)
                if s is not None and (a in targets or re.search(r'\[PMS\]|cert|manifest|md5|amr|appid|version|archLibs|libs', s, re.I)):
                    strrefs.setdefault(s, []).append(hex(ins.address))
        if ins.mnemonic in ('bl','b') and len(ins.operands) >= 1 and ins.operands[0].type == ARM64_OP_IMM:
            t = ins.operands[0].imm
            fs = func_at(t)
            if fs:
                bls.setdefault(ins.mnemonic, {})[fs[2]] = hex(t)
    return {'addr': hex(addr), 'size': size, 'insn_count': len(insns), 'strrefs': strrefs, 'branches_with_names': bls, 'branch_named_count': sum(len(v) for v in bls.values())}
# find all functions referencing needles: iterate dynsym funcs (only those >= 40 bytes)
xrefs = {}
for (a,b,n) in funcs:
    if b - a < 16 or b - a > 20000: continue
    if not re.search(r'Package|PMS|install|Startup|Arch|verify|md5|Md5|Unzip|unzip|parse|Json|json|processApp|loadApp|Startup', n): continue
    # quick filter: cannot know without disasm; skip if far from .rodata? just disasm
    insns = dis_func(a, b-a)
    if not insns: continue
    adrp = {}
    for ins in insns:
        if ins.mnemonic == 'adrp' and len(ins.operands) >= 2 and ins.operands[0].type == ARM64_OP_REG and ins.operands[1].type == ARM64_OP_IMM:
            adrp[ins.reg_name(ins.operands[0].reg)] = ins.operands[1].imm
        elif ins.mnemonic in ('add','ldr') and len(ins.operands) >= 2:
            base=None; off=0
            if ins.operands[1].type == ARM64_OP_MEM:
                base = ins.reg_name(ins.operands[1].mem.base); off = ins.operands[1].mem.disp
            elif len(ins.operands) >= 3 and ins.operands[1].type == ARM64_OP_REG and ins.operands[2].type == ARM64_OP_IMM:
                base = ins.reg_name(ins.operands[1].reg); off = ins.operands[2].imm
            if base and base in adrp:
                t = adrp[base] + off
                if t in targets:
                    xrefs.setdefault(n, {'addr': hex(a), 'size': b-a, 'refs': {}})['refs'].setdefault(targets[t], []).append(hex(ins.address))
out['needle_xref_functions'] = xrefs
keyfuncs = {
 'JQuick::verifyPackageInstallPath': 0x6200c0,
 'JQuick::processArchLibs': 0x620300,
 'JQuick::IotPackageManager::installPackageSync': 0x61f410,
 'JQuick::IotPackageManager::executeInstallPackage': 0x6263b0,
 'JQuick::IotPackageManager::installPackageDirect': 0x6271b0,
 'JQuick::IotPackageManager::init': 0x625180,
 'JQuick::IotPackageManager::getPackageInfo(str,PackageInfo&)': 0x621b90,
 'pm::JSPackageManager::installPackage': 0x62e420,
 'JQuick::IotPackageManager::loadInstalledPackages': 0x624840,
 'JQuick::IotPackageManager::executeRemovePackage': 0x625f70,
 'JQuick::IotPackageManager::removePackageDirect': 0x6262e0,
 'JQuick::IotPackageManager::getPackageInfo(str,_PackageInfo&)': 0x6218d0,
 'miniUnzip': 0x65a7e0,
}
out['key_functions'] = {}
for k,a in keyfuncs.items():
    fs = func_at(a)
    if fs is None:
        out['key_functions'][k] = {'error': 'no func'}; continue
    r = analyze(fs[0], fs[1]-fs[0]); r['symbol'] = fs[2]
    out['key_functions'][k] = r
# exported symbol groups (dynsym global/weak defined)
exp = []
for i, sym in enumerate(symtab.iter_symbols()):
    if sym['st_shndx'] != 'SHN_UNDEF' and sym['st_info']['bind'] in ('STB_GLOBAL','STB_WEAK') and sym.name:
        exp.append((sym.name, sym['st_value'], sym['st_size'], sym['st_info']['type']))
out['exported_total'] = len(exp)
out['exported_pms_related'] = len([x for x in exp if re.search(r'Package|PMS|processArchLibs|verifyPackageInstallPath|miniUnzip|installPackage|Md5|md5', x[0])])
# demangle pms-related exported symbols using c++filt
names = [x[0] for x in exp if re.search(r'Package|PMS|processArchLibs|verifyPackageInstallPath|miniUnzip|installPackage', x[0])]
try:
    p = subprocess.run(['c++filt'], input='\n'.join(names), capture_output=True, text=True, timeout=60)
    dem = p.stdout.splitlines()
except Exception as e:
    dem = names
out['exported_pms_symbols'] = [{'mangled': n, 'demangled': d, 'value': hex(v), 'size': s, 'type': t} for (n,v,s,t), d in zip([x for x in exp if x[0] in set(names)], dem)]
print(json.dumps(out, ensure_ascii=True))
