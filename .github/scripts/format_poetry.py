#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把 诗词/ 下的 chinese-poetry 原始 JSON 整理为按集划分的纯文本。"""
import glob
import json
import os
import re
import shutil

SRC = '诗词'
IND = '\u3000\u3000'
MAX_CHARS = 12_000_000
CN_NUM = '一二三四五六七八九十'


def safe_load(path):
    try:
        data = open(path, 'rb').read()
    except OSError as e:
        print('  skip', path, e)
        return None
    for enc in ('utf-8-sig', 'gb18030'):
        try:
            return json.loads(data.decode(enc))
        except (UnicodeDecodeError, ValueError):
            continue
    print('  skip unparsable', path)
    return None


def load_records(paths):
    recs = []
    for p in paths:
        j = safe_load(p)
        if isinstance(j, list):
            recs.extend(j)
        elif isinstance(j, dict):
            recs.append(j)
    return recs


def numbered(paths):
    def key(p):
        m = re.search(r'\.(\d+)\.json$', os.path.basename(p))
        return int(m.group(1)) if m else -1
    return sorted(paths, key=key)


def body_lines(r):
    for k in ('paragraphs', 'para', 'content', 'lines'):
        v = r.get(k)
        if isinstance(v, list):
            out = [x.strip() for x in v if isinstance(x, str) and x.strip()]
            if out:
                return out
        elif isinstance(v, str) and v.strip():
            return [s.strip() for s in v.splitlines() if s.strip()]
    return []


def title_of(r):
    for k in ('title', 'chapter', 'rhythmic'):
        v = r.get(k)
        if isinstance(v, str) and v.strip():
            return v.strip()
    return ''


def author_of(r):
    for k in ('author', 'name'):
        v = r.get(k)
        if isinstance(v, str) and v.strip():
            return v.strip()
    return ''


def record_block(r, with_author=False):
    t = title_of(r)
    a = author_of(r)
    b = body_lines(r)
    if not t and not b:
        return None
    out = []
    if t:
        out.append(t + ('\u3000' + a if with_author and a else ''))
    elif a:
        out.append('\u3014' + a + '\u3015')
    for line in b:
        out.append(IND + line)
    pro = r.get('prologue')
    if isinstance(pro, str) and pro.strip():
        out.append(IND + '\u8bd1\u610f\uff1a' + pro.strip())
    notes = r.get('notes')
    if isinstance(notes, list):
        for n in notes:
            if isinstance(n, str) and n.strip():
                out.append(IND + '\u3014\u6ce8\u3015' + n.strip())
    return '\n'.join(out) + '\n'


def write_book(outdir, base, title, blocks, subtitle=''):
    blocks = [b for b in blocks if b and b.strip()]
    total = sum(len(b) for b in blocks)
    nparts = max(1, (total + MAX_CHARS - 1) // MAX_CHARS)
    if nparts == 1:
        head = title + '\n' + (subtitle + '\n' if subtitle else '') + '\n'
        name = base if base.endswith('.txt') else base + '.txt'
        path = os.path.join(outdir, name)
        with open(path, 'w', encoding='utf-8') as f:
            f.write(head + '\n\n'.join(blocks) + '\n')
        print('  %-22s %6.1f MB' % (name, os.path.getsize(path) / 1048576))
        return
    per = total // nparts + 1
    groups, cur, size = [], [], 0
    for b in blocks:
        if cur and size >= per and len(groups) < nparts - 1 and (b.startswith('\u25c6') or size >= per * 3 // 2):
            groups.append(cur)
            cur, size = [], 0
        cur.append(b)
        size += len(b)
    if cur:
        groups.append(cur)
    total_parts = len(groups)
    for i, g in enumerate(groups):
        part = CN_NUM[i] if i < len(CN_NUM) else str(i + 1)
        name = '%s\uff08%s\uff09.txt' % (base, part)
        head = '%s\uff08\u7b2c %d/%d \u90e8\u5206\uff09\n' % (title, i + 1, total_parts)
        if subtitle:
            head += subtitle + '\n'
        path = os.path.join(outdir, name)
        with open(path, 'w', encoding='utf-8') as f:
            f.write(head + '\n' + '\n\n'.join(g) + '\n')
        print('  %-22s %6.1f MB' % (name, os.path.getsize(path) / 1048576))


def author_grouped(records, blocks):
    cur = None
    for r in records:
        a = author_of(r)
        if a and a != cur:
            blocks.append('\u25c6 ' + a)
            cur = a
        b = record_block(r)
        if b:
            blocks.append(b)


def inline_author(records, blocks):
    for r in records:
        b = record_block(r, with_author=True)
        if b:
            blocks.append(b)


def chapter_book(records, blocks):
    for r in records:
        lines = []
        c = (r.get('chapter') or '').strip()
        if c:
            lines.append('\u25c6 ' + c)
        for line in body_lines(r):
            lines.append(IND + line)
        if len(lines) > 1 or c:
            blocks.append('\n'.join(lines))


def walk_sections(node, blocks, root_title=''):
    if isinstance(node, list):
        for x in node:
            walk_sections(x, blocks, root_title)
        return
    if not isinstance(node, dict):
        return
    child = node.get('content')
    has_body = bool(body_lines(node))
    is_section = (isinstance(child, list) and child
                  and all(isinstance(x, (dict, list)) for x in child) and not has_body)
    if is_section:
        h = (node.get('title') or node.get('chapter') or node.get('type') or '').strip()
        if h and h != root_title:
            blocks.append('\u25c6 ' + h)
        walk_sections(child, blocks, root_title)
        return
    b = record_block(node)
    if b:
        blocks.append(b)


def hj_key(p):
    n = os.path.basename(p)
    m = re.search(r'huajianji-(.+)\.json', n)
    k = m.group(1) if m else ''
    if k == '0-preface':
        return 0
    if k.endswith('-juan'):
        x = k.split('-')[0]
        return 10 if x == 'x' else int(x)
    return 99


def main():
    if not os.path.isdir(SRC):
        raise SystemExit('missing ' + SRC)
    tmp = '.poetry_tmp'
    if os.path.isdir(tmp):
        shutil.rmtree(tmp)
    os.makedirs(tmp)
    out = tmp
    print('build', out)

    # 全唐诗 / 全宋诗
    recs = load_records(numbered(glob.glob(os.path.join(SRC, '全唐诗', 'poet.tang.*.json'))))
    blocks = []
    author_grouped(recs, blocks)
    write_book(out, '全唐诗', '全唐诗', blocks, '共 %d 首，按作者排列' % len(recs))

    recs = load_records(numbered(glob.glob(os.path.join(SRC, '全唐诗', 'poet.song.*.json'))))
    blocks = []
    author_grouped(recs, blocks)
    write_book(out, '全宋诗', '全宋诗', blocks, '共 %d 首，按作者排列' % len(recs))

    # 宋词
    recs = load_records(numbered(glob.glob(os.path.join(SRC, '宋词', 'ci.song.*.json'))))
    blocks = []
    author_grouped(recs, blocks)
    write_book(out, '宋词', '宋词', blocks, '共 %d 首，按词人排列' % len(recs))

    # 元曲
    recs = load_records([os.path.join(SRC, '元曲', 'yuanqu.json')])
    blocks = []
    author_grouped(recs, blocks)
    write_book(out, '元曲', '元曲', blocks, '共 %d 首，按作者排列' % len(recs))

    # 花间集
    recs = load_records(sorted(glob.glob(os.path.join(SRC, '五代诗词', 'huajianji', '*.json')), key=hj_key))
    blocks = []
    for i, r in enumerate(recs):
        if i == 0 and (r.get('rhythmic') or '').strip() == '花间集':
            r = dict(r)
            r['title'] = '花间集序'
        b = record_block(r, with_author=True)
        if b:
            blocks.append(b)
    write_book(out, '花间集', '花间集', blocks, '共 %d 首' % len(blocks))

    # 南唐二主词
    recs = load_records([os.path.join(SRC, '五代诗词', 'nantang', 'poetrys.json')])
    blocks = []
    inline_author(recs, blocks)
    write_book(out, '南唐二主词', '南唐二主词', blocks, '共 %d 首' % len(recs))

    # 诗经
    recs = load_records([os.path.join(SRC, '诗经', 'shijing.json')])
    blocks, cur = [], None
    for r in recs:
        key = '·'.join(x for x in ((r.get('chapter') or '').strip(), (r.get('section') or '').strip()) if x) or '诗'
        if key != cur:
            blocks.append('◆ ' + key)
            cur = key
        b = record_block(r)
        if b:
            blocks.append(b)
    write_book(out, '诗经', '诗经', blocks, '共 %d 篇' % len(recs))

    # 楚辞
    recs = load_records([os.path.join(SRC, '楚辞', 'chuci.json')])
    blocks = []
    for r in recs:
        sec = (r.get('section') or '').strip()
        t = title_of(r)
        a = author_of(r)
        disp = t if (not sec or sec == t or t.startswith(sec)) else sec + '·' + t
        lines = [disp + ('　' + a if a else '')]
        for line in body_lines(r):
            lines.append(IND + line)
        notes = r.get('notes')
        if isinstance(notes, list):
            for n in notes:
                if isinstance(n, str) and n.strip():
                    lines.append(IND + '〔注〕' + n.strip())
        blocks.append('\n'.join(lines))
    write_book(out, '楚辞', '楚辞', blocks, '共 %d 篇' % len(recs))

    # 曹操诗集
    recs = load_records([os.path.join(SRC, '曹操诗集', 'caocao.json')])
    blocks = [b for b in (record_block(r) for r in recs) if b]
    write_book(out, '曹操诗集', '曹操诗集', blocks, '共 %d 首' % len(blocks))

    # 纳兰性德
    recs = load_records([os.path.join(SRC, '纳兰性德', '纳兰性德诗集.json')])
    blocks = [b for b in (record_block(r) for r in recs) if b]
    write_book(out, '纳兰性德诗集', '纳兰性德诗集', blocks, '共 %d 首' % len(blocks))

    # 幽梦影
    recs = load_records([os.path.join(SRC, '幽梦影', 'youmengying.json')])
    blocks = []
    for i, r in enumerate(recs, 1):
        c = r.get('content')
        c = c.strip() if isinstance(c, str) else ''
        lines = ['◆ %03d' % i]
        if c:
            lines.append(IND + c)
        for cm in r.get('comment') or []:
            if isinstance(cm, str) and cm.strip():
                lines.append(IND + '〔评〕' + cm.strip())
        blocks.append('\n'.join(lines))
    write_book(out, '幽梦影', '幽梦影', blocks, '共 %d 则' % len(recs))

    # 论语
    recs = load_records([os.path.join(SRC, '论语', 'lunyu.json')])
    blocks = []
    chapter_book(recs, blocks)
    write_book(out, '论语', '论语', blocks, '共 %d 篇' % len(recs))

    # 四书
    for base, fn, title in (('大学', 'daxue.json', '大学'), ('中庸', 'zhongyong.json', '中庸'), ('孟子', 'mengzi.json', '孟子')):
        j = safe_load(os.path.join(SRC, '四书五经', fn))
        recs = j if isinstance(j, list) else [j]
        blocks = []
        chapter_book(recs, blocks)
        write_book(out, base, title, blocks, '')

    # 蒙学
    def walk_root(j, fallback):
        rt = ''
        if isinstance(j, dict):
            rt = (j.get('title') or '').strip()
        blocks = []
        walk_sections(j, blocks, rt or fallback)
        return blocks

    tangshi = safe_load(os.path.join(SRC, '蒙学', 'tangshisanbaishou.json'))
    write_book(out, '唐诗三百首', '唐诗三百首', walk_root(tangshi, '唐詩三百首'), '')

    qianjia = safe_load(os.path.join(SRC, '蒙学', 'qianjiashi.json'))
    write_book(out, '千家诗', '千家诗', walk_root(qianjia, '千家詩'), '')

    shuimo = load_records([os.path.join(SRC, '水墨唐诗', 'shuimotangshi.json')])
    blocks = []
    inline_author(shuimo, blocks)
    write_book(out, '水墨唐诗', '水墨唐诗', blocks, '共 %d 首' % len(shuimo))

    for base, fn, title in (
        ('三字经', 'sanzijing-new.json', '三字经'),
        ('百家姓', 'baijiaxing.json', '百家姓'),
        ('千字文', 'qianziwen.json', '千字文'),
    ):
        j = safe_load(os.path.join(SRC, '蒙学', fn))
        lines = [IND + line for line in body_lines(j)]
        write_book(out, base, title, ['\n'.join(lines)], '')

    for base, fn, title in (
        ('弟子规', 'dizigui.json', '弟子规'),
        ('声律启蒙', 'shenglvqimeng.json', '声律启蒙'),
        ('文字蒙求', 'wenzimengqiu.json', '文字蒙求'),
        ('幼学琼林', 'youxueqionglin.json', '幼学琼林'),
    ):
        j = safe_load(os.path.join(SRC, '蒙学', fn))
        write_book(out, base, title, walk_root(j, title), '')

    # 诗人小传
    def bios(path, base, title):
        recs = safe_load(path)
        if not isinstance(recs, list):
            return
        blocks = []
        for r in recs:
            desc = (r.get('desc') or r.get('description') or '').strip()
            name = (r.get('name') or '').strip()
            if not desc:
                continue
            if not name:
                head, sep, _ = desc.partition('：')
                if sep and len(head) <= 10:
                    name = head
            lines = ['◆ ' + name] if name else []
            lines.append(IND + desc)
            blocks.append('\n'.join(lines))
        write_book(out, base, title, blocks, '共 %d 人' % len(blocks))

    bios(os.path.join(SRC, '全唐诗', 'authors.tang.json'), '唐诗诗人小传', '唐诗诗人小传')
    bios(os.path.join(SRC, '全唐诗', 'authors.song.json'), '宋诗诗人小传', '宋诗诗人小传')
    bios(os.path.join(SRC, '宋词', 'author.song.json'), '宋词作家小传', '宋词作家小传')

    readme = '''# 诗词

纯文本（UTF-8），每个文件对应一部书或一类选集，按朝代/类别整理。

- 全唐诗、全宋诗：按作者分节，诗题在上、诗句缩进。
- 宋词、元曲：按词人/作者分节。
- 花间集、南唐二主词、诗经、楚辞、曹操诗集、纳兰性德诗集：按原书篇目。
- 唐诗三百首、千家诗、水墨唐诗：按体裁分节。
- 论语、大学、中庸、孟子、三字经、百家姓、千字文、弟子规、声律启蒙、文字蒙求、幼学琼林、幽梦影：全文校点。
- 唐诗/宋诗/宋词诗人小传：作者简介。

数据来源：chinese-poetry 开源诗集（MIT），由原始 JSON 整理为分集文本。
'''
    with open(os.path.join(out, 'README.md'), 'w', encoding='utf-8') as f:
        f.write(readme)

    shutil.rmtree(SRC)
    os.rename(tmp, SRC)
    print('done:')
    for n in sorted(os.listdir(SRC)):
        p = os.path.join(SRC, n)
        print('  %8.1f MB  %s' % (os.path.getsize(p) / 1048576, n))
    print('total %.1f MB' % (sum(os.path.getsize(os.path.join(SRC, n)) for n in os.listdir(SRC)) / 1048576))


if __name__ == '__main__':
    main()
