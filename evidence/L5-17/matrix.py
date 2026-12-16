#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""L5-17 matrix.py — 钩子/宽字符 UI 串/图片引用/原生桥方法矩阵。
用法: python matrix.py <atom_tables.json> <app_root> <out.txt>
"""
import json, sys, os, re, collections

A = json.load(open(sys.argv[1], encoding='utf-8'))
root = sys.argv[2]
out = sys.argv[3]
per = {rel: [s for k, s in v['atoms']] for rel, v in A.items()}
wide = {rel: [s for k, s in v['atoms'] if k == 'W'] for rel, v in A.items()}

L = []
L.append('# L5-17 matrix (replay)')
L.append('')
L.append('## 1. hooks / Vue keys per module (exact atom match)')
hooks = ['onLaunch', 'onShow', 'onHide', 'onDestroy', 'onLoad', 'onUnload', 'onNewOptions', 'beforeVueInstantiate',
         'onCreate', 'onCommand', 'created', 'mounted', 'beforeDestroy', 'computed', 'methods', 'watch',
         'render', 'staticRenderFns', 'mixins', 'components', 'data', 'props']
for h in hooks:
    fs = sorted(rel for rel in per if h in set(per[rel]))
    if fs:
        L.append('  %-22s files(%d): %s' % (h, len(fs), ', '.join(fs)))
L.append('')
L.append('## 1b. per-module atom stats, scopeId and .vue source atoms')
for rel in sorted(per):
    s = set(per[rel])
    scope = sorted(x for x in s if re.fullmatch(r'data-v-[0-9a-f]{8}', x))
    vue = sorted(x for x in s if x.endswith('.vue'))
    L.append('  %-44s atoms=%-4d wide=%-2d scopeIds=%d %s' % (rel, len(per[rel]), len(wide[rel]), len(scope), scope))
    L.append('      vue=%s' % vue)
L.append('')
L.append('## 2. wide-character atoms (UI copy), per module')
for rel in sorted(wide):
    if wide[rel]:
        L.append('  %s: %s' % (rel, ' || '.join(wide[rel])))
L.append('')
L.append('## 3. image literal references vs files on disk')
refs = collections.defaultdict(set)
for rel in per:
    for s in per[rel]:
        for m in re.findall(r'images/[0-9a-f]{32}\.png', s):
            refs[m].add(rel)
disk = set('images/' + f for f in os.listdir(os.path.join(root, 'images')))
L.append('  disk images=%d referenced=%d unreferenced=%d' % (len(disk), len(set(refs) & disk), len(disk - set(refs))))
for m in sorted(set(refs) & disk):
    L.append('  REF %s <- %s' % (m, ','.join(sorted(refs[m]))))
for m in sorted(disk - set(refs)):
    L.append('  UNREF %s' % m)
for m in sorted(set(refs) - disk):
    L.append('  REF-MISSING %s' % m)
L.append('')
L.append('## 4. native bridge method/signal atom matrix (entranceExamSprint)')
names = ['entranceExamSprint', 'getEntranceExamSprint',
         'bookConfig', 'readBookContent', 'getBooks', 'loadSubjects', 'loadSchoolSections', 'loadBookTypes',
         'loadBooks', 'loadBook', 'loadBookContent', 'loadLastUsedBook', 'saveLastUsedBook', 'startDownloadBook',
         'saveLastStudyRecord', 'loadLastStudyRecord', 'cleanUp', 'getBookConfig', 'getBookSubject',
         'loadBookTypesFromServer', 'notifyCleanUpFinish', 'downloadProgress', 'cleanUpFinish', 'initObserver']
for n in names:
    fs = sorted(rel for rel in per if n in set(per[rel]))
    L.append('  %-26s files(%d): %s' % (n, len(fs), ', '.join(fs)))
L.append('')
L.append('## 5. cross-app / navigation atoms')
for a in ['falcon://', 'falcon://8080282263329158/userCenter', '8080272425914438', '8080282263329158', '/wifi', '/unloggedPage', 'navTo', '$service_proxy', 'pmToken', 'userCenter']:
    fs = sorted(rel for rel in per if a in set(per[rel]))
    L.append('  %-44s files(%d): %s' % (a, len(fs), ', '.join(fs)))

open(out, 'w', encoding='utf-8').write('\n'.join(L) + '\n')
print('\n'.join(L[:80]))
print('... lines', len(L))
