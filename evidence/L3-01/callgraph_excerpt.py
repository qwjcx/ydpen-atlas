#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""List resolved BL call targets (from .dynsym) for selected functions of libfalcon.so."""
import sys, struct, os
so=sys.argv[1]; out=sys.argv[2]
b=open(so,"rb").read()
shoff=struct.unpack_from("<Q",b,0x28)[0]; shes,shn,shstr=struct.unpack_from("<HHH",b,0x3a)
secs=[]
for i in range(shn):
    nm,typ,flags,addr,off,size,link,info,align,entsize=struct.unpack_from("<IIQQQQIIQQ",b,shoff+i*shes)
    secs.append(dict(nm=nm,typ=typ,addr=addr,off=off,size=size,link=link))
sh=secs[shstr]
def cs(o):
    e=b.find(b"\x00",o); return b[o:e].decode("utf-8","replace")
for s in secs: s["name"]=cs(sh["off"]+s["nm"])
dyn=[s for s in secs if s["name"]==".dynsym"][0]; strt=secs[dyn["link"]]
byval={}; bysub=[]; byidx={}
for j in range(dyn["size"]//24):
    nm_,info,other,shndx,val,size=struct.unpack_from("<IBBHQQ",b,dyn["off"]+j*24)
    nm=cs(strt["off"]+nm_) if nm_ else ""
    byidx[j]=nm
    if (info&0xf)==2 and shndx!=0 and size:
        byval.setdefault(val,nm); bysub.append((val,size,nm))
# PLT stub -> JUMP_SLOT symbol (order of .rela.plt matches .plt entries of 16 bytes after the 32-byte header)
plt=[s for s in secs if s["name"]==".plt"]
if plt and plt[0]["size"]>32:
    rp=[s for s in secs if s["name"]==".rela.plt"][0]
    slots=[]
    for o in range(rp["off"], rp["off"]+rp["size"], 24):
        r_off,r_info,r_add=struct.unpack_from("<QQq",b,o)
        slots.append(byidx.get(r_info>>32, ""))
    pbase=plt[0]["addr"]+32
    n=(plt[0]["size"]-32)//16
    for i in range(min(n,len(slots))):
        if slots[i]: byval.setdefault(pbase+i*16, slots[i])
def find(sub):
    c=[x for x in bysub if sub in x[2]]
    if not c: return None
    return max(c,key=lambda x:x[1])
targets=[("FalconStack::startAppInternal","startAppInternal"),("FalconJSBridge::onCreateApp","11onCreateApp"),("FalconJSBridge::onCreatePage","12onCreatePage"),
         ("FalconApp::launchPage","FalconApp10launchPage"),("FalconJSBridge::onDestroy","FalconJSBridge9onDestroy"),("FalconJSBridge::unloadPage","FalconJSBridge10unloadPage"),
         ("JSNavigator::init","JSNavigator4init"),("JSNavigatorHandler::wrap_navToPage","wrap_navToPage"),("JSNavigatorHandler::wrap_navToApp","wrap_navToApp"),
         ("installJSEnvironment","installJSEnvironment"),("JSTimer::init","JSTimer4init"),("JSCanvasContext::createCanvasContext","createCanvasContext"),
         ("FalconApp::start","FalconApp5start"),("FalconJSBridge::createPage","FalconJSBridge10createPage"),("FalconJSBridge::evalJS","evalJSModule"),("FalconPage::push","FalconPage4push"),("FalconJSBridge::createApp","FalconJSBridge9createApp")]
lines=[]
for label,sub in targets:
    f=find(sub)
    if not f: lines.append("### %s NOT FOUND"%label); continue
    va,sz,nm=f; lines.append("### %s %s 0x%x size=%d"%(label,nm,va,sz))
    names=[]
    for pc in range(va,va+sz-3,4):
        w=struct.unpack_from("<I",b,pc)[0]
        if (w & 0xFC000000)==0x94000000:
            imm=w & 0x03ffffff
            if imm & (1<<25): imm-=(1<<26)
            t=pc+imm*4; tn=byval.get(t,"")
            if not tn: continue
            if any(x in tn for x in ("std::","_ZdlPv","_Znwm","memmove","memcpy","memcmp","memset","YLog_print","jquick_atomic","BootTimeTrack")): continue
            if tn not in names: names.append(tn)
    for n in names: lines.append("  -> "+n)
open(out,"w",encoding="utf-8").write("\n".join(lines)+"\n")
print("lines",len(lines))
for l in lines[:80]: print(l[:160])