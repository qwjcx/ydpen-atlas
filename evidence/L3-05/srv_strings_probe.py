import os, sys, re
ROOT = sys.argv[1]  # rootfs_x
LIBS = ['oem/YoudaoDictPen/output/libs/libopencv_core.so.3.4.3','oem/YoudaoDictPen/output/libs/libopencv_imgproc.so.3.4.3','oem/YoudaoDictPen/output/libs/libopencv_imgcodecs.so.3.4.3','oem/YoudaoDictPen/output/libs/libopencv_objdetect.so.3.4.3','usr/lib/libopencv_core.so.3.4.15','usr/lib/libopencv_imgproc.so.3.4.15','usr/lib/libjpeg.so.8.2.2','usr/lib/libpng16.so.16.37.0','usr/lib/libturbojpeg.so.0.2.0','usr/lib/libqrencode.so.4.1.1','usr/lib/libfreetype.so.6.17.4']
pat = re.compile(rb'[\x20-\x7e]{4,}')
KEYS = [b'version', b'opencv', b'libjpeg', b'jpeg-turbo', b'libpng', b'freetype', b'qrencode', b'copyright', b'1.6.', b'generated', b'jasper', b'tiff', b'zlib', b'grfmt']
for rel in LIBS:
    b = open(os.path.join(ROOT, rel), 'rb').read()
    seen = set()
    print('==', rel)
    for m in pat.finditer(b):
        s = m.group(0)
        if len(s) > 160 or s.startswith(b'_Z'): continue
        low = s.lower()
        if not any(k in low for k in KEYS): continue
        t = s.decode('latin-1')
        if t in seen: continue
        seen.add(t)
        if re.match(r'^/[A-Za-z0-9_]+/', t) and ('/modules/' in t or '/src/' in t or '/workspace/' in t): continue  # 构建机绝对路径不入公开证据
        print('   ', t[:150])