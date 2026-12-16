import os, sys, json, zipfile, struct, re, collections
base=sys.argv[1] if len(sys.argv)>1 else os.environ.get('ROOTFS_X','rootfs_x')
d=os.path.join(base,'oem/YoudaoDictPen/output/nmt/llmModel')
out={}
zp=os.path.join(d,'model.npz')
raw=open(zp,'rb').read(96)
out['zip_head_hex']=raw.hex()
out['zip_head_ascii']=''.join(chr(c) if 32<=c<127 else '.' for c in raw)
zf=zipfile.ZipFile(zp)
infos=zf.infolist()
out['zip']={'n_entries':len(infos),'compress_types':sorted(set(i.compress_type for i in infos)),'create_system':sorted(set(i.create_system for i in infos)),'create_version':sorted(set(i.create_version for i in infos)),'extract_version':sorted(set(i.extract_version for i in infos)),'flag_bits':sorted(set(i.flag_bits for i in infos)),'stored_equals_uncomp':all(i.compress_size==i.file_size for i in infos),'date_time_first':infos[0].date_time,'sum_file_size':sum(i.file_size for i in infos),'sum_compress_size':sum(i.compress_size for i in infos)}
def read_all(name):
    zi=zf.getinfo(name)
    with zf.open(zi) as f:
        return f.read()
# npy header raw samples
samples={}
for nm in ['model.embed_tokens.weight.npy','model.layers.0.self_attn.q_proj.qweight.npy','model.norm.weight.per_tensor_quant_exp=-27.npy','rope_theta.npy']:
    b=read_all(nm)
    hl=struct.unpack('<H', b[8:10])[0]
    samples[nm]={'magic_hex':b[:8].hex(),'npy_version':[b[6],b[7]],'header_len':hl,'header_text':b[10:10+hl].decode('latin1').strip()[:300]}
out['npy_samples']=samples
# raw uint16 scales + fixed-point interpretation
names=[i.filename for i in infos]
def half_u16_check(prefix):
    nm=[n for n in names if n.startswith(prefix)][0]
    exp=int(re.search(r'per_tensor_quant_exp=(-?\d+)', nm).group(1))
    b=read_all(nm)[128:]; v=struct.unpack('<%dH'%(len(b)//2), b)
    sc=[x*2.0**exp for x in v[:8]]
    return {'name':nm,'n_u16':len(v),'first8_raw':list(v[:8]),'exp':exp,'first8_scaled':sc,'min_raw':min(v),'max_raw':max(v),'min_scaled':min(v)*2.0**exp,'max_scaled':max(v)*2.0**exp}
out['q_scales_u16']=half_u16_check('model.layers.0.self_attn.q_proj.scales')
out['k_scales_u16']=half_u16_check('model.layers.0.self_attn.k_proj.scales')
out['gate_scales_u16']=half_u16_check('model.layers.0.mlp.gate_proj.scales')
# ln scaled with right sign
ln=[n for n in names if re.match(r'model\.layers\.0\.input_layernorm', n)][0]
b=read_all(ln)[128:]; v=struct.unpack('<%di'%(len(b)//4), b); exp=int(re.search(r'per_tensor_quant_exp=(-?\d+)', ln).group(1))
out['layer0_input_ln']={'name':ln,'exp':exp,'first4_raw':list(v[:4]),'first4_scaled':[x*2.0**exp for x in v[:4]],'min_scaled':min(v)*2.0**exp,'max_scaled':max(v)*2.0**exp,'mean_scaled':sum(v)/len(v)*2.0**exp}
norm=[n for n in names if n.startswith('model.norm.weight')][0]
b=read_all(norm)[128:]; v=struct.unpack('<%di'%(len(b)//4), b); exp=int(re.search(r'per_tensor_quant_exp=(-?\d+)', norm).group(1))
out['model_norm']={'name':norm,'exp':exp,'first8_scaled':[x*2.0**exp for x in v[:8]],'min_scaled':min(v)*2.0**exp,'max_scaled':max(v)*2.0**exp}
# category aggregation
cats=collections.OrderedDict()
def cat_of(n):
    if n=='model.embed_tokens.weight.npy': return 'embed_weight_i8'
    if n=='model.embed_tokens.weight.per_token_quant_exp.npy': return 'embed_per_token_exp_i8'
    if n=='rope_theta.npy': return 'rope_theta_u32'
    if '.qweight.' in n: return 'awq_qweight_u8_4bit'
    if '.qzeros.' in n: return 'awq_qzeros_u8_4bit'
    if '.scales.' in n: return 'awq_scales_u16_fixed'
    if re.search(r'\.(q_proj|k_proj|v_proj)\.bias\.', n): return 'attn_qkv_bias_i32_fixed'
    if 'layernorm.weight' in n or n.startswith('model.norm.weight'): return 'norm_weight_i32_fixed'
    return 'OTHER:'+n
for i in infos:
    n=i.filename; c=cat_of(n)
    e=cats.setdefault(c,{'n_arrays':0,'zip_bytes':0,'elems':0,'exps':[]})
    e['n_arrays']+=1; e['zip_bytes']+=i.file_size; e['elems']+=i.file_size-128
    m=re.search(r'per_tensor_quant_exp=(-?\d+)', n)
    if m: e['exps'].append(int(m.group(1)))
for c,e in cats.items():
    if e['exps']: e['exp_min']=min(e['exps']); e['exp_max']=max(e['exps']); e['exp_values']=sorted(set(e['exps']))
    del e['exps']
out['categories']=cats
out['total_zip_uncompressed']=sum(i.file_size for i in infos)
out['total_payload_bytes']=sum(i.file_size-128 for i in infos)
# npy header sizes all 128?
out['all_headers_128']=all(struct.unpack('<H',read_all(i.filename)[8:10])[0]==118 for i in infos[:5])
json.dump(out, open('/tmp/l6_01_probe3.json','w'), ensure_ascii=False)
print(json.dumps(out, ensure_ascii=False, indent=1))