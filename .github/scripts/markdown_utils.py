#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把纯文本书籍转换为带标题层级的 Markdown。"""
from __future__ import annotations

import re

NUMBER = r"[0-9〇零一二三四五六七八九十百两]+"
VOLUME_RE = re.compile(rf"^卷\s*(?:第|之)?\s*{NUMBER}")
CHAPTER_RE = re.compile(rf"^第\s*{NUMBER}\s*[回章节卷篇品]")
ENGLISH_HEADING_RE = re.compile(r"^(?:CHAPTER|Chapter)\b")


def is_heading(line: str) -> bool:
    if re.match(r"^#{1,6}\s", line):
        return True
    if VOLUME_RE.match(line):
        return True
    if CHAPTER_RE.match(line):
        return True
    if line.startswith(("◆", "○")):
        return True
    if line.endswith("原文 段译"):
        return True
    if ENGLISH_HEADING_RE.match(line):
        return True
    return False


def clean_heading(line: str) -> str:
    text = re.sub(r"^#{1,6}\s*", "", line).strip()
    if text.startswith(("◆", "○")):
        text = text[1:].strip()
    text = re.sub(r"\s*原文\s*段译$", "", text).strip()
    return text


def to_markdown(title: str, text: str) -> str:
    if not text.strip():
        return ""
    source_lines = text.splitlines()
    base_title = re.sub(r"（[^）]*）$", "", title)
    while source_lines:
        first = source_lines[0].strip()
        if not first:
            source_lines.pop(0)
            continue
        if first in {title, base_title}:
            source_lines.pop(0)
            continue
        break
    lines = [f"# {title}", ""]
    for raw in source_lines:
        line = raw.strip()
        if not line:
            if lines and lines[-1] != "":
                lines.append("")
            continue
        if is_heading(line):
            heading = clean_heading(line)
            if heading:
                lines.extend([f"## {heading}", ""])
            continue
        if line[0] in "#>*-+|":
            line = "\\" + line
        lines.append(line + "  ")
    result = re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip() + "\n"
    return result
