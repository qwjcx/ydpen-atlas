#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Extract readable strings / endpoints from the two native libs inside the .amr.
Input : raw/pkg/libs/arm64-orange/lib{jsapi,business}_ai_camera.so
Output: so_strings.txt (filtered human-readable strings, build paths removed, key ids masked)
        so_endpoints.json (domains / URLs / API paths / protocol keys / JS atoms)
"""
import os, re, json

HERE = os.path.dirname(os.path.abspath(__file__))
LIBS = {
    'libjsapi_ai_camera.so': os.path.join(HERE, 'raw', 'pkg', 'libs', 'arm64-orange', 'libjsapi_ai_camera.so'),
    'libbusiness_ai_camera.so': os.path.join(HERE, 'raw', 'pkg', 'libs', 'arm64-orange', 'libbusiness_ai_camera.so'),
}
KW = re.compile(r'(aicamera|ai_camera|AiCamera|AI_CAMERA|module_init|registerCModule|baseUrl|submitOcr|cropPicture|rotatePicture|getLatestPicture|initPictureDir|takePicture|setCameraOptions|setCameraOptions|setPreviewFormat|setPictureFormat|onTakePictureFinish|onTakepictureFinish|onCameraChange|onCurrentCameraChange|onCameraStartFinish|onFrameVideo|ocr|Ocr|OCR|camera|Camera|cleanUp|tTS|token|http|ws://|wss://|/userdisk|/camera|/zhiyun|/writeserver|keyid|dictpen_keyid|appVersion|client=|imei=|keyfrom|stLevel|userId|imageBase64|ocrPicId|ocrType|requestId)', re.I)
BUILD = re.compile('/data' + '1/' + '|' + '/home/' + 'ydpen/' + '|' + 'workspace/Orange_Package')
def scrub(s):
    if BUILD.search(s):
        return None
    s = re.sub(r'(keyid=)[^&\s]+', r'\1p****', s)
    s = re.sub(r'MEB0[0-9A-Za-z]+', 'MEB0...', s)
    return s

def read_strings(p):
    d = open(p, 'rb').read()
    return [m.group().decode('latin1') for m in re.finditer(rb'[\x20-\x7e]{4,}', d)]

out_lines = []
endpoints = {'libs': {}}
DOMAIN = re.compile(r'[a-z0-9.-]+\.(?:youdao\.com|w3\.org)', re.I)
URL = re.compile(r'(?:https?|wss?)://[^\s"\']{4,200}')

for nm, p in LIBS.items():
    ss = read_strings(p)
    human = []
    seen = set()
    for s in ss:
        if s in seen: continue
        if s.startswith(('_Z', 'ZN', 'NSt', 'St', '__', 'ZNK', 'ZT', 'ZTS')) or 'template' in s or 'basic_string' in s or 'placeholders' in s:
            continue
        if len(s) >= 220: continue
        if not (KW.search(s) or s.startswith(('lib', 'http', '/', '%', 'IMG_'))):
            continue
        s2 = scrub(s)
        if s2 is None or s2 in seen: continue
        seen.add(s2); human.append(s2)
    urls = sorted(set(u.group(0) for s in ss for u in URL.finditer(s)))
    doms = sorted(set(m.group(0) for s in ss for m in DOMAIN.finditer(s)))
    paths = sorted(set(s for s in ss if re.match(r'^/[A-Za-z0-9_.-]+(/[A-Za-z0-9_.-]+)+$', s)))
    params = sorted(set(s for s in ss if re.match(r'^[a-zA-Z_]+=%s$', s) or s in ('dictpen_keyid', 'ocrPicId', 'ocrType', 'imageBase64', 'requestId', 'keyid=pen-correct', 'AI_CAMERA_USING_ARTICLE')))
    endpoints['libs'][nm] = {
        'urls': urls, 'domains': doms,
        'api_paths': [x for x in paths if any(k in x for k in ('/zhiyun', '/writeserver', '/camera'))],
        'params': [scrub(x) for x in params if (scrub(x) or '')],
        'log_markers': [x for x in human if x.startswith(('JSYAiCamera', 'YAiCamera', 'YCcCamera', 'ai_camera', 'YUsbCamera', 'JS_'))],
    }
    out_lines.append('===== %s (ascii4+ %d, filtered %d) =====' % (nm, len(ss), len(human)))
    out_lines.extend('  ' + h for h in human)

# JS-side API paths / bridge literals (from scrubbed atom table)
atp = os.path.join(HERE, 'atom_tables.json')
js_api = []
if os.path.exists(atp):
    at = json.load(open(atp, encoding='utf-8'))
    for m, v in at.items():
        for a in v['atoms']:
            if isinstance(a, str) and (a.startswith('/zhiyun/') or a.startswith('/writeserver/') or a.startswith('/userdisk/')):
                js_api.append([m, a])
endpoints['js_api_paths'] = js_api
endpoints['endpoints'] = [
    {'scheme': 'https', 'host': 'dictpen-server.youdao.com', 'env': 'prod', 'source': 'both libs'},
    {'scheme': 'https', 'host': 'dictpen-server-test.youdao.com', 'env': 'test', 'source': 'both libs'},
    {'scheme': 'https', 'host': 'write-server.youdao.com', 'env': 'prod', 'source': 'libbusiness'},
    {'scheme': 'https', 'host': 'writingai-test.inner.youdao.com', 'env': 'test', 'source': 'libbusiness'},
    {'scheme': 'https', 'host': 'openapi.youdao.com', 'env': 'n/a', 'source': 'libjsapi'},
]
json.dump(endpoints, open(os.path.join(HERE, 'so_endpoints.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
open(os.path.join(HERE, 'so_strings.txt'), 'w', encoding='utf-8').write('\n'.join(out_lines) + '\n')
print('wrote so_strings.txt lines=%d' % len(out_lines))
print('endpoints', json.dumps(endpoints['endpoints'], ensure_ascii=False))