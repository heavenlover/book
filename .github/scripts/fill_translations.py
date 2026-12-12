#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""从 whewgg 文白对照本提取白话，补全并新增史书纯文本。"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

TARGETS = [
    {
        "dir": "data/23元史/现代文",
        "out": "二十四史/元史（白话文）.txt",
        "title": "元史（白话文）",
        "expected": 210,
        "mode": "translation",
    },
    {
        "dir": "data/24明史文白/现代文",
        "out": "二十四史/明史（白话文）.txt",
        "title": "明史（白话文）",
        "expected": 332,
        "mode": "translation",
    },
    {
        "dir": "data/16旧唐书文白/现代文",
        "out": "二十四史/旧唐书（白话文）.txt",
        "title": "旧唐书（白话文）",
        "expected": 200,
        "mode": "translation",
    },
    {
        "dir": "data/25新元史文白/现代文",
        "out": "二十五史补编/新元史（原文）.txt",
        "title": "新元史（原文）",
        "expected": 257,
        "mode": "original",
    },
    {
        "dir": "data/25新元史文白/现代文",
        "out": "二十五史补编/新元史（白话文）.txt",
        "title": "新元史（白话文）",
        "expected": 257,
        "mode": "translation",
    },
    {
        "dir": "data/26清史稿文白/现代文",
        "out": "清史稿/清史稿（白话文）.txt",
        "title": "清史稿（白话文）",
        "expected": 529,
        "mode": "translation",
        "allow_missing": True,
    },
]

VOLUME_FILE_RE = re.compile(r"^(\d{3})_.*\.md$")


def heading_from(path: Path) -> str:
    stem = re.sub(r"^\d{3}_", "", path.stem)
    stem = re.sub(r"_文白(?:对照)?$", "", stem)
    return stem.replace("_", "·").strip()


def extract_translation(text: str) -> tuple[str, int]:
    paragraphs: list[str] = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line.startswith(">"):
            continue
        body = line[1:].strip()
        if not body or body in {"（本卷完）", "*（本卷完）*", "---"}:
            continue
        paragraphs.append(body)
    return "\n\n".join(paragraphs), len(paragraphs)


def extract_original(text: str) -> str:
    paragraphs: list[str] = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        if line.startswith(("#", ">", "---", "<!--", "*（本卷完）")):
            continue
        paragraphs.append(line)
    return "\n\n".join(paragraphs)


def collapse(text: str) -> str:
    return re.sub(r"\n{3,}", "\n\n", text).strip() + "\n"


def render(title: str, sections: list[tuple[str, str, str]], mode: str) -> str:
    parts = [title, ""]
    for heading, translation, original in sections:
        body = translation if mode == "translation" else original
        parts.extend([heading, "", body, ""])
    return collapse("\n".join(parts))


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", default="/tmp/src")
    args = parser.parse_args()
    source = Path(args.source)

    for target in TARGETS:
        directory = source / target["dir"]
        if not directory.is_dir():
            print(f"missing source dir: {directory}", file=sys.stderr)
            return 1
        files: list[Path] = []
        for path in sorted(directory.glob("*.md")):
            match = VOLUME_FILE_RE.match(path.name)
            if match:
                files.append(path)
        numbers = [int(VOLUME_FILE_RE.match(path.name).group(1)) for path in files]
        expected = int(target["expected"])
        missing = sorted(set(range(1, expected + 1)) - set(numbers))
        if missing and not target.get("allow_missing"):
            print(f"{target['out']}: 缺卷 {missing}", file=sys.stderr)
            return 1

        sections: list[tuple[str, str, str]] = []
        shortest = sys.maxsize
        for path in files:
            text = path.read_text(encoding="utf-8-sig", errors="ignore")
            heading = heading_from(path)
            translation, count = extract_translation(text)
            original = extract_original(text)
            body = translation if target["mode"] == "translation" else original
            if len(body) < 20:
                print(f"{target['out']}: {path.name} 提取内容过短", file=sys.stderr)
                return 1
            if target["mode"] == "translation":
                shortest = min(shortest, len(translation))
            sections.append((heading, translation, original))

        output = ROOT / target["out"]
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(render(target["title"], sections, target["mode"]),
                          encoding="utf-8", newline="\n")
        note = f"；源缺卷 {missing}" if missing else ""
        print(f"{target['out']}: {len(files)} 卷，{output.stat().st_size / 1048576:.1f} MB{note}")
        if target["mode"] == "translation":
            print(f"  最短白话段 {shortest} 字")

    return 0


if __name__ == "__main__":
    sys.exit(main())
