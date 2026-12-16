import sys, os, collections
root = sys.argv[1]; out = sys.argv[2]
cnt=collections.Counter(); byt=collections.Counter(); sub=collections.Counter(); subb=collections.Counter(); files_rows=[]
for r,ds,fs in os.walk(root):
    for f in fs:
        p=os.path.join(r,f); rel=os.path.relpath(p,root).replace(os.sep,'/')
        ext=rel.rsplit('.',1)[-1].lower() if '.' in rel.split('/')[-1] else '(noext)'
        top=rel.split('/')[0] if '/' in rel else '(root)'
        cnt[(top,ext)]+=1; byt[(top,ext)]+=os.path.getsize(p)
        if top=='assets':
            parts=rel.split('/')
            key='/'.join(parts[:4]) if len(parts)>4 else '/'.join(parts[:-1])
            sub[key]+=1; subb[key]+=os.path.getsize(p)
        if ext in ('mp3','wav','gif'): files_rows.append((os.path.getsize(p), rel))
L=['L5-19 预设包 2.8.10 资源分布（解包目录重算；analyze_app.py 的补充）','', '[top, ext] count bytes']
for k in sorted(cnt): L.append('%s %d %d' % (str(k), cnt[k], byt[k]))
L+=['', '[assets subdir] count bytes']
for k in sorted(sub, key=lambda x: -sub[x]): L.append('%s %d %d' % (k, sub[k], subb[k]))
L+=['', '[audio/gif files] bytes path']
for sz,rel in sorted(files_rows, key=lambda x:-x[0]): L.append('%d %s' % (sz, rel))
open(out,'w',encoding='utf-8').write('\n'.join(L)+'\n')
print('lines',len(L))
