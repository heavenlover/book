#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""仓库校验：编码、BOM、空文件、体积、重复文件、相对链接、目录一致性。"""
from __future__ import annotations

import hashlib
import json
import os
import re
import sys
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[2]
MAX_BYTES = 95 * 1024 * 1024
TEXT_SUFFIXES = {".md", ".txt", ".yml", ".yaml", ".py", ".json"}
TEXT_NAMES = {".gitattributes", ".gitignore"}
LINK_RE = re.compile(r"\[[^\]]*\]\(\s*(?:<([^>]+)>|([^)\s]+))\s*\)")
TYPO_PATTERNS = ("资冶", "资治通览")

errors: list[str] = []
warnings: list[str] = []
info: list[str] = []


def annotate(kind: str, message: str) -> None:
    safe = message.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")
    print(f"::{kind}::{safe}")


def error(message: str) -> None:
    errors.append(message)
    annotate("error", message)


def warning(message: str) -> None:
    warnings.append(message)
    annotate("warning", message)


def is_text(path: Path) -> bool:
    return path.suffix.lower() in TEXT_SUFFIXES or path.name in TEXT_NAMES


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def normalize(path: str) -> str:
    parts: list[str] = []
    for part in path.split("/"):
        if part in {"", "."}:
            continue
        if part == "..":
            if parts:
                parts.pop()
            continue
        parts.append(part)
    return "/".join(parts)


def declared_placeholders() -> set[str]:
    """catalog.json 里已声明的 0 字节占位，视为有意为之，不再按空文件告警。"""
    path = ROOT / "catalog.json"
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return set()
    items = data.get("placeholder_files") if isinstance(data, dict) else None
    return {str(item) for item in items} if isinstance(items, list) else set()


def check_links(path: Path, text: str) -> None:
    relative = path.relative_to(ROOT).as_posix()
    base = path.parent.relative_to(ROOT).as_posix()
    for match in LINK_RE.finditer(text):
        target = (match.group(1) or match.group(2) or "").strip()
        if not target or target.startswith(("#", "http://", "https://", "mailto:", "data:")):
            continue
        path_part = target.split("#", 1)[0].split("?", 1)[0]
        if not path_part:
            continue
        path_part = unquote(path_part)
        resolved = normalize(f"{base}/{path_part}" if base else path_part)
        if not resolved:
            continue
        destination = ROOT / resolved
        if not destination.exists():
            error(f"坏链：{relative} -> {target}（解析为 {resolved}）")


def main() -> int:
    files: list[Path] = []
    for dirpath, dirnames, filenames in os.walk(ROOT):
        dirnames[:] = sorted(d for d in dirnames if d != ".git")
        for filename in sorted(filenames):
            files.append(Path(dirpath) / filename)

    hashes: dict[str, list[str]] = {}
    bom_files: list[str] = []
    empty_files: list[str] = []
    declared = declared_placeholders()
    declared_hits: list[str] = []

    for path in files:
        relative = path.relative_to(ROOT).as_posix()
        size = path.stat().st_size

        if size > MAX_BYTES:
            error(f"文件过大：{relative}（{size / 1024 / 1024:.1f} MB，上限 95 MB）")
        if size == 0:
            if path.name == ".gitkeep":
                continue
            if relative in declared:
                declared_hits.append(relative)
                continue
            empty_files.append(relative)
            warning(f"空文件：{relative}")

        for pattern in TYPO_PATTERNS:
            if pattern in path.name:
                warning(f"文件名疑似笔误：{relative}（包含“{pattern}”）")
                break

        text: str | None = None
        if is_text(path):
            raw = path.read_bytes()
            if raw.startswith(b"\xef\xbb\xbf"):
                bom_files.append(relative)
            try:
                text = raw.decode("utf-8")
            except UnicodeDecodeError as exc:
                error(f"非 UTF-8 文本：{relative}（字节偏移 {exc.start}）")
        elif path.name in {".gitkeep"}:
            text = ""

        if text and not relative.startswith(".github/"):
            if "zj_waps2" in text:
                error(f"网页脚本残留：{relative}")
            if relative.split("/")[0] == "古典小说":
                for marker in ("上一章", "下一章", "返回目录"):
                    if re.search(rf"(?m)^{marker}\s*$", text):
                        error(f"网页导航残留：{relative}（{marker}）")
                        break

        if size > 0:
            digest = sha256_file(path)
            hashes.setdefault(digest, []).append(relative)

        if text is not None and path.name in {"README.md", "CATALOG.md", "SOURCES.md"}:
            check_links(path, text)

    for digest, members in sorted(hashes.items()):
        if len(members) > 1:
            warning(f"重复文件（SHA-256 {digest[:12]}）：{'、'.join(members)}")

    content_files = 0
    total_bytes = 0
    catalog_path = ROOT / "catalog.json"
    if catalog_path.exists():
        try:
            data = json.loads(catalog_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            error(f"catalog.json 无法解析：{exc}")
            data = None
        if isinstance(data, dict):
            for key in ("schema", "files", "series", "completeness", "content_files", "total_bytes"):
                if key not in data:
                    error(f"catalog.json 缺少字段：{key}")
            members = data.get("files")
            if isinstance(members, list):
                content_files = len(members)
                total_bytes = sum(item.get("bytes", 0) for item in members if isinstance(item, dict))
                if data.get("content_files") != content_files:
                    error("catalog.json 的 content_files 与 files 数量不一致")
                if data.get("total_bytes") != total_bytes:
                    error("catalog.json 的 total_bytes 与 files 体积总和不一致")
        readme = ROOT / "README.md"
        if readme.exists() and content_files:
            text = readme.read_text(encoding="utf-8")
            match = re.search(r"(\d+)\s*个(?:内容)?文件[^\n]*?约?\s*(\d+)\s*MB", text)
            if match:
                claimed_files = int(match.group(1))
                claimed_mb = int(match.group(2))
                actual_mb = round(total_bytes / 1024 / 1024)
                if claimed_files != content_files:
                    warning(f"README 文件数 {claimed_files} 与 catalog.json 的 {content_files} 不一致")
                if abs(claimed_mb - actual_mb) > 2:
                    warning(f"README 体积 {claimed_mb} MB 与 catalog.json 的 {actual_mb} MB 不一致")
    else:
        info.append("未找到 catalog.json，跳过目录一致性检查；请先运行 build-catalog。")

    if bom_files:
        warning(f"带 UTF-8 BOM 的文本文件 {len(bom_files)} 个，例如：{'、'.join(bom_files[:8])}")
    if empty_files:
        warning(f"空文件共 {len(empty_files)} 个（不含 .gitkeep）")
    if declared_hits:
        info.append(f"已声明占位 {len(declared_hits)} 个（见 catalog.json 的 placeholder_files，不计为警告）")

    print("## 仓库校验")
    print("")
    print(f"- 扫描文件：{len(files)}")
    print(f"- 错误：{len(errors)}")
    print(f"- 警告：{len(warnings)}")
    for line in info:
        print(f"- 提示：{line}")
    if warnings:
        print("")
        print("### 警告")
        for line in warnings[:40]:
            print(f"- {line}")
        if len(warnings) > 40:
            print(f"- ……另有 {len(warnings) - 40} 条")
    if errors:
        print("")
        print("### 错误")
        for line in errors:
            print(f"- {line}")

    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
