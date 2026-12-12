#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""从 luoxuhai/chinese-novel 生成笔记小说 Markdown 系列。"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from add_classic_novels import author_text, clean_html, same_title  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "笔记小说"
MB = 1048576

BOOKS = [
    ("北梦琐言", "resources/其他/北梦琐言", "笔记"),
    ("南村辍耕录", "resources/其他/南村辍耕录", "笔记"),
    ("大唐新语", "resources/其他/大唐新语", "笔记"),
    ("渑水燕谈录", "resources/其他/渑水燕谈录", "笔记"),
    ("广异记", "resources/其他/广异记", "志怪"),
    ("独异志", "resources/其他/独异志", "志怪"),
    ("冥报记", "resources/其他/冥报记", "志怪"),
    ("朝野佥载", "resources/其他/朝野佥载", "笔记"),
    ("西京杂记", "resources/其他/西京杂记", "笔记"),
    ("归田录", "resources/其他/归田录", "笔记"),
    ("明皇杂录", "resources/其他/明皇杂录", "笔记"),
    ("唐摭言", "resources/其他/唐摭言", "笔记"),
    ("本事诗", "resources/其他/本事诗", "诗话"),
    ("因话录", "resources/其他/因话录", "笔记"),
    ("开元天宝遗事", "resources/其他/开元天宝遗事", "笔记"),
    ("茅亭客话", "resources/其他/茅亭客话", "笔记"),
    ("坐花志果", "resources/其他/坐花志果", "志怪"),
    ("桂苑丛谈", "resources/英雄传奇/桂苑丛谈", "笔记"),
    ("仙杂记", "resources/鬼怪神魔/仙杂记", "志怪"),
    ("唐阙史", "resources/其他/唐阙史", "笔记"),
]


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
            (path, catalogues[index] if index < len(catalogues) else f"第 {index + 1} 则")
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
    print(f"{title}: {len(pairs)} 则/节，{size / 1024:.0f} KB，缺文 {missing}")
    return {
        "title": title,
        "author": name,
        "category": category,
        "sections": len(pairs),
        "missing": missing,
        "size": size,
    }


def build_readme(records: list[dict]) -> None:
    rows = []
    for item in records:
        note = "单则" if item["sections"] == 1 else ""
        if item["missing"]:
            note = (note + "；" if note else "") + f"{item['missing']} 节原文缺"
        rows.append(
            f"| {item['title']} | {item['author'] or '—'} | {item['category']} | "
            f"{item['sections']} | [{item['size'] / 1024:.0f} KB](<{item['title']}.md>) | {note} |"
        )
    text = (
        "# 笔记小说\n\n"
        "[← 返回总目录](../README.md)\n\n"
        "唐宋笔记、志怪、史料与诗话选本。多为随笔札记、轶事遗闻，可作正史之外的参读。\n\n"
        "| 书名 | 作者 | 类别 | 条数 | 文件 | 说明 |\n"
        "| --- | --- | --- | ---: | --- | --- |\n"
        + "\n".join(rows)
        + "\n\n## 来源与许可\n\n"
        "- 来源：[luoxuhai/chinese-novel](https://github.com/luoxuhai/chinese-novel) 的 HTML 章节与 `info.json` 目录。\n"
        "- 原文均为公版；整理数据请遵循上游仓库说明。\n"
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
    print(f"total: {len(records)} books, {sum(item['size'] for item in records) / MB:.1f} MB")
    return 0


if __name__ == "__main__":
    sys.exit(main())
