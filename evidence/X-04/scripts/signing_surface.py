#!/usr/bin/env python3
# X-04 signing/trust-material surface (read-only, public-material only). Usage: python3 signing_surface.py <rootfs_dir> -> JSON on stdout
import os, re, sys, json, hashlib, base64, zipfile, subprocess, collections
root = sys.argv[1]
def sha(b): return hashlib.sha256(b).hexdigest()
out = {}
elf_scanned = 0
unreadable = []
# 1) CA bundles
bundles = []
for rel in ('etc/ssl/certs/ca-certificates.crt', 'oem/YoudaoDictPen/output/libs/cacert.pem'):
    p = os.path.join(root, rel)
    if os.path.isfile(p):
        b = open(p, 'rb').read()
        bundles.append({'path': rel, 'bytes': len(b), 'sha256': sha(b), 'cert_begin_count': b.count(b'BEGIN CERTIFICATE')})
out['ca_bundles'] = bundles
# 2) public key + refs from ELF strings (scan)
refs = collections.defaultdict(set)
needles = {'etc/pubkey.pem': b'pubkey.pem', 'etc/ssl/certs/ca-certificates.crt': b'ca-certificates.crt', 'oem/YoudaoDictPen/output/libs/cacert.pem': b'cacert.pem'}
for dp, dn, fn in os.walk(root):
    for n in fn:
        p = os.path.join(dp, n)
        if os.path.islink(p): continue
        rel = os.path.relpath(p, root).replace(os.sep, '/')
        try:
            with open(p, 'rb') as f:
                if f.read(4) != b'\x7fELF': continue
                d = f.read()
        except OSError as e:
            unreadable.append([rel, type(e).__name__]); continue
        elf_scanned += 1
        for key, nd in needles.items():
            if nd in d: refs[key].add(rel)
out['path_string_refs_in_elf'] = {k: sorted(v) for k, v in refs.items()}
pk = os.path.join(root, 'etc/pubkey.pem')
if os.path.isfile(pk):
    b = open(pk, 'rb').read()
    txt = b.decode('latin1')
    body = ''.join(l for l in txt.splitlines() if l and not l.startswith('-----'))
    der = base64.b64decode(body)
    info = {'path': 'etc/pubkey.pem', 'bytes': len(b), 'sha256': sha(b), 'pem_label': next((l.strip('-') for l in txt.splitlines() if l.startswith('-----')), None), 'der_bytes': len(der), 'der_head_hex': der[:16].hex(), 'referenced_by_elf': sorted(refs.get('etc/pubkey.pem', []))}
    try:
        r = subprocess.run(['openssl', 'pkey', '-pubin', '-in', pk, '-text', '-noout'], capture_output=True, text=True)
        m = re.search(r'Public-Key:\s*\((\d+) bit\)', r.stdout)
        info['openssl_key_type'] = 'RSA' if 'RSA' in r.stdout or 'Modulus' in r.stdout else (r.stdout.splitlines()[0][:40] if r.stdout else None)
        info['openssl_bits'] = int(m.group(1)) if m else None
    except Exception as e:
        info['openssl_error'] = str(e)[:80]
    out['public_key'] = info
# 3) ssh host keys (presence/size only; contents never read into output)
sh = os.path.join(root, 'etc/ssh')
keys = []
if os.path.isdir(sh):
    for n in sorted(os.listdir(sh)):
        if n.startswith('ssh_host'):
            st = os.stat(os.path.join(sh, n))
            keys.append({'name': n, 'bytes': st.st_size, 'is_private': not n.endswith('.pub')})
out['ssh_host_keys'] = {'count_private': sum(1 for k in keys if k['is_private']), 'count_public': sum(1 for k in keys if not k['is_private']), 'items': keys, 'contents_exported': False}
# 4) ssl private dir, apk files
sp = os.path.join(root, 'etc/ssl/private')
out['etc_ssl_private_entries'] = len(os.listdir(sp)) if os.path.isdir(sp) else None
apk = 0; apkish = 0
for dp, dn, fn in os.walk(root):
    for n in fn:
        if n.lower().endswith('.apk'): apk += 1
out['apk_files'] = apk
# 5) preset .amr manifest signing-related fields
keys_union = collections.Counter(); sigish = 0; cert_sample = None; nman = 0; certkinds = collections.Counter()
for base in ('etc/miniapp/resources/presetpkgs', 'oem/secondary/etc/miniapp/resources/presetpkgs'):
    d = os.path.join(root, base)
    if not os.path.isdir(d): continue
    for n in sorted(os.listdir(d)):
        if not n.endswith('.amr'): continue
        try:
            z = zipfile.ZipFile(os.path.join(d, n)); mf = json.loads(z.read('manifest.json')); nman += 1
            for k in mf.keys(): keys_union[k] += 1
            if any(k.lower() in ('signature', 'sign', 'sig', 'signatureinfo') for k in mf.keys()): sigish += 1
            cert = mf.get('cert') or {}
            if cert and cert_sample is None:
                k0 = next(iter(cert)); cert_sample = {'entry_key': k0, 'value_keys': sorted(cert[k0].keys())}
            for v in cert.values():
                if isinstance(v, dict): certkinds[','.join(sorted(v.keys()))] += 1
        except Exception:
            continue
out['amr_presets'] = {'manifests': nman, 'top_level_keys': dict(keys_union), 'manifests_with_signature_like_key': sigish, 'cert_value_key_sets': dict(certkinds), 'cert_entry_sample': cert_sample}
# 6) FIT-related cross-ref + misc signatures in u-boot strings
out['notes'] = ['FIT signature subnodes and AVB footer probe: see 04_fit_images.json', 'SSH host key contents intentionally not read/exported']
out['elf_scanned'] = elf_scanned
out['unreadable'] = unreadable
print(json.dumps(out, ensure_ascii=False, indent=1))
