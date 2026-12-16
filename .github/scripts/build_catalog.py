#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成 catalog.json 与 CATALOG.md：逐文件统计、格式分布、白话本缺卷。"""
from __future__ import annotations

import hashlib
import json
import os
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SKIP_DIRS = {".git", ".github"}
SKIP_NAMES = {"catalog.json", "CATALOG.md", "SOURCES.md", "TRANSLATION_AUDIT.md", "translation-audit.json",
              ".gitattributes", ".gitignore", ".gitkeep"}
MB = 1024 * 1024

SERIES_ORDER = [
    "二十四史",
    "四大名著与古典小说",
    "古典小说",
    "传奇小说",
    "笔记小说",
    "历史典籍",
    "资治通鉴",
    "马列经典",
    "经典古籍",
    "诗词",
    "词典",
    "清史稿",
    "二十五史补编",
    "古文骈文",
    "凡尔纳",
    "外国史",
    "其他单册",
]

SERIES_META = {
    "二十四史": {
        "description": "二十四部纪传体正史，原文与白话文",
        "source": "hunterhug、chtxt、殆知阁、《二十四史全译》文本；元史/明史/旧唐书白话据 whewgg 文白对照本补全",
        "license": "原文公版；白话译文版权归原译者与出版方",
    },
    "四大名著与古典小说": {
        "description": "四大名著、聊斋志异、三言二拍",
        "source": "hunterhug 整理本",
        "license": "原文公版；点校/整理本可能有权利",
    },
    "古典小说": {
        "description": "以长篇章回小说为主，兼收笔记、志怪与公案",
        "source": "luoxuhai/chinese-novel HTML 章节",
        "license": "原文公版；整理数据请遵循上游说明",
    },
    "传奇小说": {
        "description": "唐传奇与传奇小说选本 19 部",
        "source": "luoxuhai/chinese-novel HTML 章节",
        "license": "原文公版；整理数据请遵循上游说明",
    },
    "笔记小说": {
        "description": "唐宋笔记、志怪、史料与诗话 20 部",
        "source": "luoxuhai/chinese-novel HTML 章节",
        "license": "原文公版；整理数据请遵循上游说明",
    },
    "历史典籍": {
        "description": "编年、纪事本末、纲目、别史、政书、诏令、地理、目录与史评原文（部分附白话）",
        "source": "Kanripo 漢籍リポジトリ（四部丛刊/文渊阁四库全书底本）",
        "license": "原文公版；整理数据请遵循上游说明",
    },
    "资治通鉴": {
        "description": "294 卷文白对照 Markdown",
        "source": "公开整理的《资治通鉴》原文与白话译本",
        "license": "原文公版；白话译文版权归原译者与出版方",
    },
    "马列经典": {
        "description": "列宁、马恩、斯大林全集扫描 PDF",
        "source": "上游马列著作仓库",
        "license": "版权归原出版方；仅个人学习",
    },
    "经典古籍": {
        "description": "chtxt 精校繁体公版古籍，按经史子集分类",
        "source": "bgc2017/chtxt",
        "license": "公版古籍；精校整理本请遵循上游说明",
    },
    "诗词": {
        "description": "全唐诗、全宋诗、宋词、元曲、蒙学",
        "source": "chinese-poetry 开源语料，经本仓库整理",
        "license": "诗文公版；整理数据 MIT",
    },
    "词典": {
        "description": "韦氏 1913 与 CC-CEDICT 纯文本",
        "source": "Project Gutenberg #29765；CC-CEDICT",
        "license": "韦氏公版；CC-CEDICT CC BY-SA 4.0",
    },
    "清史稿": {
        "description": "清史稿原文与白话文",
        "source": "原文据殆知阁；白话据 whewgg 文白对照本",
        "license": "原文公版；白话译文版权归原译者与整理者",
    },
    "二十五史补编": {
        "description": "《新元史》原文与白话文",
        "source": "whewgg/skill-The-Twenty-Four-Histories-history 文白对照本",
        "license": "原文公版；白话译文版权归原译者与整理者；上游仓库 AGPL-3.0",
    },
    "古文骈文": {
        "description": "古文观止、文选、全唐文等总集",
        "source": "公开整理的古籍文本",
        "license": "公版",
    },
    "凡尔纳": {
        "description": "儒勒·凡尔纳科幻小说：鲁迅早期译本 + Project Gutenberg 英文公版",
        "source": "react-laravel/dogeow（鲁迅译文）；Project Gutenberg",
        "license": "原文与鲁迅译本公版；英文版按 Project Gutenberg 许可",
    },
    "外国史": {
        "description": "民国公版汉译外国史：韦尔斯《世界史纲》、何炳松《中古欧洲史》《近世欧洲史》、克鲁泡特金《法国大革命史》",
        "source": "下册：识典古籍 SJSGWES（1927 商务印书馆本）；其余：Wikimedia Commons 民国排印本扫描（PD-scan）",
        "license": "原著与民国译本公版；数字化文本与扫描件请遵循来源站说明",
    },
    "其他单册": {
        "description": "不属于固定系列的单册",
        "source": "见文件说明",
        "license": "见文件说明",
    },
}

HISTORY_ORDER = [
    "史记", "汉书", "后汉书", "三国志", "晋书", "宋书", "南齐书", "梁书",
    "陈书", "魏书", "北齐书", "周书", "隋书", "南史", "北史", "旧唐书",
    "新唐书", "旧五代史", "新五代史", "宋史", "辽史", "金史", "元史", "明史",
]

EXPECTED_VOLUMES = {
    "史记": 130, "汉书": 100, "后汉书": 120, "三国志": 65,
    "晋书": 130, "宋书": 100, "南齐书": 59, "梁书": 56,
    "陈书": 36, "魏书": 114, "北齐书": 50, "周书": 50,
    "隋书": 85, "南史": 80, "北史": 100, "旧唐书": 200,
    "新唐书": 225, "旧五代史": 150, "新五代史": 74, "宋史": 496,
    "辽史": 116, "金史": 135, "元史": 210, "明史": 332,
    "新元史": 257, "清史稿": 529,
}
EXPECTED_UNITS = {"史记": "篇"}

CN_DIGITS = {
    "零": 0, "〇": 0, "一": 1, "二": 2, "两": 2, "三": 3, "四": 4,
    "五": 5, "六": 6, "七": 7, "八": 8, "九": 9,
}
CN_UNITS = {"十": 10, "百": 100, "千": 1000}
VOLUME_RE = re.compile(r"^(?:#{1,6}\s*)?卷\s*(?:第|之)?\s*([0-9]+|[〇零一二三四五六七八九十百两]+)")


def cn_to_int(text: str) -> int:
    text = text.strip()
    if text.isdigit():
        return int(text)
    section = 0
    number = 0
    for ch in text:
        if ch in CN_DIGITS:
            number = CN_DIGITS[ch]
        elif ch in CN_UNITS:
            section += (number if number else 1) * CN_UNITS[ch]
            number = 0
        else:
            return 0
    return section + number


def read_text(path: Path) -> str:
    with path.open("r", encoding="utf-8-sig", errors="ignore") as f:
        return f.read()


def volume_numbers(path: Path) -> set[int]:
    numbers: set[int] = set()
    if not path.exists():
        return numbers
    with path.open("r", encoding="utf-8-sig", errors="ignore") as f:
        for line in f:
            match = VOLUME_RE.match(line.strip())
            if not match:
                continue
            value = cn_to_int(match.group(1))
            if 0 < value < 10000:
                numbers.add(value)
    return numbers


def count_chapter_headings(path: Path) -> int:
    if not path.exists():
        return 0
    count = 0
    with path.open("r", encoding="utf-8-sig", errors="ignore") as f:
        for line in f:
            if "原文 段译" in line or re.match(r"^##\s+", line):
                count += 1
    return count


def count_marker(path: Path, marker: str) -> int:
    if not path.exists():
        return 0
    count = 0
    with path.open("r", encoding="utf-8-sig", errors="ignore") as f:
        for line in f:
            if marker in line:
                count += 1
    return count


def fmt_ranges(numbers, max_ranges: int = 30) -> str:
    values = sorted(set(numbers))
    if not values:
        return "无"
    ranges: list[tuple[int, int]] = []
    start = prev = values[0]
    for value in values[1:]:
        if value == prev + 1:
            prev = value
            continue
        ranges.append((start, prev))
        start = prev = value
    ranges.append((start, prev))
    shown = ranges[:max_ranges]
    text = "、".join(str(a) if a == b else f"{a}-{b}" for a, b in shown)
    if len(ranges) > max_ranges:
        text += f" …（共 {len(values)} 卷）"
    return text


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(MB), b""):
            digest.update(chunk)
    return digest.hexdigest()


def classify(series: str, name: str, suffix: str) -> str:
    if "（原文）" in name:
        return "原文"
    if "（白话文）" in name:
        return "白话文"
    if "裴松之注" in name:
        return "注本"
    if suffix == ".pdf":
        return "PDF"
    if suffix == ".md":
        return "Markdown"
    if series == "词典":
        return "词典"
    return "文本"


def title_of(series: str, name: str) -> str:
    if series == "二十四史":
        return re.sub(r"（(?:原文|白话文|裴松之注)）\.(?:txt|md)$", "", name)
    if series == "资治通鉴":
        return re.sub(r"^\d{3}_", "", Path(name).stem)
    return Path(name).stem


def series_of(relative: Path) -> str:
    if len(relative.parts) > 1:
        return relative.parts[0]
    return "其他单册"


def collect_files() -> tuple[list[dict], list[str]]:
    files: list[dict] = []
    placeholders: list[str] = []
    for dirpath, dirnames, filenames in os.walk(ROOT):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
        for filename in sorted(filenames):
            if filename in SKIP_NAMES or filename.lower() == "readme.md":
                continue
            path = Path(dirpath) / filename
            relative = path.relative_to(ROOT)
            if path.stat().st_size == 0:
                placeholders.append(relative.as_posix())
                continue
            series = series_of(relative)
            suffix = path.suffix.lower()
            files.append({
                "path": relative.as_posix(),
                "series": series,
                "name": filename,
                "title": title_of(series, filename),
                "kind": classify(series, filename, suffix),
                "ext": suffix.lstrip(".") or "none",
                "bytes": path.stat().st_size,
                "sha256": sha256_file(path),
            })
    files.sort(key=lambda item: item["path"])
    return files, sorted(placeholders)


def extra_note(record: dict) -> str:
    parts = []
    if record.get("fallback_volumes"):
        parts.append(f"{record['fallback_volumes']} 卷以原文代替白话")
    if record.get("placeholder_volumes"):
        parts.append(f"{record['placeholder_volumes']} 卷为“表略”占位")
    return "，其中 " + "，".join(parts) if parts else ""


def finish_note(note: str, record: dict) -> str:
    extra = extra_note(record)
    if not extra:
        return note
    return note.rstrip("。") + extra + "。"


def find_book(directory: Path, stem: str) -> Path:
    for extension in (".md", ".txt"):
        path = directory / f"{stem}{extension}"
        if path.exists():
            return path
    return directory / f"{stem}.md"


def history_completeness() -> list[dict]:
    directory = ROOT / "二十四史"
    records: list[dict] = []
    titles = list(HISTORY_ORDER)
    if directory.exists():
        for path in sorted(list(directory.glob("*.md")) + list(directory.glob("*.txt"))):
            match = re.match(r"^(.+?)（(?:原文|白话文|裴松之注)）\.(?:txt|md)$", path.name)
            if match and match.group(1) not in titles:
                titles.append(match.group(1))

    for title in titles:
        original = find_book(directory, f"{title}（原文）")
        translated = find_book(directory, f"{title}（白话文）")
        if not original.exists() and not translated.exists():
            continue
        original_volumes = volume_numbers(original)
        translated_volumes = volume_numbers(translated)
        missing = sorted(original_volumes - translated_volumes)
        extra = sorted(translated_volumes - original_volumes)
        expected = EXPECTED_VOLUMES.get(title)
        unit = EXPECTED_UNITS.get(title, "卷")
        original_size = original.stat().st_size if original.exists() else 0
        translated_size = translated.stat().st_size if translated.exists() else 0
        size_ratio = round(translated_size / original_size * 100, 1) if original_size else None
        original_ratio = round(len(original_volumes) / expected * 100, 1) if expected else None
        translated_ratio = round(len(translated_volumes) / expected * 100, 1) if expected else None
        placeholder = count_marker(translated, "表略")
        fallback = count_marker(translated, "上游暂无白话")
        effective = max(0, len(translated_volumes) - placeholder - fallback)
        effective_ratio = round(effective / expected * 100, 1) if expected else None
        if not original.exists() or not translated.exists():
            status = "missing-file"
        elif not original_volumes:
            status = "unrecognized"
        elif not translated_volumes:
            status = "unrecognized-translation"
        elif expected and len(translated_volumes) < expected:
            status = "low-confidence" if (translated_ratio or 0) < 25 else "gaps"
        elif expected and len(translated_volumes) >= expected:
            status = "complete"
        elif missing:
            status = "gaps"
        else:
            status = "complete"

        estimated_missing = (
            sorted(set(range(1, expected + 1)) - translated_volumes)
            if expected and status in {"gaps", "low-confidence"} else []
        )
        coverage = None if status in {"unrecognized", "unrecognized-translation", "missing-file"} else effective_ratio
        if coverage is not None:
            coverage = min(coverage, 100.0)

        record = {
            "title": title,
            "original_path": f"二十四史/{original.name}" if original.exists() else None,
            "translated_path": f"二十四史/{translated.name}" if translated.exists() else None,
            "expected_volumes": expected,
            "expected_unit": unit,
            "original_volumes": len(original_volumes),
            "translated_volumes": len(translated_volumes),
            "original_ratio": original_ratio,
            "translated_ratio": translated_ratio,
            "effective_translated_volumes": effective,
            "effective_ratio": effective_ratio,
            "coverage": coverage,
            "translated_size_ratio": size_ratio,
            "placeholder_volumes": placeholder,
            "fallback_volumes": fallback,
            "missing_volumes": [] if status == "unrecognized-translation" else missing,
            "missing_ranges": "未识别" if status == "unrecognized-translation" else fmt_ranges(missing),
            "estimated_missing_volumes": estimated_missing,
            "estimated_missing_ranges": fmt_ranges(estimated_missing),
            "extra_volumes": extra,
            "status": status,
        }
        if title == "史记":
            record["original_chapters"] = count_chapter_headings(original)
            record["note"] = finish_note(
                f"原文按篇名分章，共 {record['original_chapters']} 篇。"
                + (
                    "白话文件未识别到“卷X”标题，可能也按篇名分章。"
                    if not translated_volumes else
                    f"白话文件识别到 {len(translated_volumes)} 个卷标题。"
                ),
                record,
            )
        elif status == "unrecognized":
            record["note"] = "原文未识别到“卷X”标题，可能使用篇名或其他分卷格式；白话完整度无法按卷比对。"
        elif status == "unrecognized-translation":
            ratio = f"{size_ratio:.1f}%" if size_ratio is not None else "未知"
            record["note"] = (
                f"白话文件未识别到“卷X”标题（体积为原文的 {ratio}），"
                "可能使用其他分卷格式；未计入缺卷统计。"
            )
        elif status == "low-confidence":
            record["note"] = finish_note(
                f"白话文件体积为原文的 {size_ratio:.1f}%，仅识别到 "
                f"{len(translated_volumes)} 个卷标题，实际译出 {effective} 卷"
                f"（规范 {expected} {unit}）；估计缺 {len(estimated_missing)} 卷，"
                "识别率低，仅供参考。",
                record,
            )
        elif status == "gaps":
            record["note"] = finish_note(
                f"规范 {expected} {unit}，已生成 {len(translated_volumes)} 卷，"
                f"实际译出 {effective} 卷，估计缺 {len(estimated_missing)} 卷；"
                "卷标题格式差异可能导致误判，缺卷范围见 catalog.json。",
                record,
            )
        elif status == "complete":
            record["note"] = finish_note(
                f"规范 {expected} {unit}，已生成 {len(translated_volumes)} 卷，"
                f"实际译出 {effective} 卷。",
                record,
            )
        elif status == "missing-file":
            record["note"] = "原文或白话文文件缺失。"
        else:
            record["note"] = ""
        records.append(record)
    return records


def zizhitongjian_completeness() -> dict:
    directory = ROOT / "资治通鉴"
    found: set[int] = set()
    if directory.exists():
        for path in directory.glob("*.md"):
            match = re.match(r"^(\d{3})_", path.name)
            if match:
                found.add(int(match.group(1)))
    expected = set(range(1, 295))
    missing = sorted(expected - found)
    extra = sorted(found - expected)
    return {
        "expected_volumes": len(expected),
        "found_volumes": len(found & expected),
        "coverage": round(len(found & expected) / len(expected) * 100, 1),
        "missing_ranges": fmt_ranges(missing),
        "missing_volumes": missing,
        "extra_volumes": extra,
    }


def resolve_book(relative: str) -> Path:
    path = ROOT / relative
    if path.exists():
        return path
    for extension in (".md", ".txt"):
        candidate = path.with_suffix(extension)
        if candidate.exists():
            return candidate
    return path


def supplement_completeness() -> list[dict]:
    specs = [
        ("新元史", "二十五史补编/新元史（原文）.md", "二十五史补编/新元史（白话文）.md", 257),
        ("清史稿", "清史稿/清史稿.md", "清史稿/清史稿（白话文）.md", 529),
    ]
    records: list[dict] = []
    for title, original_rel, translated_rel, expected in specs:
        original = resolve_book(original_rel)
        translated = resolve_book(translated_rel)
        original_volumes = volume_numbers(original)
        translated_volumes = volume_numbers(translated)
        expected_volumes = set(range(1, expected + 1))
        missing = sorted(expected_volumes - translated_volumes)
        placeholder = count_marker(translated, "表略")
        fallback = count_marker(translated, "上游暂无白话")
        effective = max(0, len(translated_volumes) - placeholder - fallback)
        effective_ratio = round(effective / expected * 100, 1)
        coverage = effective_ratio
        if not original.exists() or not translated.exists():
            status = "missing-file"
            coverage = None
        elif not translated_volumes:
            status = "unrecognized-translation"
            coverage = None
        elif missing:
            status = "gaps"
        else:
            status = "complete"

        extras = []
        if fallback:
            extras.append(f"{fallback} 卷以原文代替白话")
        if placeholder:
            extras.append(f"{placeholder} 卷为“表略”占位")
        extra_text = "，其中 " + "，".join(extras) if extras else ""

        if status == "gaps":
            base = (
                f"规范 {expected} 卷，已生成 {len(translated_volumes)} 卷，"
                f"实际译出 {effective} 卷，缺卷 {fmt_ranges(missing)}。"
            )
        elif status == "complete":
            base = (
                f"规范 {expected} 卷，已生成 {len(translated_volumes)} 卷，"
                f"实际译出 {effective} 卷。"
            )
        elif status == "unrecognized-translation":
            base = "白话文件未识别到“卷X”标题。"
        else:
            base = "原文或白话文文件缺失。"
        note = base.rstrip("。") + extra_text + "。" if extra_text else base

        records.append({
            "title": title,
            "original_path": original_rel if original.exists() else None,
            "translated_path": translated_rel if translated.exists() else None,
            "expected_volumes": expected,
            "original_volumes": len(original_volumes),
            "translated_volumes": len(translated_volumes),
            "effective_translated_volumes": effective,
            "effective_ratio": effective_ratio,
            "coverage": coverage,
            "placeholder_volumes": placeholder,
            "fallback_volumes": fallback,
            "missing_volumes": missing,
            "missing_ranges": fmt_ranges(missing),
            "status": status,
            "note": note,
        })
    return records


def build_series(files: list[dict]) -> list[dict]:
    series: list[dict] = []
    for name in SERIES_ORDER:
        members = [item for item in files if item["series"] == name]
        if not members:
            continue
        meta = SERIES_META.get(name, {})
        series.append({
            "name": name,
            "files": len(members),
            "bytes": sum(item["bytes"] for item in members),
            "description": meta.get("description", ""),
            "source": meta.get("source", ""),
            "license": meta.get("license", ""),
        })
    return series


def build_extension_stats(files: list[dict]) -> list[dict]:
    stats: dict[str, dict] = {}
    for item in files:
        entry = stats.setdefault(item["ext"], {"ext": item["ext"], "files": 0, "bytes": 0})
        entry["files"] += 1
        entry["bytes"] += item["bytes"]
    return sorted(stats.values(), key=lambda entry: (-entry["bytes"], entry["ext"]))


def render_catalog(data: dict) -> str:
    lines = [
        "# 目录与统计",
        "",
        "> 本文件由 `.github/scripts/build_catalog.py` 自动生成，请勿手工编辑。",
        "> 统计口径：不含 `README.md`、`.gitkeep`、0 字节占位文件与维护脚本；体积按 1 MB = 1024 × 1024 字节。",
        "",
        "## 总览",
        "",
        "| 系列 | 内容文件 | 体积 |",
        "| --- | ---: | ---: |",
    ]
    for series in data["series"]:
        lines.append(f"| {series['name']} | {series['files']} | {series['bytes'] / MB:,.1f} MB |")
    lines.append(
        f"| **合计** | **{data['content_files']}** | **{data['total_bytes'] / MB:,.1f} MB** |"
    )
    if data.get("placeholder_files"):
        lines += [
            "",
            f"另有 {len(data['placeholder_files'])} 个 0 字节占位文件，未计入上表：",
            "、".join(f"`{path}`" for path in data["placeholder_files"]),
        ]

    lines += [
        "",
        "## 二十四史白话本完整度",
        "",
        "规范卷数按通行卷次；实际译出率 = 实际译出卷数 / 规范卷数。",
        "实际译出不含“表略”占位与以原文代替白话的卷。",
        "卷标题格式差异可能导致识别偏差，逐卷估算见 `catalog.json`。",
        "",
        "| 书名 | 规范卷数 | 原文识别 | 白话识别 | 实际译出率 | 说明 |",
        "| --- | ---: | ---: | ---: | ---: | --- |",
    ]
    for record in data["completeness"]["二十四史"]:
        coverage = "—" if record["coverage"] is None else f"{record['coverage']:.1f}%"
        expected = record.get("expected_volumes")
        unit = record.get("expected_unit", "卷")
        expected_display = f"{expected} {unit}" if expected else "—"
        if record["title"] == "史记" and record.get("original_chapters"):
            original_display = f"{record['original_chapters']} 篇"
        else:
            original_display = f"{record['original_volumes']} 卷"
        translated_display = f"{record['translated_volumes']} 卷"
        note = record.get("note") or "—"
        lines.append(
            f"| {record['title']} | {expected_display} | {original_display} | "
            f"{translated_display} | {coverage} | {note} |"
        )

    zztj = data["completeness"]["资治通鉴"]
    lines += [
        "",
        "## 资治通鉴",
        "",
        f"- 应有 {zztj['expected_volumes']} 卷，目录中找到 {zztj['found_volumes']} 卷，"
        f"覆盖率 {zztj['coverage']:.1f}%。",
        f"- 缺卷：{zztj['missing_ranges']}。",
        "",
        "## 补编与清史稿白话",
        "",
        "| 书名 | 规范卷数 | 原文识别 | 白话识别 | 实际译出率 | 说明 |",
        "| --- | ---: | ---: | ---: | ---: | --- |",
    ]
    for record in data["completeness"]["补编"]:
        coverage = "—" if record["coverage"] is None else f"{record['coverage']:.1f}%"
        lines.append(
            f"| {record['title']} | {record['expected_volumes']} 卷 | "
            f"{record['original_volumes']} 卷 | {record['translated_volumes']} 卷 | "
            f"{coverage} | {record['note']} |"
        )

    lines += [
        "",
        "## 文件格式",
        "",
        "| 扩展名 | 文件数 | 体积 |",
        "| --- | ---: | ---: |",
    ]
    for entry in data["by_extension"]:
        lines.append(f"| {entry['ext']} | {entry['files']} | {entry['bytes'] / MB:,.1f} MB |")

    lines += [
        "",
        "## 机器可读目录",
        "",
        "逐文件清单（路径、系列、类型、体积、SHA-256）见 [catalog.json](catalog.json)。",
        "来源与再分发提示见 [SOURCES.md](SOURCES.md)。",
        "",
    ]
    return "\n".join(lines)


def main() -> None:
    files, placeholders = collect_files()
    series = build_series(files)
    data = {
        "schema": 1,
        "repository": "heavenlover/book",
        "generated_by": ".github/scripts/build_catalog.py",
        "content_files": len(files),
        "total_bytes": sum(item["bytes"] for item in files),
        "placeholder_files": placeholders,
        "series": series,
        "by_extension": build_extension_stats(files),
        "completeness": {
            "二十四史": history_completeness(),
            "资治通鉴": zizhitongjian_completeness(),
            "补编": supplement_completeness(),
        },
        "files": files,
    }

    catalog_json = json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    (ROOT / "catalog.json").write_text(catalog_json, encoding="utf-8", newline="\n")
    (ROOT / "CATALOG.md").write_text(render_catalog(data), encoding="utf-8", newline="\n")

    gaps = [item for item in data["completeness"]["二十四史"] if item["status"] == "gaps"]
    doubtful = [
        item for item in data["completeness"]["二十四史"]
        if item["status"] in {"low-confidence", "unrecognized-translation"}
    ]
    print(f"catalog: {len(files)} files, {data['total_bytes'] / MB:,.1f} MB")
    print(f"series: {len(series)}; 白话缺卷: {len(gaps)} 部; 识别存疑: {len(doubtful)} 部")
    for item in gaps:
        print(f"  {item['title']}: {item['translated_volumes']}/{item['expected_volumes']} "
              f"({item['coverage']:.1f}%)")
    for item in data["completeness"]["补编"]:
        print(f"  {item['title']}: {item['status']} "
              f"{item['translated_volumes']}/{item['expected_volumes']} 卷")


if __name__ == "__main__":
    main()
