import hashlib, os, struct, json, sys
base = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'fw_dump'))
out = []
for name in ['boot_a.img','boot_b.img','recovery.img','uboot_a.img','uboot_b.img','trust_a.img','trust_b.img','misc.img','userdata.img','system_a.img','system_b.img']:
    p = os.path.join(base, name)
    sz = os.path.getsize(p)
    with open(p,'rb') as f:
        head = f.read(4096)
    out.append({'name': name, 'size': sz, 'hex0_64': head[:64].hex()})
    if name.startswith('system'):
        # erofs superblock at offset 1024
        sb = head[1024:1024+128]
        magic = struct.unpack_from('<I', sb, 0)[0]
        out[-1]['erofs_magic'] = hex(magic)
        out[-1]['erofs_sb_blkszbits'] = sb[12]
        out[-1]['erofs_blocks'] = struct.unpack_from('<I', sb, 36)[0]
    if name.startswith('boot') or name == 'recovery.img':
        magic = head[:8]
        out[-1]['magic_ascii'] = magic.decode('latin1')
        if magic == b'ANDROID!':
            ks, kaddr, rs, raddr, ss, saddr, tags_addr, page_size = struct.unpack_from('<8I', head, 8)
            os_ver = struct.unpack_from('<I', head, 40)[0]; patch = struct.unpack_from('<I', head, 44)[0]
            out[-1].update({'kernel_size':ks,'ramdisk_size':rs,'second_size':ss,'page_size':page_size,'os_version_raw':hex(os_ver),'patch_level':hex(patch)})
            cmd = head[64:64+512].split(b'\x00')[0]
            out[-1]['header_cmdline_present'] = bool(cmd)
print(json.dumps(out, indent=1))