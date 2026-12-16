import sys, struct, os, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import analyze_elf as A
def needed(path):
    d,shs=A.elf(path); out=[]
    for s in shs:
        if s['typ']==6:
            st=shs[s['link']]; strs=d[st['off']:st['off']+st['size']]
            for i in range(s['size']//16):
                tag,val=struct.unpack_from('<QQ',d,s['off']+i*16)
                if tag==1: out.append(strs[val:strs.find(b'\x00',val)].decode('latin1'))
    return out
p=sys.argv[1]
print('NEEDED:', needed(p))
syms=A.dynsyms(p)
und=[n for n,i,sh,v,sz in syms if sh==0]
print('UNDEFINED', len(und))
for n in und: print('U', n)
if len(sys.argv)>2 and sys.argv[2]=='allstrings':
    for s in A.strings(p,3): print('S', s)