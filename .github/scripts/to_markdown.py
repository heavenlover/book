#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把书籍 TXT 统一转换为 Markdown，并同步更新 README 链接。"""
from __future__ import annotations

import re
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from markdown_utils import to_markdown  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
TARGET_DIRS = [
    "二十四史",
    "四大名著与古典小说",
    "经典古籍",
    "诗词",
    "古文骈文",
    "清史稿",
    "二十五史补编",
    "凡尔纳",
]
SERIES_READMES = [f"{directory}/README.md" for directory in TARGET_DIRS]

PROSE_REPLACEMENTS = {
    "README.md": [
        (
            "个人学习使用的古籍、经典与科幻电子书仓库。按系列分目录保存，**顶层目录即系列**；"
            "除「马列经典」为 PDF 外，其余均为 UTF-8 纯文本 / Markdown。",
            "个人学习使用的古籍、经典与科幻电子书仓库。按系列分目录保存，**顶层目录即系列**；"
            "正文均为 UTF-8 Markdown，词典保留 TXT，马列经典为 PDF。",
        ),
        (
            "- **网页阅读**：Markdown（资治通鉴）可直接在线渲染；TXT 建议下载后用本地阅读器打开。",
            "- **网页阅读**：Markdown 可直接在 GitHub 渲染；超大文件建议下载后用本地阅读器打开。",
        ),
    ],
    "二十四史/README.md": [
        ("文件均为 UTF-8 纯文本，书名按通行顺序排列。", "文件均为 UTF-8 Markdown，书名按通行顺序排列。"),
    ],
    "四大名著与古典小说/README.md": [
        ("各一个 UTF-8 TXT，均为原文全本。", "各一个 UTF-8 Markdown，均为原文全本。"),
    ],
    "诗词/README.md": [
        ("整理为分集纯文本（UTF-8）", "整理为分集 Markdown（UTF-8）"),
    ],
    "古文骈文/README.md": [
        ("共 7 部，UTF-8 纯文本。", "共 7 部，UTF-8 Markdown。"),
    ],
}


def convert_books() -> tuple[int, int, int]:
    converted = 0
    before = 0
    after = 0
    for directory in TARGET_DIRS:
        root = ROOT / directory
        if not root.exists():
            continue
        for path in sorted(root.rglob("*.txt")):
            text = path.read_text(encoding="utf-8-sig", errors="ignore")
            before += len(text.encode("utf-8"))
            target = path.with_suffix(".md")
            if not text.strip():
                target.write_text("", encoding="utf-8", newline="\n")
            else:
                target.write_text(to_markdown(path.stem, text), encoding="utf-8", newline="\n")
            after += target.stat().st_size
            path.unlink()
            converted += 1
            if converted % 20 == 0:
                print(f"converted {converted} files...")
    return converted, before, after


def rewrite_links(text: str, protect: list[str] | None = None) -> str:
    placeholders: dict[str, str] = {}
    for index, item in enumerate(protect or []):
        key = f"__PROTECTED_{index}__"
        placeholders[key] = item
        text = text.replace(item, key)
    text = re.sub(r"\.txt(?=[)>])", ".md", text)
    for key, item in placeholders.items():
        text = text.replace(key, item)
    return text


def update_readmes() -> None:
    for relative in ["README.md"] + SERIES_READMES:
        path = ROOT / relative
        if not path.exists():
            continue
        text = path.read_text(encoding="utf-8")
        if relative == "README.md":
            protect = ["词典/韦氏1913.txt", "词典/CC-CEDICT.txt"]
        else:
            protect = []
        text = rewrite_links(text, protect)
        for old, new in PROSE_REPLACEMENTS.get(relative, []):
            text = text.replace(old, new)
        path.write_text(text, encoding="utf-8", newline="\n")
        remaining = len(re.findall(r"\.txt(?=[)>])", text))
        print(f"{relative}: remaining .txt links = {remaining}")


def main() -> int:
    converted, before, after = convert_books()
    update_readmes()
    print(f"converted {converted} books: {before / 1048576:.1f} MB -> {after / 1048576:.1f} MB")
    return 0


if __name__ == "__main__":
    sys.exit(main())
