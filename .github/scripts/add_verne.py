#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成凡尔纳系列：鲁迅早期译本 + Project Gutenberg 英文公版全本。"""
from __future__ import annotations

import argparse
import html
import re
import sys
import urllib.request
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from markdown_utils import to_markdown  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "凡尔纳"
MB = 1024 * 1024

CHINESE_BOOKS = [
    {
        "title": "月界旅行（鲁迅译）",
        "source_title": "De la Terre à la Lune",
        "preface": "科学小说月界旅行辨言",
        "keywords": [
            "悲太平", "搜新地", "巴比堪", "喻星使", "闻决议", "觅石丘",
            "祝成功", "温素互和", "侠男儿", "空山觅友", "羡逍遥", "新实验",
            "防蛮族", "纵诡辩",
        ],
        "note": "鲁迅 1903 年据日译本转译，14 回，节译",
    },
    {
        "title": "地底旅行（鲁迅译）",
        "source_title": "Voyage au centre de la Terre",
        "preface": None,
        "keywords": [
            "奇书照眼", "割爱情", "助探险", "拚生命", "假光明", "痛哭无人乡",
            "泛巨海", "大声出水", "掷磁针", "埋爆药", "秉热潮", "返故乡",
        ],
        "note": "鲁迅 1906 年据日译本转译，12 回，节译",
    },
]

GUTENBERG_BOOKS = [
    (103, "八十天环游地球", "Around the World in Eighty Days"),
    (164, "海底两万里", "Twenty Thousand Leagues under the Sea"),
    (1268, "神秘岛", "The Mysterious Island"),
    (18857, "地心游记", "A Journey to the Centre of the Earth"),
    (83, "从地球到月球·环绕月球", "From the Earth to the Moon; and Round the Moon"),
    (2083, "格兰特船长的儿女", "In Search of the Castaways"),
    (3526, "气球上的五星期", "Five Weeks in a Balloon"),
    (1353, "太阳系历险记", "Off on a Comet"),
    (1842, "米歇尔·斯特罗戈夫", "Michael Strogoff"),
]


def clean_lines(path: Path) -> list[str]:
    text = path.read_text(encoding="utf-8-sig", errors="ignore")
    text = html.unescape(text)
    text = re.sub(r"\s*span\b[^>]*>", " ", text)
    text = re.sub(r"<[^>]+>", "", text)
    lines: list[str] = []
    for raw in text.splitlines():
        line = re.sub(r"[ \t\u3000]+", " ", raw).strip()
        if not line:
            continue
        if "广平识" in line:
            break
        lines.append(line)
    return lines


def collapse(text: str) -> str:
    return re.sub(r"\n{3,}", "\n\n", text).strip() + "\n"


def find_chapter(directory: Path, keyword: str) -> Path:
    matches = [path for path in directory.glob("*.txt") if keyword in path.name]
    if len(matches) != 1:
        raise SystemExit(f"chapter match failed: {keyword} -> {[p.name for p in matches]}")
    return matches[0]


def build_chinese(source: Path) -> tuple[str, list[tuple[str, int]]]:
    directory = source / "public/books/luxun/第11卷"
    if not directory.is_dir():
        raise SystemExit(f"missing source dir: {directory}")
    written: list[tuple[str, int]] = []
    for book in CHINESE_BOOKS:
        parts = [f"# {book['title']}", ""]
        if book["preface"]:
            preface = find_chapter(directory, book["preface"])
            lines = clean_lines(preface)
            if len(lines) < 2:
                raise SystemExit(f"empty preface: {preface.name}")
            parts.extend([f"## {lines[0]}", "", "\n\n".join(lines[1:]), ""])
        for keyword in book["keywords"]:
            path = find_chapter(directory, keyword)
            lines = clean_lines(path)
            if len(lines) < 2:
                raise SystemExit(f"empty chapter: {path.name}")
            parts.extend([f"## {lines[0]}", "", "\n\n".join(lines[1:]), ""])
        output = OUT / f"{book['title']}.md"
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(collapse("\n".join(parts)), encoding="utf-8", newline="\n")
        written.append((output.name, output.stat().st_size))
        print(f"{output.name}: {len(book['keywords'])} 回，{output.stat().st_size / 1024:.0f} KB")
    return str(directory), written


def fetch_gutenberg(ebook_id: int) -> str:
    urls = [
        f"https://www.gutenberg.org/cache/epub/{ebook_id}/pg{ebook_id}.txt",
        f"https://www.gutenberg.org/files/{ebook_id}/{ebook_id}-0.txt",
        f"https://www.gutenberg.org/files/{ebook_id}/{ebook_id}.txt",
    ]
    last_error: Exception | None = None
    for url in urls:
        try:
            request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (book archive)"})
            with urllib.request.urlopen(request, timeout=180) as response:
                data = response.read()
            return data.decode("utf-8-sig")
        except Exception as exc:  # noqa: BLE001
            last_error = exc
            print(f"retry {ebook_id}: {url} ({exc})", file=sys.stderr)
    raise SystemExit(f"download failed: {ebook_id} ({last_error})")


def build_english() -> list[tuple[str, int]]:
    written: list[tuple[str, int]] = []
    for ebook_id, chinese_title, _english_title in GUTENBERG_BOOKS:
        text = fetch_gutenberg(ebook_id).replace("\r\n", "\n").replace("\r", "\n")
        output = OUT / f"{chinese_title}（英文公版）.md"
        output.write_text(to_markdown(f"{chinese_title}（英文公版）", text),
                          encoding="utf-8", newline="\n")
        written.append((output.name, output.stat().st_size))
        print(f"{output.name}: Gutenberg #{ebook_id}，{output.stat().st_size / MB:.1f} MB")
    return written


def build_readme(chinese: list[tuple[str, int]], english: list[tuple[str, int]]) -> None:
    sizes = dict(chinese + english)
    rows = []
    for book in CHINESE_BOOKS:
        name = f"{book['title']}.md"
        rows.append(
            f"| {book['title'].replace('（鲁迅译）', '')} | {book['source_title']} | "
            f"鲁迅译 | [{sizes[name] / 1024:.0f} KB](<{name}>) | {book['note']} |"
        )
    for ebook_id, chinese_title, english_title in GUTENBERG_BOOKS:
        name = f"{chinese_title}（英文公版）.md"
        rows.append(
            f"| {chinese_title} | {english_title} | 英文公版 | "
            f"[{sizes[name] / MB:.1f} MB](<{name}>) | Gutenberg #{ebook_id} |"
        )
    text = (
        "# 凡尔纳\n\n"
        "[← 返回总目录](../README.md)\n\n"
        "儒勒·凡尔纳（Jules Verne，1828–1905）科幻小说。中文两种为鲁迅 1903/1906 年早期译本，"
        "据日译本转译并有删节；其余为 Project Gutenberg 英文公版全本。\n\n"
        "| 书名 | 原名 | 版本 | 文件 | 说明 |\n"
        "| --- | --- | --- | --- | --- |\n"
        + "\n".join(rows)
        + "\n\n## 来源与许可\n\n"
        "- 鲁迅译本：取自 [react-laravel/dogeow](https://github.com/react-laravel/dogeow) 收录的《鲁迅译文全集》电子文本。"
        "鲁迅 1936 年逝世，译本已进入公有领域。\n"
        "- 英文版：Project Gutenberg，保留原书版权页与许可说明；请遵循 Project Gutenberg 的使用条款。\n"
        "- 鲁迅译本为早期节译/改作，不是全译本；需要完整情节可读英文公版全本。\n"
        "- 原文与鲁迅译本公版；英文版按 Project Gutenberg 许可。\n"
    )
    (OUT / "README.md").write_text(text, encoding="utf-8", newline="\n")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", default="/tmp/dog")
    args = parser.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    chinese = build_chinese(Path(args.source))[1]
    english = build_english()
    build_readme(chinese, english)
    print(f"total: {len(chinese) + len(english)} books, "
          f"{sum(size for _, size in chinese + english) / MB:.1f} MB")
    return 0


if __name__ == "__main__":
    sys.exit(main())
