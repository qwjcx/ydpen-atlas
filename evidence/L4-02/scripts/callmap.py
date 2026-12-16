#!/usr/bin/env python3
"""For each Proxy member function, resolve direct call targets (PLT thunks) to import names."""
import sys, re, json, importlib.util
import capstone as cs
here=__file__.rsplit('\\',1)[0].rsplit('/',1)[0]
spec=importlib.util.spec_from_file_location('dj', here+'/disasm_jsapi.py')
dj=importlib.util.module_from_spec(spec); spec.loader.exec_module(dj)
e=dj.ELF(sys.argv[1])
md=cs.Cs(cs.CS_ARCH_ARM64, cs.CS_MODE_ARM); md.detail=True
text=e.byname['.text']
def insns(va, n=6):
    o=e.v2o(va)
    if o is None: return []
    return list(md.disasm(e.data[o:o+n*4], va))[:n]
def thunk_target(va):
    # follow b to thunk (GOT jump) and resolve
    ins=insns(va, 6); page=0; res=None; sawb=False
    for i in ins:
        t=i.mnemonic+' '+i.op_str
        if i.mnemonic=='adrp':
            page=([int(x,16) for x in re.findall(r'#(0x[0-9a-f]+)', i.op_str)] or [0])[0]
        elif i.mnemonic=='ldr':
            mm=re.search(r'\[(x\d+), #(0x[0-9a-f]+)\]', i.op_str)
            if mm and mm.group(1)=='x16':
                a=page+int(mm.group(2),16)
                if a in e.relocs: res=e.relocs[a][0]
        elif i.mnemonic=='br' and res: return res
        elif i.mnemonic=='b' and i.op_str.startswith('#0x'):
            return thunk_target(int(i.op_str[1:],16)) if int(i.op_str[1:],16)!=va else None
    return res
def analyze(sym):
    start=sym['value']; code=e.data[e.v2o(start):e.v2o(start)+sym['size']]
    calls=[]; strs=[]; page={}; refs=[]
    for i in md.disasm(code, start):
        ops=i.operands; mn=i.mnemonic
        if mn=='adrp' and len(ops)>=2 and ops[1].type==cs.arm64.ARM64_OP_IMM: page[i.reg_name(ops[0].reg)]=ops[1].imm
        elif mn=='add' and len(ops)>=3 and ops[2].type==cs.arm64.ARM64_OP_IMM and ops[1].type==cs.arm64.ARM64_OP_REG:
            b=i.reg_name(ops[1].reg)
            if b in page:
                v=page[b]+ops[2].imm; s=e.string_at(v)
                if s: strs.append(s)
        elif mn=='bl' and i.op_str.startswith('#0x'):
            tgt=int(i.op_str[1:],16); t=thunk_target(tgt)
            if t: calls.append(t)
            elif tgt==0x42330: pass
        elif mn=='ldr' and len(ops)>=2 and ops[1].type==cs.arm64.ARM64_OP_MEM and ops[1].mem.base!=0:
            b=i.reg_name(ops[1].mem.base)
            if b in page:
                a=page[b]+ops[1].mem.disp
                if a in e.relocs: refs.append(e.relocs[a][0])
    return calls, strs, refs
rows=[l.rstrip('\n').split('\t') for l in open(sys.argv[2]+'_dynsym.tsv',encoding='utf-8') if not l.startswith('idx')]
dem=[l.rstrip('\n') for l in open(sys.argv[2]+'_demangled.txt',encoding='utf-8')]
named=[r for r in rows if r[6]]
demmap={r[6]:d for r,d in zip(named,dem) if '*' not in d}
out=[]
for r,d in zip(named,dem):
    if r[3]=='UND': continue
    if not any(k in d for k in ['JSCameraProxy','JScreenCastProxy','JSCVPlayerProxy','JSOtaProxy','JSPinnessProxy','JSProxy','JSResourceProxy','JSStreamTTSProxy','JSUploadAppLogProxy','JSVideoPlayerProxy','JSProxyVHuman','JBatteryInfoProxy']): continue
    if '::{' in d or d.startswith('std::') or d.startswith('typeinfo') or d.startswith('vtable') or d.startswith('JQuick') or 'JQObjectTemplate' in d or 'JQFunctionTemplate' in d or 'JQSignal' in d: continue
    m=re.match(r'^(.*?)([A-Za-z_][A-Za-z0-9_]*)::(~?[A-Za-z_][A-Za-z0-9_]*)\(', d)
    if not m: continue
    cls=m.group(2); meth=m.group(3)
    if cls not in ['JSCameraProxy','JScreenCastProxy','JSCVPlayerProxy','JSOtaProxy','JSPinnessProxy','JSProxy','JSResourceProxy','JSStreamTTSProxy','JSUploadAppLogProxy','JSVideoPlayerProxy','JSProxyVHuman','JBatteryInfoProxy']: continue
    sym=dict(value=int(r[4],16), size=int(r[5]))
    if e.v2o(sym['value']) is None: continue
    calls,strs,refs=analyze(sym)
    ydal=sorted(set(demmap.get(c,c) for c in calls if any(k in demmap.get(c,c) for k in ('YDALAPI::','YADAPTERAPI::','YDALBASEAPI::','YDALCOMMONAPI::')) and '::{' not in demmap.get(c,c)))
    ydal=[y for y in ydal if not y.startswith('std::')]
    other=sorted(set(demmap.get(c,c) for c in calls if not any(k in demmap.get(c,c) for k in ('YDALAPI::','YADAPTERAPI::','YDALBASEAPI::','YDALCOMMONAPI::')) and not c.startswith('_Z') ))[:12]
    out.append(dict(cls=cls,meth=meth,dem=d,ydal=ydal,other=other,calls=sorted(set(calls)),refs=sorted(set(refs)),strs=strs))
    print('%s::%s'%(cls,meth))
    if ydal:
        for c in ydal: print('    YDAL:',c)
    if other: print('    OTHER:', ' | '.join(other))
    if strs: print('    STR:', ' | '.join(s.replace('\n',' ')[:100] for s in strs[:5]))
json.dump(out,open(sys.argv[2]+'_callmap.json','w',encoding='utf-8'),ensure_ascii=False,indent=1)
