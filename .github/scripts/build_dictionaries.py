#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""构建 词典/：韦氏 1913（公版）与 CC-CEDICT（CC BY-SA 4.0）。"""
import gzip
import json
import os
import re
import urllib.request

OUT = '词典'
IND = '\u3000\u3000'

WEBSTER_URL = 'https://raw.githubusercontent.com/matthewreagan/WebstersEnglishDictionary/master/dictionary.json'
CEDICT_URLS = [
    'https://www.mdbg.net/chinese/export/cedict/cedict_1_0_ts_utf-8_mdbg.txt.gz',
    'https://www.mdbg.net/chinese/export/cedict/cedict_1_0_ts_utf-8_mdbg.txt',
]


def fetch(url, tries=3):
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (dictionary builder)'})
            with urllib.request.urlopen(req, timeout=300) as r:
                data = r.read()
            print('fetched', len(data), url)
            return data
        except Exception as e:
            last = e
            print('retry', i + 1, url, e)
    raise SystemExit('download failed: %s (%s)' % (url, last))


def clean_lines(text):
    lines = []
    for line in str(text).replace('\r\n', '\n').replace('\r', '\n').split('\n'):
        line = line.strip()
        if line:
            lines.append(IND + line)
    return lines


def build_webster(path):
    data = json.loads(fetch(WEBSTER_URL).decode('utf-8-sig'))
    if not isinstance(data, dict):
        raise SystemExit('unexpected webster json: %s' % type(data))
    blocks = []
    junk = {'-', '--', '------'}
    for word in sorted(data, key=lambda w: (str(w).lower(), str(w))):
        definition = data[word]
        word = str(word).strip()
        if not word or word in junk:
            continue
        if isinstance(definition, list):
            definition = '\n'.join(str(x) for x in definition)
        lines = clean_lines(definition)
        if not lines:
            continue
        blocks.append(word + '\n' + '\n'.join(lines))
    header = (
        '韦氏英语词典（1913）\n\n'
        '共 %d 词条。文本源自 Project Gutenberg eBook #29765（2009 年整理版），\n'
        '由本仓库转换为纯文本，非官方版本。公版作品；Project Gutenberg 许可见\n'
        'https://www.gutenberg.org/policy/license.html\n' % len(blocks)
    )
    with open(path, 'w', encoding='utf-8') as f:
        f.write(header + '\n' + '\n\n'.join(blocks) + '\n')
    print('webster entries', len(blocks), 'size', os.path.getsize(path))
    return len(blocks)


def build_cedict(path):
    raw = None
    for url in CEDICT_URLS:
        try:
            raw = fetch(url, tries=2)
            break
        except SystemExit:
            continue
    if raw is None:
        raise SystemExit('cedict download failed')
    if raw[:2] == b'\x1f\x8b':
        raw = gzip.decompress(raw)
    text = raw.decode('utf-8-sig')
    pat = re.compile(r'^(\S+)\s+(\S+)\s+\[([^\]]*)\]\s+/(.*)/\s*$')
    blocks = []
    skipped = 0
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith('#'):
            continue
        m = pat.match(line)
        if not m:
            skipped += 1
            continue
        trad, simp, pinyin, body = m.groups()
        defs = [d.strip() for d in body.split('/') if d.strip()]
        if not defs:
            continue
        head = simp if simp == trad else '%s（%s）' % (simp, trad)
        if pinyin:
            head += '　[' + pinyin + ']'
        blocks.append(head + '\n' + '\n'.join(IND + d for d in defs))
    header = (
        'CC-CEDICT 英汉词典\n\n'
        '共 %d 条。数据来自 CC-CEDICT（https://cc-cedict.org），\n'
        '以 Creative Commons Attribution-ShareAlike 4.0 International 许可发布，\n'
        '本文件为格式转换版本，同样适用 CC BY-SA 4.0。\n' % len(blocks)
    )
    with open(path, 'w', encoding='utf-8') as f:
        f.write(header + '\n' + '\n\n'.join(blocks) + '\n')
    print('cedict entries', len(blocks), 'skipped lines', skipped, 'size', os.path.getsize(path))
    return len(blocks)


def build_readme(webster_n, cedict_n):
    text = '''# 词典

[← 返回总目录](../README.md)

两部可自由分发的英语词典，均已转换为分条纯文本，便于搜索与离线阅读。

| 词典 | 文件 | 词条 | 类型 | 许可 |
| --- | --- | ---: | --- | --- |
| 韦氏英语词典（1913） | [韦氏1913.txt](<韦氏1913.txt>) | {w:,} | 英英 | 公版（Project Gutenberg #29765） |
| CC-CEDICT | [CC-CEDICT.txt](<CC-CEDICT.txt>) | {c:,} | 英汉 | CC BY-SA 4.0 |

## 排版

- 每个词条首行为词头（CC-CEDICT 含繁体与拼音），释义逐行缩进。
- 文件较大（数十 MB），建议下载后用支持全文搜索的编辑器（VS Code、EmEditor、Notepad++ 等）打开。
- CC-CEDICT 按原库顺序排列，可用「简繁 + 拼音 + 释义」直接搜索中文或英文关键词。

## 来源与许可

- 韦氏词典：Project Gutenberg eBook #29765（*Webster's Unabridged Dictionary*, 1913），公版；本文件为格式转换版，保留 Project Gutenberg 许可声明。
- CC-CEDICT：https://cc-cedict.org ，© CC-CEDICT contributors / MDBG，CC BY-SA 4.0。本文件为格式转换版，再分发请保留署名并以相同许可共享。

> 两部词典均非商业出版物的替代品；如需权威释义与例句，请查阅原版词典。
'''
    text = text.format(w=webster_n, c=cedict_n)
    with open(os.path.join(OUT, 'README.md'), 'w', encoding='utf-8') as f:
        f.write(text)


def main():
    os.makedirs(OUT, exist_ok=True)
    w = build_webster(os.path.join(OUT, '韦氏1913.txt'))
    c = build_cedict(os.path.join(OUT, 'CC-CEDICT.txt'))
    build_readme(w, c)
    for n in sorted(os.listdir(OUT)):
        print('  %.1f MB  %s' % (os.path.getsize(os.path.join(OUT, n)) / 1048576, n))


if __name__ == '__main__':
    main()
