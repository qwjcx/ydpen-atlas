import glob, os
p=os.environ['ROOTFS_X'] + '/oem/YoudaoDictPen/output/tts/Fontsyd/model/cn_youxiaopi/npu_voc140_cn_youxiaopi_24k_float16_20240605.rknn'
d=open(p,'rb').read()
print('len',len(d),'head',d[:64].hex())
for kw in [b'attrs', b'RKNN', b'compiler']:
    i=d.find(kw); print(kw, i)
i=d.find(b'attrs')
print(repr(d[max(0,i-200):i+1500]))