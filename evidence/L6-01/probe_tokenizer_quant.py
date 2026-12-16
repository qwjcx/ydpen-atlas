import os, sys, json, zipfile, struct, hashlib, ast, re, array
base=sys.argv[1] if len(sys.argv)>1 else os.environ.get('ROOTFS_X','rootfs_x')
d=os.path.join(base,'oem/YoudaoDictPen/output/nmt/llmModel')
out={}
# tokenizer structure
raw=open(os.path.join(d,'tokenizer.txt'),'rb').read()
txt=raw.decode('utf-8')
lines=txt.split('\n')
if lines and lines[-1]=='': lines=lines[:-1]
header=lines[:4]
out['tokenizer_n_lines']=len(lines)
out['tokenizer_header']={'lines':header,'line0_parts':header[0].split(),'line1_parts':header[1].split(),'line2_parts':header[2].split(),'line3_parts':header[3].split()}
vocab_n=108968; merge_n=107758
v=lines[4:4+vocab_n]; m=lines[4+vocab_n:]
def stats(block):
    sp=sum(1 for x in block if ' ' in x); tab=sum(1 for x in block if '\t' in x); empty=sum(1 for x in block if x=='')
    lens=[len(x) for x in block]
    return {'n':len(block),'with_space':sp,'with_tab':tab,'empty':empty,'min_len':min(lens),'max_len':max(lens),'unique':len(set(block)),'first5':block[:5],'last5':block[-5:]}
out['block_vocab_lines_4_to_108971']=stats(v)
out['block_after']=stats(m)
# alt split: merges first
m2=lines[4:4+merge_n]; v2=lines[4+merge_n:]
out['alt_merges_first']=stats(m2); out['alt_vocab_after']=stats(v2)
out['lines_at_boundaries']={str(i):lines[i] for i in [0,1,2,3,4,108970,108971,108972,108973,216726,216727,216728,216729] if i < len(lines)}
b=[x for x in v if '<|' in x or x.startswith('<')]
out['vocab_angle_tokens_count']=len(b); out['vocab_angle_tokens_first20']=b[:20]
out['merge_lines_with_exactly_two_parts']=sum(1 for x in m if len(x.split(' '))==2)
out['merge_lines_with_exactly_one_space']=sum(1 for x in m if x.count(' ')==1)
out['dup_total']=len(lines[4:])-len(set(lines[4:]))
out['dup_vocab']=len(v)-len(set(v)); out['dup_merges']=len(m)-len(set(m))
out['vocab_dup_sample']=None
# npz samples
zf=zipfile.ZipFile(os.path.join(d,'model.npz'))
names=[i.filename for i in zf.infolist()]
layers=sorted(set(int(re.search(r'model\.layers\.(\d+)\.',n).group(1)) for n in names if n.startswith('model.layers.')))
out['layer_indices']={'n':len(layers),'min':min(layers),'max':max(layers),'contiguous':layers==list(range(len(layers)))}
def arr2(name):
    zi=zf.getinfo(name)
    with zf.open(zi) as f:
        magic=f.read(6); ver=f.read(2); hl=struct.unpack('<H',f.read(2))[0]; pre=10+hl
    with zf.open(zi) as f:
        f.read(pre); return f.read()
rope=arr2('rope_theta.npy'); out['rope_theta_u4']=struct.unpack('<I',rope[:4])[0]
norm_name=[n for n in names if n.startswith('model.norm.weight')][0]
nb=arr2(norm_name); vals=struct.unpack('<%di'%(len(nb)//4), nb)
out['norm']={'name':norm_name,'n':len(vals),'min':min(vals),'max':max(vals),'first8':list(vals[:8]),'first8_scaled_2e-27':[x*2.0**-27 for x in vals[:8]]}
ln=[n for n in names if re.match(r'model\.layers\.0\.input_layernorm', n)][0]
lb=arr2(ln); lv=struct.unpack('<%di'%(len(lb)//4), lb)
exp=-int(re.search(r'per_tensor_quant_exp=(-?\d+)', ln).group(1))
out['layer0_input_ln']={'name':ln,'min':min(lv),'max':max(lv),'first4':list(lv[:4]),'first4_scaled':[x*2.0**exp for x in lv[:4]]}
eb=arr2('model.embed_tokens.weight.npy'); ea=array.array('b'); ea.frombytes(eb)
out['embed']={'n':len(ea),'min':min(ea),'max':max(ea),'mean_sample_1m':sum(ea[:1000000])/1000000,'first12':list(ea[:12])}
pe=arr2('model.embed_tokens.weight.per_token_quant_exp.npy'); pa=array.array('b'); pa.frombytes(pe)
out['embed_per_token_exp']={'n':len(pa),'min':min(pa),'max':max(pa),'mean_sample_1m':sum(pa[:1000000])/1000000,'first12':list(pa[:12])}
for nm in ['model.layers.0.self_attn.q_proj.qweight.npy','model.layers.0.self_attn.q_proj.qzeros.npy']:
    b=arr2(nm); out[nm]={'first16_hex':b[:16].hex()}
sc=[n for n in names if n.startswith('model.layers.0.self_attn.q_proj.scales')][0]
sb=arr2(sc); sv=struct.unpack('<%de'%(len(sb)//2), sb)
out['scales_sample']={'name':sc,'n':len(sv),'first8':list(sv[:8]),'min':min(sv),'max':max(sv)}
k_scales=[n for n in names if n.startswith('model.layers.0.self_attn.k_proj.scales')][0]
kb=arr2(k_scales); kv=struct.unpack('<%de'%(len(kb)//2), kb)
out['k_scales']={'name':k_scales,'n':len(kv),'min':min(kv),'max':max(kv),'first4':list(kv[:4])}
bad=zf.testzip()
out['zip_testzip_bad_entry']=bad
json.dump(out, open('/tmp/l6_01_probe2.json','w'), ensure_ascii=False)
print(json.dumps(out, ensure_ascii=False, indent=1))