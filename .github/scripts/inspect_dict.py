import collections
import json

d = json.load(open('/tmp/w.json', encoding='utf-8-sig'))
ks = list(d)
print('keys', len(ks))
print('file order first 10:', ks[:10])
for k in ['settlement', 'settlements', '-', 'A', 'Abaca', 'abaca', 'Zulu']:
    if k in d:
        print('ENTRY', repr(k), '=>', repr(d[k])[:200])
print('sorted first 15:', sorted(ks, key=lambda x: str(x).lower())[:15])
print('letter dist:', collections.Counter(str(k)[:1] for k in ks).most_common(12))
print('nonletter keys:', [k for k in ks if not any(c.isalpha() for c in str(k))][:20])
print('=== TXT head ===')
print(open('/tmp/w.txt', encoding='utf-8', errors='replace').read()[:2500])
