#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""从 luoxuhai/chinese-novel 生成传奇小说 Markdown 系列。"""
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
OUT = ROOT / "传奇小说"
MB = 1048576

BOOKS = [
    ("莺莺传", "resources/传奇小说/莺莺传"),
    ("霍小玉传", "resources/传奇小说/霍小玉传"),
    ("李娃传", "resources/传奇小说/李娃传"),
    ("柳毅传", "resources/传奇小说/柳毅传"),
    ("南柯太守传", "resources/传奇小说/南柯太守传"),
    ("长恨传", "resources/传奇小说/长恨传"),
    ("离魂记", "resources/传奇小说/离魂记"),
    ("无双传", "resources/传奇小说/无双传"),
    ("昆仑奴传", "resources/传奇小说/昆仑奴传"),
    ("红线传", "resources/传奇小说/红线传"),
    ("聂隐娘", "resources/传奇小说/聂隐娘"),
    ("虬髯客传", "resources/传奇小说/虬髯客传"),
    ("谢小娥传", "resources/传奇小说/谢小娥传"),
    ("非烟传", "resources/传奇小说/非烟传"),
    ("灵应传", "resources/传奇小说/灵应传"),
    ("龙城录", "resources/传奇小说/龙城录"),
    ("艳异编", "resources/传奇小说/艳异编"),
    ("艳异编续集", "resources/传奇小说/艳异编续集"),
    ("河东记", "resources/传奇小说/河东记"),
]


def build_book(title: str, directory: Path) -> dict:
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
            (path, catalogues[index] if index < len(catalogues) else f"第 {index + 1} 篇")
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
    print(f"{title}: {len(pairs)} 篇/节，{size / 1024:.0f} KB，缺文 {missing}")
    return {
        "title": title,
        "author": name,
        "sections": len(pairs),
        "missing": missing,
        "size": size,
    }


def build_readme(records: list[dict]) -> None:
    rows = []
    for item in records:
        note = "单篇" if item["sections"] == 1 else ""
        if item["missing"]:
            note = (note + "；" if note else "") + f"{item['missing']} 节原文缺"
        rows.append(
            f"| {item['title']} | {item['author'] or '—'} | {item['sections']} | "
            f"[{item['size'] / 1024:.0f} KB](<{item['title']}.md>) | {note} |"
        )
    text = (
        "# 传奇小说\n\n"
        "[← 返回总目录](../README.md)\n\n"
        "唐传奇与相关传奇小说选本。单篇多为唐代爱情、侠义、志怪名篇；《艳异编》《河东记》为明代编选的传奇总集。\n\n"
        "| 书名 | 作者 | 节数 | 文件 | 说明 |\n"
        "| --- | --- | ---: | --- | --- |\n"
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
    for title, relative in BOOKS:
        directory = source / relative
        if not directory.is_dir():
            print(f"missing source dir: {directory}", file=sys.stderr)
            return 1
        records.append(build_book(title, directory))
    build_readme(records)
    print(f"total: {len(records)} books, {sum(item['size'] for item in records) / MB:.1f} MB")
    return 0


if __name__ == "__main__":
    sys.exit(main())
