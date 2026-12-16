#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""从 whewgg 文白对照本提取白话，补全并新增史书纯文本。

上游某卷没有译文（或只有梗概）时，保留仓库中该卷已有的译文，避免降级。
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

# 上游译文短于此字数视为缺译，回退到仓库现有译文
MIN_UPSTREAM = 400
# 仓库现有译文短于此字数也视为缺译
MIN_EXISTING = 300

TARGETS = [
    {
        "dir": "data/23元史/现代文",
        "out": "二十四史/元史（白话文）.md",
        "title": "元史（白话文）",
        "expected": 210,
        "mode": "translation",
    },
    {
        "dir": "data/24明史文白/现代文",
        "out": "二十四史/明史（白话文）.md",
        "title": "明史（白话文）",
        "expected": 332,
        "mode": "translation",
    },
    {
        "dir": "data/16旧唐书文白/现代文",
        "out": "二十四史/旧唐书（白话文）.md",
        "title": "旧唐书（白话文）",
        "expected": 200,
        "mode": "translation",
    },
    {
        "dir": "data/25新元史文白/现代文",
        "out": "二十五史补编/新元史（原文）.md",
        "title": "新元史（原文）",
        "expected": 257,
        "mode": "original",
    },
    {
        "dir": "data/25新元史文白/现代文",
        "out": "二十五史补编/新元史（白话文）.md",
        "title": "新元史（白话文）",
        "expected": 257,
        "mode": "translation",
    },
    {
        "dir": "data/26清史稿文白/现代文",
        "out": "清史稿/清史稿（白话文）.md",
        "title": "清史稿（白话文）",
        "expected": 529,
        "mode": "translation",
        "allow_missing": True,
    },
    # —— 以下为二十四史其余各书，缺卷以上游补入、短卷保留仓库原译 ——
    {"dir": "data/03后汉书文白/现代文", "out": "二十四史/后汉书（白话文）.md", "mode": "translation"},
    {"dir": "data/06宋书文白/现代文", "out": "二十四史/宋书（白话文）.md", "mode": "translation"},
    {"dir": "data/07南齐书文白/现代文", "out": "二十四史/南齐书（白话文）.md", "mode": "translation"},
    {"dir": "data/08梁书文白/现代文", "out": "二十四史/梁书（白话文）.md", "mode": "translation"},
    {"dir": "data/09陈书文白/现代文", "out": "二十四史/陈书（白话文）.md", "mode": "translation"},
    {"dir": "data/11北齐书文白/现代文", "out": "二十四史/北齐书（白话文）.md", "mode": "translation"},
    {"dir": "data/12周书文白/现代文", "out": "二十四史/周书（白话文）.md", "mode": "translation"},
    {"dir": "data/13隋书文白/现代文", "out": "二十四史/隋书（白话文）.md", "mode": "translation"},
    {"dir": "data/14南史文白/现代文", "out": "二十四史/南史（白话文）.md", "mode": "translation"},
    {"dir": "data/17新唐书文白/现代文", "out": "二十四史/新唐书（白话文）.md", "mode": "translation"},
    {"dir": "data/18旧五代史/现代文", "out": "二十四史/旧五代史（白话文）.md", "mode": "translation"},
    {"dir": "data/19新五代史/现代文", "out": "二十四史/新五代史（白话文）.md", "mode": "translation"},
    {"dir": "data/20宋史文白/现代文", "out": "二十四史/宋史（白话文）.md", "mode": "translation"},
    {"dir": "data/21辽史/现代文", "out": "二十四史/辽史（白话文）.md", "mode": "translation"},
    {"dir": "data/22金史文白/现代文", "out": "二十四史/金史（白话文）.md", "mode": "translation"},
]

VOLUME_FILE_RE = re.compile(r"^(\d{3})_.*\.md$")

MODERN_CHARS = set("的了是这那们很都也没被让给对从向已经但就才还再又并且")
CLASSICAL_CHARS = set("之乎者也矣焉哉曰其乃遂皆弗未莫诸")
PUNCTUATION = "，。；：、！？：“”‘’（）《》"


def heading_from(path: Path) -> str:
    stem = re.sub(r"^\d{3}_", "", path.stem)
    stem = re.sub(r"^《[^》]+》文白对照·", "", stem)
    stem = re.sub(r"_(?:文白(?:对照)?|译文|白话文?|现代文翻译|现代汉语|en)$", "", stem)
    return stem.replace("_", "·").strip()


def heading_key(text: str) -> str:
    return re.sub(r"[\s·・\.。第卷]", "", text)


def is_heading(line: str) -> bool:
    if line.startswith(("#", "*", "---", "<!--", "△")):
        return True
    return len(line) <= 12 and not any(ch in line for ch in PUNCTUATION)


def modern_score(text: str) -> float:
    size = max(len(text), 1)
    modern = sum(text.count(ch) for ch in MODERN_CHARS) / size
    classical = sum(text.count(ch) for ch in CLASSICAL_CHARS) / size
    return modern - classical


def analyze(text: str) -> tuple[list[str], list[str], str]:
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    marked = [line[1:].strip() for line in lines if line.startswith(">")]
    marked = [line for line in marked if line and line not in {"（本卷完）", "*（本卷完）*", "---"}]
    if marked:
        original = [
            line for line in lines
            if not line.startswith((">", "#", "*", "---", "<!--")) and not is_heading(line)
        ]
        return marked, original, "marked"

    paragraphs = [line for line in lines if not is_heading(line)]
    if not paragraphs:
        return [], [], "empty"
    scores = [modern_score(paragraph) for paragraph in paragraphs]
    modern_ratio = sum(score > 0 for score in scores) / len(paragraphs)

    if modern_ratio >= 0.8:
        return paragraphs, [], "translation-only"
    if modern_ratio >= 0.25:
        even = scores[0::2]
        odd = scores[1::2]
        average = lambda values: sum(values) / max(len(values), 1)
        if average(odd) >= average(even):
            return paragraphs[1::2], paragraphs[0::2], "alternating"
        return paragraphs[0::2], paragraphs[1::2], "alternating-odd"

    translation = [p for p, score in zip(paragraphs, scores) if score > 0]
    original = [p for p, score in zip(paragraphs, scores) if score <= 0]
    return translation, original, "score-fallback"


def load_existing(path: Path) -> dict[str, str]:
    """把仓库现有的白话文件按「## 卷X」切成 {卷标题: 正文}。"""
    if not path.exists():
        return {}
    sections: dict[str, str] = {}
    current: str | None = None
    buffer: list[str] = []
    for line in path.read_text(encoding="utf-8", errors="ignore").splitlines():
        if line.startswith("## "):
            if current is not None:
                sections[heading_key(current)] = "\n".join(buffer).strip()
            current, buffer = line[3:].strip(), []
        elif current is not None:
            buffer.append(line)
    if current is not None:
        sections[heading_key(current)] = "\n".join(buffer).strip()
    return sections


def collapse(text: str) -> str:
    return re.sub(r"\n{3,}", "\n\n", text).strip() + "\n"


def render(title: str, sections: list[tuple[str, str]]) -> str:
    parts = [f"# {title}", ""]
    for heading, body in sections:
        parts.extend([f"## {heading}", "", body, ""])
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
            if VOLUME_FILE_RE.match(path.name):
                files.append(path)
        if not files:
            print(f"{target['out']}: 上游无分卷文件", file=sys.stderr)
            return 1
        numbers = [int(VOLUME_FILE_RE.match(path.name).group(1)) for path in files]
        expected = int(target.get("expected") or max(numbers))
        missing = sorted(set(range(1, expected + 1)) - set(numbers))
        if missing and not target.get("allow_missing"):
            print(f"{target['out']}: 缺卷 {missing}", file=sys.stderr)
            return 1

        output = ROOT / target["out"]
        existing = load_existing(output)

        sections: list[tuple[str, str]] = []
        shortest = sys.maxsize
        mode_counts: dict[str, int] = {}
        fallbacks: list[str] = []
        placeholders: list[str] = []
        kept: list[str] = []
        for path in files:
            text = path.read_text(encoding="utf-8-sig", errors="ignore")
            heading = heading_from(path)
            translation_paras, original_paras, parsed_mode = analyze(text)
            mode_counts[parsed_mode] = mode_counts.get(parsed_mode, 0) + 1
            translation = "\n\n".join(translation_paras)
            original = "\n\n".join(original_paras)
            body = translation if target["mode"] == "translation" else original

            if target["mode"] == "translation" and len(body.strip()) < MIN_UPSTREAM:
                previous = existing.get(heading_key(heading), "")
                if len(previous) >= MIN_EXISTING:
                    body = previous
                    kept.append(path.name)

            if "表略" in text and len(body.strip()) < 20:
                body = "（表略；上游未提供该卷内容）"
                placeholders.append(path.name)
            elif len(body.strip()) < 20:
                if target["mode"] == "translation" and original:
                    body = "（本卷为表，上游暂无白话，以下保留原文）\n\n" + original
                    fallbacks.append(path.name)
                elif target["mode"] == "original" and translation:
                    body = "（原文缺失，上游仅提供白话）\n\n" + translation
                    fallbacks.append(path.name)
                else:
                    body = "（表略；上游未提供该卷内容）"
                    placeholders.append(path.name)
            if len(body.strip()) < 5:
                print(
                    f"{target['out']}: {path.name} 提取内容过短"
                    f"（mode={parsed_mode}, trans={len(translation)}, orig={len(original)}）",
                    file=sys.stderr,
                )
                return 1
            if target["mode"] == "translation" and translation:
                shortest = min(shortest, len(translation))
            sections.append((heading, body))

        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(render(target.get("title") or output.stem, sections),
                          encoding="utf-8", newline="\n")
        note = f"；源缺卷 {missing}" if missing else ""
        print(f"{target['out']}: {len(files)} 卷，{output.stat().st_size / 1048576:.1f} MB{note}")
        print("  解析模式：" + "、".join(f"{key}={value}" for key, value in sorted(mode_counts.items())))
        if kept:
            print(f"  沿用仓库原译 {len(kept)} 卷：" + "、".join(kept[:8]))
        if fallbacks:
            print(f"  原文/白话替代 {len(fallbacks)} 卷：" + "、".join(fallbacks[:10]))
        if placeholders:
            print(f"  表略占位 {len(placeholders)} 卷：" + "、".join(placeholders[:10]))
        if target["mode"] == "translation":
            print(f"  最短卷白话 {shortest} 字")

    return 0


if __name__ == "__main__":
    sys.exit(main())
