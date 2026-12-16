import json, collections, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
d = json.load(open(os.path.join(HERE, 'amr_scan.json'), encoding='utf-8-sig'))
a = d['apps']
def cnt(keyfn):
    c = collections.Counter()
    for x in a: c.update(keyfn(x))
    return dict(c)
ext = collections.Counter()
for x in a: ext.update(x['cert']['exts'])
props = collections.Counter()
for x in a:
    for k in (x['manifest']['props_keys'] or []): props[k] += 1
summary = {
  'amr_count': len(a),
  'by_base': dict(collections.Counter(x['rel'].rsplit('/',1)[0] for x in a)),
  'amr_total_bytes': sum(x['file_size'] for x in a),
  'zip_members_total': sum(x['zip']['members'] for x in a),
  'zip_members_min_max': [min(x['zip']['members'] for x in a), max(x['zip']['members'] for x in a)],
  'zip_all_deflate': all(x['zip']['compression_types'] == [8] for x in a),
  'zip_create_system_unix': all(x['zip']['create_system'] == [3] for x in a),
  'zip_zip64_any': any(x['zip']['zip64'] for x in a),
  'zip_dup_names_any': any(x['zip']['dup_names'] for x in a),
  'zip_abs_or_dotdot_any': any(x['zip']['abs_or_dotdot'] for x in a),
  'zip_backslash_any': any(x['zip']['has_backslash'] for x in a),
  'zip_testzip_bad_any': any(x['zip'].get('testzip_bad') for x in a),
  'zip_comment_len_total': sum(x['zip']['comment_len'] for x in a),
  'manifest_present': sum(1 for x in a if 'manifest' in x),
  'appid_match_filename': sum(1 for x in a if x['manifest']['appid_match_file']),
  'appid_len16': sum(1 for x in a if len(x['appid_file']) == 16),
  'appid_prefix': dict(collections.Counter(x['appid_file'][:3] for x in a)),
  'manifest_version': dict(collections.Counter(x['manifest']['version'] for x in a)),
  'manifest_quickjs': dict(collections.Counter(json.dumps(x['manifest']['quickjs'], sort_keys=True) for x in a)),
  'manifest_meta': dict(collections.Counter(json.dumps(x['manifest']['meta'], sort_keys=True) for x in a)),
  'icon_present': sum(1 for x in a if x['manifest']['icon']),
  'icon_values': dict(collections.Counter(str(x['manifest']['icon']) for x in a)),
  'top_level_keysets': dict(collections.Counter(','.join(x['manifest']['keys']) for x in a)),
  'cert_entries_total': sum(x['cert']['count'] for x in a),
  'cert_entries_min_max': [min(x['cert']['count'] for x in a), max(x['cert']['count'] for x in a)],
  'cert_size_sum': sum(x['cert']['size_sum'] for x in a),
  'cert_ext_totals': dict(ext.most_common()),
  'cert_entry_keysets': sorted(set(json.dumps(x['cert']['entry_keysets']) for x in a)),
  'cert_md5_wellformed_total': sum(x['cert']['md5_wellformed'] for x in a),
  'cert_missing_in_zip_total': sum(x['coverage']['cert_missing_count'] for x in a),
  'zip_members_not_in_cert_total': sum(x['coverage']['zip_extra_count'] for x in a),
  'zip_members_not_in_cert_names': dict(collections.Counter(n for x in a for n in x['coverage']['zip_members_not_in_cert'])),
  'verify_ok_total': sum(x['verify']['ok_count'] for x in a),
  'verify_size_mismatch_total': sum(x['verify']['size_mismatch_count'] for x in a),
  'verify_md5_mismatch_total': sum(x['verify']['md5_mismatch_count'] for x in a),
  'members_eq_cert_plus_2': sum(1 for x in a if x['zip']['members'] == x['cert']['count'] + 2),
  'members_eq_cert_plus_1': sum(1 for x in a if x['zip']['members'] == x['cert']['count'] + 1),
  'props_key_frequency': dict(props.most_common()),
  'addDesktop_key_count_min_max': [min(x['manifest']['addDesktop']['keys'] for x in a), max(x['manifest']['addDesktop']['keys'] for x in a)],
  'photo_reading': next({'appid': x['appid_file'], 'file_size': x['file_size'], 'sha256': x['sha256'], 'zip_members': x['zip']['members'], 'cert_count': x['cert']['count'], 'verify_ok': x['verify']['ok_count'], 'appName': x['manifest']['appName'], 'version': x['manifest']['version'], 'cert_exts': x['cert']['exts'], 'zip_extra': x['coverage']['zip_members_not_in_cert']} for x in a if x['appid_file'] == '8001735023580768'),
}
with open(os.path.join(HERE, 'summary.json'), 'w', encoding='utf-8') as f:
    json.dump(summary, f, ensure_ascii=False, indent=1)
with open(os.path.join(HERE, 'amr_table.tsv'), 'w', encoding='utf-8', newline='') as f:
    f.write('appid\tappName\tversion\tbytes\tsha256\tmembers\tcert_entries\tcert_matched\textra_not_in_cert\tbase\n')
    for x in a:
        f.write('%s\t%s\t%s\t%d\t%s\t%d\t%d\t%d\t%s\t%s\n' % (x['appid_file'], x['manifest']['appName'], x['manifest']['version'], x['file_size'], x['sha256'], x['zip']['members'], x['cert']['count'], x['verify']['ok_count'], ','.join(x['coverage']['zip_members_not_in_cert']), x['rel'].rsplit('/',1)[0]))
print(json.dumps({k: summary[k] for k in ['amr_count','amr_total_bytes','zip_members_total','cert_entries_total','verify_ok_total','verify_size_mismatch_total','verify_md5_mismatch_total','zip_members_not_in_cert_total']}, ensure_ascii=False))
