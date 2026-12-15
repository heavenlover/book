#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""从 luoxuhai/chinese-novel 生成古典小说 Markdown 系列。"""
from __future__ import annotations

import argparse
import html
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "古典小说"
MB = 1048576

BOOKS = [
    ("世说新语", "resources/其他/世说新语", "笔记"),
    ("聊斋志异", "resources/鬼怪神魔/聊斋志异", "志怪"),
    ("儒林外史", "resources/谴责公案/儒林外史", "讽刺"),
    ("镜花缘", "resources/鬼怪神魔/镜花缘", "神魔"),
    ("封神演义", "resources/鬼怪神魔/封神演义", "神魔"),
    ("东周列国志", "resources/历史演义/东周列国志", "历史"),
    ("隋唐演义", "resources/历史演义/隋唐演义", "历史"),
    ("说岳全传", "resources/英雄传奇/说岳全传", "英雄"),
    ("官场现形记", "resources/谴责公案/官场现形记", "谴责"),
    ("孽海花", "resources/谴责公案/孽海花", "谴责"),
    ("二十年目睹之怪现状", "resources/谴责公案/二十年目睹之怪现状", "谴责"),
    ("阅微草堂笔记", "resources/鬼怪神魔/阅微草堂笔记", "笔记"),
    ("子不语", "resources/鬼怪神魔/子不语", "志怪"),
    ("搜神记", "resources/鬼怪神魔/搜神记", "志怪"),
    ("三侠五义", "resources/英雄传奇/三侠五义", "侠义"),
    ("小五义", "resources/英雄传奇/小五义", "侠义"),
    ("续小五义", "resources/英雄传奇/续小五义", "侠义"),
    ("济公全传", "resources/鬼怪神魔/济公全传", "神魔"),
    ("儿女英雄传", "resources/英雄传奇/儿女英雄传", "侠义"),
    ("杨家将传", "resources/英雄传奇/杨家将传", "英雄"),
    ("水浒后传", "resources/英雄传奇/水浒后传", "英雄"),
    ("说唐", "resources/历史演义/说唐", "历史"),
    ("醒世姻缘传", "resources/世态人情/醒世姻缘传", "世情"),
    ("海上花列传", "resources/世态人情/海上花列传", "世情"),
    ("品花宝鉴", "resources/世态人情/品花宝鉴", "世情"),
    ("花月痕", "resources/世态人情/花月痕", "世情"),
    ("三遂平妖传", "resources/鬼怪神魔/三遂平妖传", "神魔"),
    ("西游补", "resources/鬼怪神魔/西游补", "神魔"),
    ("后西游记", "resources/鬼怪神魔/后西游记", "神魔"),
    ("东游记", "resources/鬼怪神魔/东游记", "神魔"),
    ("酉阳杂俎", "resources/其他/酉阳杂俎", "笔记"),
    ("宣室志", "resources/其他/宣室志", "志怪"),
    ("夜谭随录", "resources/其他/夜谭随录", "志怪"),
    ("太平广记", "resources/其他/太平广记", "笔记"),
    ("夷坚志", "resources/鬼怪神魔/夷坚志", "志怪"),
    ("施公案", "resources/谴责公案/施公案", "公案"),
    ("彭公案", "resources/谴责公案/彭公案", "公案"),
    ("包公传", "resources/谴责公案/包公传", "公案"),
    ("狄公案", "resources/谴责公案/狄公案", "公案"),
    ("龙图公案", "resources/谴责公案/龙图公案", "公案"),
    ("文明小史", "resources/世态人情/文明小史", "谴责"),
    ("东西晋演义", "resources/历史演义/东西晋演义", "历史"),
    ("西汉演义", "resources/历史演义/西汉演义", "历史"),
    ("南北史演义", "resources/历史演义/南北史演义", "历史"),
    ("五代残唐", "resources/历史演义/五代残唐", "历史"),
    ("英烈传", "resources/其他/英烈传", "历史"),
    ("薛家将", "resources/英雄传奇/薛家将", "英雄"),
    ("薛刚反唐", "resources/英雄传奇/薛刚反唐", "英雄"),
    ("粉妆楼", "resources/英雄传奇/粉妆楼", "英雄"),
    ("荡寇志", "resources/英雄传奇/荡寇志", "英雄"),
    ("万花楼", "resources/英雄传奇/万花楼", "英雄"),
    ("续济公传", "resources/鬼怪神魔/续济公传", "神魔"),
    ("女仙外史", "resources/鬼怪神魔/女仙外史", "神魔"),
    ("绿野仙踪", "resources/鬼怪神魔/绿野仙踪", "神魔"),
    ("今古奇观", "resources/其他/今古奇观", "世情"),
    ("淞隐漫录", "resources/其他/淞隐漫录", "笔记"),
    ("夜雨秋灯录", "resources/世态人情/夜雨秋灯录", "笔记"),
    ("剪灯新话", "resources/世态人情/剪灯新话", "传奇"),
    ("唐语林", "resources/其他/唐语林", "笔记"),
    ("于公案", "resources/谴责公案/于公案", "公案"),
    ("刘公案", "resources/谴责公案/刘公案", "公案"),
    ("海公大红袍全传", "resources/谴责公案/海公大红袍全传", "公案"),
    ("林公案", "resources/谴责公案/林公案", "公案"),
    ("九命奇冤", "resources/谴责公案/九命奇冤", "公案"),
    ("东汉演义", "resources/历史演义/东汉演义", "历史"),
    ("北史演义", "resources/历史演义/北史演义", "历史"),
    ("南史演义", "resources/历史演义/南史演义", "历史"),
    ("隋唐两朝志传", "resources/历史演义/隋唐两朝志传", "历史"),
    ("大宋中兴通俗演义", "resources/历史演义/大宋中兴通俗演义", "历史"),
    ("狄青演义", "resources/历史演义/狄青演义", "历史"),
    ("飞龙全传", "resources/历史演义/飞龙全传", "历史"),
    ("二十四史通俗演义", "resources/历史演义/二十四史通俗演义", "历史"),
    ("山海经", "resources/鬼怪神魔/山海经", "神话"),
    ("南游记", "resources/鬼怪神魔/南游记", "神魔"),
    ("续西游记", "resources/鬼怪神魔/续西游记", "神魔"),
    ("雷峰塔奇传", "resources/鬼怪神魔/雷峰塔奇传", "神魔"),
    ("八仙得道", "resources/鬼怪神魔/八仙得道", "神魔"),
    ("东度记", "resources/鬼怪神魔/东度记", "神魔"),
    ("锋剑春秋", "resources/鬼怪神魔/锋剑春秋", "神魔"),
    ("林兰香", "resources/世态人情/林兰香", "世情"),
    ("型世言", "resources/世态人情/型世言", "世情"),
    ("十二楼", "resources/世态人情/十二楼", "世情"),
    ("西湖二集", "resources/世态人情/西湖二集", "世情"),
    ("好逑传", "resources/世态人情/好逑传", "世情"),
    ("玉娇梨", "resources/世态人情/玉娇梨", "世情"),
    ("平山冷燕", "resources/世态人情/平山冷燕", "世情"),
    ("金云翘传", "resources/世态人情/金云翘传", "世情"),
    ("连城璧", "resources/世态人情/连城璧", "世情"),
    ("连城璧外编", "resources/世态人情/连城璧外编", "世情"),
    ("情史", "resources/世态人情/情史", "世情"),
    ("铁花仙史", "resources/世态人情/铁花仙史", "世情"),
    ("上古秘史", "resources/历史演义/上古秘史", "历史"),
    ("续三国演义", "resources/历史演义/续三国演义", "历史"),
    ("皇清秘史", "resources/历史演义/皇清秘史", "历史"),
    ("五虎征西", "resources/历史演义/五虎征西", "历史"),
    ("五虎平南", "resources/历史演义/五虎平南", "历史"),
    ("开辟演义", "resources/历史演义/开辟演义", "历史"),
    ("周朝秘史", "resources/历史演义/周朝秘史", "历史"),
    ("东汉秘史", "resources/历史演义/东汉秘史", "历史"),
    ("绣云阁", "resources/鬼怪神魔/绣云阁", "神魔"),
    ("女聊斋志异", "resources/鬼怪神魔/女聊斋志异", "志怪"),
    ("唐三藏西游释厄传", "resources/鬼怪神魔/唐三藏西游释厄传", "神魔"),
    ("达摩出身传灯传", "resources/鬼怪神魔/达摩出身传灯传", "神魔"),
    ("升仙传", "resources/鬼怪神魔/升仙传", "神魔"),
    ("金瓶梅", "resources/世态人情/金瓶梅", "世情"),
    ("续金瓶梅", "resources/世态人情/续金瓶梅", "世情"),
    ("九尾龟", "resources/世态人情/九尾龟", "世情"),
    ("红楼复梦", "resources/世态人情/红楼复梦", "世情"),
    ("泪珠缘", "resources/世态人情/泪珠缘", "世情"),
    ("绘芳录", "resources/其他/绘芳录", "世情"),
    ("雪月梅", "resources/其他/雪月梅", "世情"),
    ("两晋秘史", "resources/其他/两晋秘史", "历史"),
    ("梼杌闲评", "resources/其他/梼杌闲评", "历史"),
    ("明代宫闱史", "resources/历史演义/明代宫闱史", "历史"),
    ("隋代宫闱史", "resources/历史演义/隋代宫闱史", "历史"),
    ("野叟曝言", "resources/英雄传奇/野叟曝言", "英雄"),
    ("七剑十三侠", "resources/英雄传奇/七剑十三侠", "侠义"),
    ("后水浒传", "resources/英雄传奇/后水浒传", "英雄"),
    ("笏山记", "resources/英雄传奇/笏山记", "英雄"),
    ("永庆升平前传", "resources/其他/永庆升平前传", "侠义"),
    ("永庆升平后传", "resources/其他/永庆升平后传", "侠义"),
    ("三宝太监西洋记", "resources/其他/三宝太监西洋记", "神魔"),
    ("禅真后史", "resources/历史演义/禅真后史", "神魔"),
    ("九尾狐", "resources/谴责公案/九尾狐", "谴责"),
    ("青楼梦", "resources/世态人情/青楼梦", "世情"),
    ("宋代宫闱史", "resources/历史演义/宋代宫闱史", "历史"),
    ("唐代宫廷艳史", "resources/历史演义/唐代宫廷艳史", "历史"),
    ("清代宫廷艳史", "resources/历史演义/清代宫廷艳史", "历史"),
]


NAV_LABELS = {
    "上一章", "下一章", "上一页", "下一页", "返回目录", "返回书页",
    "章节目录", "加入书签", "推荐本书", "手机阅读", "电脑阅读",
    "章节错误", "点此举报",
}
NAV_MARKERS = tuple(NAV_LABELS)
BAD_MARKERS = ("zj_waps2", "mingqingxiaoshuo", "www.", "http://", "https://")


def is_nav_line(line: str) -> bool:
    compact = re.sub(r"\s+", "", line)
    if not compact:
        return True
    if any(marker in compact for marker in BAD_MARKERS):
        return True
    if compact in NAV_LABELS:
        return True
    if len(compact) <= 30 and any(
        marker in compact for marker in ("章节错误", "点此举报", "加入书签", "推荐本书", "手机阅读", "电脑阅读")
    ):
        return True
    hits = sum(1 for marker in NAV_MARKERS if marker in compact)
    return hits >= 2 and len(compact) <= 40


def clean_html(text: str) -> list[str]:
    text = re.sub(r"(?is)<script\b[^>]*>.*?</script>", "", text)
    text = re.sub(r"(?is)<script\b[^>]*>.*", "", text)
    text = re.sub(r"(?is)<style\b[^>]*>.*?</style>", "", text)
    text = re.sub(r"<!--.*?-->", "", text, flags=re.S)
    text = re.sub(r"(?i)<br\s*/?>", "\n", text)
    text = re.sub(r"(?i)</(?:p|div|h[1-6]|li|tr)>", "\n\n", text)
    text = re.sub(r"(?i)<(?:p|div|h[1-6]|li|tr)[^>]*>", "\n\n", text)
    text = re.sub(r"<[^>]+>", "", text)
    text = html.unescape(text).replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"\\([，。；：、！？])", r"\1", text)
    paragraphs: list[str] = []
    for block in re.split(r"\n\s*\n+", text):
        lines = []
        for raw in block.splitlines():
            line = re.sub(r"[ \t\u3000]+", " ", raw).strip()
            if line and not is_nav_line(line):
                lines.append(line)
        if lines:
            paragraphs.append("  \n".join(lines))
    return paragraphs


def same_title(first: str, title: str) -> bool:
    left = re.sub(r"\s+", "", first)
    right = re.sub(r"\s+", "", title)
    return bool(left and right and (left == right or left in right or right in left))


def author_text(author) -> tuple[str, str]:
    if isinstance(author, dict):
        name = str(author.get("name") or "").strip()
        dynasty = str(author.get("dynasty") or "").strip()
        return name, "" if dynasty in {"", "未知"} else dynasty
    if isinstance(author, (list, tuple)):
        return "、".join(str(item) for item in author), ""
    return str(author or "").strip(), ""


def build_book(title: str, directory: Path, category: str) -> dict:
    info = json.loads((directory / "info.json").read_text(encoding="utf-8"))
    catalogues = info.get("catalogues", [])
    html_files = sorted(
        [path for path in directory.glob("*.html") if path.stem.isdigit()],
        key=lambda path: int(path.stem),
    )
    if len(html_files) == len(catalogues):
        pairs = list(zip(html_files, catalogues))
    elif len(html_files) == len(catalogues) + 1:
        pairs = [(html_files[0], "前言")] + list(zip(html_files[1:], catalogues))
    else:
        pairs = [
            (path, catalogues[index] if index < len(catalogues) else f"第 {index + 1} 章")
            for index, path in enumerate(html_files)
        ]

    parts = [f"# {title}", ""]
    name, dynasty = author_text(info.get("author"))
    if name:
        prefix = f"（{dynasty}）" if dynasty else ""
        parts.extend([f"> 作者：{prefix}{name}", ""])

    missing = 0
    for path, chapter_title in pairs:
        paragraphs = clean_html(path.read_text(encoding="utf-8-sig", errors="ignore"))
        if paragraphs and same_title(paragraphs[0], chapter_title):
            paragraphs = paragraphs[1:]
        if not paragraphs:
            paragraphs = ["（原文缺）"]
            missing += 1
        parts.extend([f"## {chapter_title}", "", "\n\n".join(paragraphs), ""])

    content = re.sub(r"\n{3,}", "\n\n", "\n".join(parts)).strip() + "\n"
    if "zj_waps2" in content:
        raise SystemExit(f"{title}: 仍含 zj_waps2 脚本残留")
    for marker in ("上一章", "下一章", "返回目录"):
        if re.search(rf"(?m)^{marker}\s*$", content):
            raise SystemExit(f"{title}: 仍含导航行 {marker}")
    output = OUT / f"{title}.md"
    output.write_text(content, encoding="utf-8", newline="\n")
    size = output.stat().st_size
    print(f"{title}: {len(pairs)} 节，{size / MB:.2f} MB，缺文 {missing}")
    return {
        "title": title,
        "author": name,
        "dynasty": dynasty,
        "category": category,
        "sections": len(pairs),
        "missing": missing,
        "size": size,
    }


def build_readme(records: list[dict]) -> None:
    rows = []
    for item in records:
        note = []
        if item["title"] in {"世说新语", "聊斋志异"}:
            note.append("另有其他版本，可互校")
        if item["missing"]:
            note.append(f"{item['missing']} 节原文缺")
        rows.append(
            f"| {item['title']} | {item['author'] or '—'} | {item['category']} | "
            f"{item['sections']} | [{item['size'] / 1024:.0f} KB](<{item['title']}.md>) | "
            f"{'；'.join(note) or ''} |"
        )
    text = (
        "# 古典小说\n\n"
        "[← 返回总目录](../README.md)\n\n"
        "以长篇章回小说为主，兼收明清及以前古典小说、笔记与志怪选本。世说新语、聊斋志异在「经典古籍」「四大名著与古典小说」中另有版本，可互校。\n\n"
        "| 书名 | 作者 | 类别 | 节数 | 文件 | 说明 |\n"
        "| --- | --- | --- | ---: | --- | --- |\n"
        + "\n".join(rows)
        + "\n\n## 来源与许可\n\n"
        "- 来源：[luoxuhai/chinese-novel](https://github.com/luoxuhai/chinese-novel) 的 HTML 章节与 `info.json` 目录。\n"
        "- 原文均为公版；整理数据请遵循上游仓库说明。\n"
        "- 章节按原书目录合并为单文件；个别缺文以“（原文缺）”标注。\n"
    )
    (OUT / "README.md").write_text(text, encoding="utf-8", newline="\n")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", default="/tmp/cn")
    args = parser.parse_args()
    source = Path(args.source)
    OUT.mkdir(parents=True, exist_ok=True)
    records = []
    for title, relative, category in BOOKS:
        directory = source / relative
        if not directory.is_dir():
            print(f"missing source dir: {directory}", file=sys.stderr)
            return 1
        records.append(build_book(title, directory, category))
    build_readme(records)
    keep = {f"{title}.md" for title, _, _ in BOOKS} | {"README.md"}
    for path in OUT.glob("*.md"):
        if path.name not in keep:
            path.unlink()
            print(f"清理已移除书目：{path.name}")
    print(f"total: {len(records)} books, {sum(item['size'] for item in records) / MB:.1f} MB")
    return 0


if __name__ == "__main__":
    sys.exit(main())
