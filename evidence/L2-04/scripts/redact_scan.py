import os,re,sys
ev=sys.argv[1]
pats={
 'full_SN': r'MEB0[0-9A-Za-z]',
 'MAC': r'(?i)\b([0-9a-f]{2}:){5}[0-9a-f]{2}\b',
 'hostname_num': r'YoudaoDictionaryPen-[0-9]',
 'lan_ip': r'192\.168\.0\.110',
 'pc_path': r'[A-Za-z]:[\\/](?:Users|ydpen|Windows|Python|Program|temp)',
 'privkey': r'BEGIN [A-Z ]*PRIVATE KEY',
 'psk_line': r'(?i)\bpsk=',
 'ssh_key_ref': r'server_' + r'key',
}
hits_total=0
for root,dirs,files in os.walk(ev):
    for f in sorted(files):
        p=os.path.join(root,f)
        data=open(p,'rb').read()
        t=data.decode('utf-8','replace')
        hits={k:len(re.findall(v,t)) for k,v in pats.items()}
        hits={k:v for k,v in hits.items() if v}
        if hits: hits_total+=1; print(os.path.relpath(p,ev), hits)
print('files with hits:', hits_total)