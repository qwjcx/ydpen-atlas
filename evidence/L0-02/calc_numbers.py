sectors=61079552
print('total bytes', sectors*512, 'GiB', sectors*512/1024**3, 'KiB', sectors/2)
parts=[('p1',16384,8192),('p2',24576,8192),('p3',32768,8192),('p4',40960,8192),('p5',49152,8192),('p6',57344,65536),('p7',122880,65536),('p8',188416,131072),('p9',319488,5242880),('p10',5562368,5242880),('p11',10805248,524288),('p12',11329536,49749983)]
tot=0
for n,st,sz in parts:
    tot+=sz; print(n, 'start',st,'sectors',sz,'bytes',sz*512,'KiB',sz/2,'MiB',sz/2048,'GiB',sz/2097152)
print('sum sectors',tot,'sum KiB',tot/2,'gap sectors',sectors-tot,'gap KiB',(sectors-tot)/2)
print('p12 blocks*4096', 6218747*4096, 'KiB',6218747*4)
print('p11 blocks*1024', 262144*1024)
print('p12 start end', 11329536+49749983-1)
print('ext4 p12 free GiB', 4556870*4096/1024**3)
print('root 2.2G?', 2621440*1024/1024**3)