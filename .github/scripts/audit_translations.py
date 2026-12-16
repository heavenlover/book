#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""白话本审计：逐书比对原文与白话的字数、标题覆盖与截断特征，产出 TRANSLATION_AUDIT.md。

只看“原文／白话文”成对的书；《资治通鉴》为逐段文白混排，不适用，单独注明。
结果供补译排期使用，不是逐卷定论。
"""
from __future__ import annotations

import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(os.environ.get("BOOK_ROOT") or Path(__file__).resolve().parents[2])
MD_OUT = ROOT / "TRANSLATION_AUDIT.md"
JSON_OUT = ROOT / "translation-audit.json"

CJK_RE = re.compile(r"[\u3400-\u4dbf\u4e00-\u9fff]")
HEADING_RE = re.compile(r"^(#{2,6})\s+(.+?)\s*$")
VOLUME_RE = re.compile(r"^卷\s*(?:第|之)?\s*([0-9〇零一二三四五六七八九十百两]+)")
SKIP_DIRS = {".git", ".github"}
SKIP_FILES = {"README.md", "CATALOG.md", "TRANSLATION_AUDIT.md", "SOURCES.md"}
SENT_END = "。！？…”’』」）)】》〉：:"
TAIL_WINDOW = 400
SHORT_RATIO = 0.60
NEAR_RATIO = 0.85
LONG_RATIO = 2.00
CN_DIGITS = {"〇": 0, "零": 0, "一": 1, "二": 2, "两": 2, "三": 3, "四": 4,
             "五": 5, "六": 6, "七": 7, "八": 8, "九": 9}


def cn_to_int(text: str) -> int:
    total = section = num = 0
    for ch in text:
        if ch.isdigit():
            num = num * 10 + int(ch)
        elif ch in CN_DIGITS:
            num = CN_DIGITS[ch]
        elif ch == "十":
            section += (num or 1) * 10
            num = 0
        elif ch == "百":
            section += (num or 1) * 100
            num = 0
    return total + section + num


def heading_key(heading: str) -> tuple[str, object]:
    """把「卷一百二十」「第12回」「高祖本纪」归一到可比较的键，避免分卷写法差异造成误判。"""
    match = VOLUME_RE.match(heading)
    if match:
        number = cn_to_int(match.group(1))
        if number:
            return ("卷", number)
    plain = re.sub(r"[\s\W_]+", "", heading)
    return ("题", plain[:10])


def load(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="replace")


def cjk_count(text: str) -> int:
    return len(CJK_RE.findall(text))


def heading_list(text: str) -> list[str]:
    heads: list[str] = []
    for line in text.splitlines():
        line = line.strip()
        match = HEADING_RE.match(line)
        if match:
            heads.append(match.group(2))
        elif VOLUME_RE.match(line):
            heads.append(line[:40])
    return heads


def heading_keys(heads: list[str]) -> list[tuple[str, object]]:
    seen: list[tuple[str, object]] = []
    for heading in heads:
        key = heading_key(heading)
        if key not in seen:
            seen.append(key)
    return seen


def truncation(text: str) -> tuple[bool, str]:
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    if not lines:
        return True, "文件为空"
    last = lines[-1]
    if last[-1] not in SENT_END:
        return True, f"末尾停在半句：「{last[-24:]}」"
    if "。" not in text[-TAIL_WINDOW:]:
        return True, f"末尾 {TAIL_WINDOW} 字内无句号"
    return False, ""


def find_original(translated: Path) -> Path | None:
    name = translated.name
    for pattern in ("（白话文）", "（白话）"):
        if pattern not in name:
            return None
        base = name.replace(pattern, "")
        for candidate in (f"{base.replace(Path(base).suffix, '')}（原文）{Path(base).suffix}",
                          f"{base.replace(Path(base).suffix, '')}（原文）.md",
                          base):
            path = translated.parent / candidate
            if path.exists() and path != translated:
                return path
    return None


def audit_pair(translated: Path, original: Path) -> dict:
    t_text = load(translated)
    o_text = load(original)
    t_chars, o_chars = cjk_count(t_text), cjk_count(o_text)
    ratio = round(t_chars / o_chars, 3) if o_chars else None
    t_heads, o_heads = heading_list(t_text), heading_list(o_text)
    t_keys, o_keys = heading_keys(t_heads), heading_keys(o_heads)
    t_set = set(t_keys)
    key_text = {heading_key(h): h for h in o_heads}
    comparable = len(t_heads) >= 3 and len(o_heads) >= 3
    if comparable and o_keys and not (set(o_keys) & t_set):
        comparable = False  # 两套标题完全对不上，判定为分卷体系不同，不报 0% 覆盖率
    missing = [key_text[k] for k in o_keys if k not in t_set] if comparable else []
    coverage = round((len(o_keys) - len(missing)) / len(o_keys) * 100, 1) if comparable and o_keys else None
    cut, cut_note = truncation(t_text)
    if ratio is None:
        status = "无原文可比"
    elif cut and ratio < NEAR_RATIO:
        status = "截断"
    elif ratio < SHORT_RATIO:
        status = "疑似不全"
    elif ratio < NEAR_RATIO:
        status = "偏短"
    elif ratio >= LONG_RATIO:
        status = "偏长"
    else:
        status = "正常"
    if cut:
        note = cut_note
    elif not comparable:
        note = "分卷方式不同，标题不可比"
    elif missing:
        note = f"缺 {len(missing)} 个标题"
    else:
        note = ""
    return {
        "title": re.sub(r"（白话文?）?\.md$", "", translated.name),
        "series": translated.parent.relative_to(ROOT).as_posix(),
        "original": original.relative_to(ROOT).as_posix(),
        "translated": translated.relative_to(ROOT).as_posix(),
        "original_chars": o_chars,
        "translated_chars": t_chars,
        "char_ratio": ratio,
        "missing_chars": max(0, o_chars - t_chars),
        "heading_coverage": coverage,
        "heading_comparable": comparable,
        "missing_headings": missing[:40],
        "missing_heading_count": len(missing),
        "truncated": cut,
        "truncation_note": cut_note,
        "note": note,
        "status": status,
    }


def collect() -> tuple[list[dict], list[str], list[str]]:
    rows: list[dict] = []
    no_original: list[str] = []
    unsupported: list[str] = []
    for dirpath, dirnames, filenames in os.walk(ROOT):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
        for filename in sorted(filenames):
            if not filename.endswith(".md") or filename in SKIP_FILES:
                continue
            if "（白话文）" not in filename and "（白话）" not in filename:
                continue
            path = Path(dirpath) / filename
            if path.stat().st_size == 0:
                continue
            original = find_original(path)
            if original is None:
                no_original.append(path.relative_to(ROOT).as_posix())
                continue
            rows.append(audit_pair(path, original))

    tg = ROOT / "资治通鉴"
    if tg.exists():
        files = sorted(tg.glob("*.md"))
        unsupported.append(f"《资治通鉴》{len(files)} 卷为逐段文白混排，无法按字数比对")

    rows.sort(key=lambda r: ({"截断": 0, "疑似不全": 1, "偏短": 2, "偏长": 3, "无原文可比": 4, "正常": 5}[r["status"]],
                             -r["missing_chars"]))
    return rows, no_original, unsupported


def fmt_wan(chars: int) -> str:
    return f"{chars / 10000:.1f}"


def render(rows: list[dict], no_original: list[str], unsupported: list[str]) -> str:
    counts: dict[str, int] = {}
    for row in rows:
        counts[row["status"]] = counts.get(row["status"], 0) + 1
    need = [r for r in rows if r["status"] in {"截断", "疑似不全", "偏短", "偏长"}]
    total_gap = sum(r["missing_chars"] for r in need)
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%d")

    out = [
        "# 白话本完整度审计",
        "",
        f"> 由 `.github/scripts/audit_translations.py` 自动生成（{stamp}），请勿手工编辑。",
        "> 口径：白话字数 ÷ 原文中文字数（只计汉字）；标题覆盖把「卷一百二十」「第12回」统一为卷次比对，",
        "> 因此分卷写法不同不会误判；截断指白话末尾未收句或末尾 400 字无句号。",
        "",
        "## 总览",
        "",
        f"- 成对受检：{len(rows)} 部（另有 {len(no_original)} 个白话文件找不到原文）",
        f"- 正常：{counts.get('正常', 0)}　偏短：{counts.get('偏短', 0)}　"
        f"疑似不全：{counts.get('疑似不全', 0)}　截断：{counts.get('截断', 0)}　"
        f"偏长待核：{counts.get('偏长', 0)}",
        f"- 待补译字数合计：约 {total_gap / 10000:.1f} 万字",
    ]
    for note in unsupported:
        out.append(f"- 不适用：{note}")

    out += ["", "## 待处理清单（按缺口排序）", "",
            "| 书 | 系列 | 原文万字 | 白话万字 | 字数比 | 标题覆盖 | 状态 | 说明 |",
            "| --- | --- | ---: | ---: | ---: | ---: | --- | --- |"]
    for row in need:
        coverage = "—" if row["heading_coverage"] is None else f"{row['heading_coverage']:.0f}%"
        note = row["note"] or "—"
        ratio = "—" if row["char_ratio"] is None else f"{row['char_ratio'] * 100:.0f}%"
        out.append(
            f"| {row['title']} | {row['series']} | {fmt_wan(row['original_chars'])} | "
            f"{fmt_wan(row['translated_chars'])} | {ratio} | {coverage} | {row['status']} | {note} |"
        )

    out += ["", "## 全部受检书目", "",
            "| 书 | 系列 | 原文万字 | 白话万字 | 字数比 | 状态 |", "| --- | --- | ---: | ---: | ---: | --- |"]
    for row in rows:
        ratio = "—" if row["char_ratio"] is None else f"{row['char_ratio'] * 100:.0f}%"
        out.append(f"| {row['title']} | {row['series']} | {fmt_wan(row['original_chars'])} | "
                   f"{fmt_wan(row['translated_chars'])} | {ratio} | {row['status']} |")

    if no_original:
        out += ["", "## 找不到原文的白话文件", ""]
        out += [f"- `{p}`" for p in no_original]

    out += ["", "## 已知误判来源", "",
            "- 标题比对已把「卷X」「第X回」归一为卷次，仍可能因白话自拟小标题而与原文不匹配，"
            "此时以字数比为准；",
            "- 白话本存在“表略”“上游暂无白话”等占位段时，字数比会偏低但内容并非缺失；",
            "- 字数比 0.85–2.0 视为正常区间：低于 0.6 判“疑似不全”，0.6–0.85 判“偏短”，"
            "高于 2.0 判“偏长”（可能是文白混排或过度铺陈，需人工抽查）。", ""]
    return "\n".join(out)


def main() -> int:
    rows, no_original, unsupported = collect()
    if not rows:
        print("未找到「原文／白话文」成对文件，跳过审计。", file=sys.stderr)
        return 1
    MD_OUT.write_text(render(rows, no_original, unsupported), encoding="utf-8", newline="\n")
    JSON_OUT.write_text(json.dumps({
        "schema": 1,
        "generated_by": ".github/scripts/audit_translations.py",
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "pairs": len(rows),
        "status_counts": {s: sum(1 for r in rows if r["status"] == s)
                          for s in ("正常", "偏短", "疑似不全", "截断", "偏长", "无原文可比")},
        "total_missing_chars": sum(r["missing_chars"] for r in rows
                                   if r["status"] in {"截断", "疑似不全", "偏短"}),
        "books": rows,
        "missing_original": no_original,
    }, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    print(MD_OUT.read_text(encoding="utf-8")[:4000])
    print(f"\n共 {len(rows)} 部成对受检。")
    return 0


if __name__ == "__main__":
    sys.exit(main())