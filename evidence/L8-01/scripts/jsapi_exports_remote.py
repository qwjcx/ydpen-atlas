#!/usr/bin/env python3
import sys, json, hashlib, re
from elftools.elf.elffile import ELFFile
def scan(path):
    data = open(path, 'rb').read()
    elf = ELFFile(open(path, 'rb'))
    dyn = elf.get_section_by_name('.dynsym')
    exported_funcs = []
    for s in dyn.iter_symbols():
        if s['st_info']['type'] == 'STT_FUNC' and isinstance(s['st_shndx'], int) and s['st_shndx'] != 0 and s['st_size'] > 0:
            exported_funcs.append(s.name)
    blob = data.decode('latin1', errors='ignore')
    classes = set()
    for n in exported_funcs:
        for m in re.finditer(r'(\d{1,2})([A-Za-z_][A-Za-z0-9_]*Proxy)', n):
            if int(m.group(1)) == len(m.group(2)):
                classes.add(m.group(2))
    jsproxy = sorted(classes)
    init_mods = sorted([n for n in exported_funcs if 'module_init_jsapis' in n])
    return {
        'sha256': hashlib.sha256(data).hexdigest(), 'bytes': len(data),
        'defined_func_exports': len(exported_funcs),
        'js_proxy_classes': jsproxy,
        'js_proxy_class_count': len(jsproxy),
        'module_init_jsapis_symbols': init_mods,
        'module_init_jsapis_count': len(init_mods),
        'permission_substring_hits_raw': len(re.findall(r'permission', blob.lower())),
        'has_custom_init_jsapis': ('custom_init_jsapis' in blob),
        'has_setAdbEnable': ('setAdbEnable' in blob),
        'has_JSProxyVHuman': ('JSProxyVHuman' in blob),
    }
out = {'core': scan(sys.argv[1]), 'secondary': scan(sys.argv[2])}
print(json.dumps(out, ensure_ascii=False, indent=1))
