import json
import os
import urllib.request

d = json.load(open('/tmp/w.json', encoding='utf-8-sig'))
susp = []
for k, v in d.items():
    if not isinstance(v, str):
        continue
    s = v.rstrip()
    if s.endswith('Specifically: -') or s.endswith('Specifically: --') or s.endswith(': -') or s.endswith(':-'):
        susp.append(k)
print('suspicious truncated entries:', len(susp))
print(susp[:20])
print('dash keys:', {k: len(d[k]) for k in ['-', '--', '------'] if k in d})
print('dash content head:', repr(d.get('-', ''))[:200])
print('settlement:', repr(d.get('settlement'))[:200])

# compare another source
tok = os.environ.get('TOKEN', '')
req = urllib.request.Request(
    'https://api.github.com/repos/ssvivian/WebstersDictionary',
    headers={'Authorization': 'Bearer ' + tok, 'User-Agent': 'qoder'})
meta = json.load(urllib.request.urlopen(req, timeout=60))
branch = meta['default_branch']
print('ssvivian branch', branch, 'size KB', meta['size'])
req = urllib.request.Request(
    'https://api.github.com/repos/ssvivian/WebstersDictionary/git/trees/%s?recursive=1' % branch,
    headers={'Authorization': 'Bearer ' + tok, 'User-Agent': 'qoder'})
t = json.load(urllib.request.urlopen(req, timeout=60))
for x in t['tree']:
    if x['type'] == 'blob':
        print('  %.1f MB %s' % (x.get('size', 0) / 1048576, x['path']))
