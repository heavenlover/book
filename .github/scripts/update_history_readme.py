#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""按现存文件刷新「历史典籍」README 的白话列（有新译文时调用）。"""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DIR = ROOT / "历史典籍"


def human(size: int) -> str:
    return f"{size / 1048576:.1f} MB" if size >= 1048576 else f"{round(size / 1024)} KB"


def main() -> int:
    readme = DIR / "README.md"
    text = readme.read_text(encoding="utf-8")
    changed = 0

    def fix(match: re.Match) -> str:
        nonlocal changed
        title, row = match.group(1), match.group(0)
        target = DIR / f"{title}（白话文）.md"
        if target.exists():
            cell = f"[{human(target.stat().st_size)}](<{title}（白话文）.md>)"
        else:
            cell = "—"
        cells = row.split("|")
        # cells[0] 与 cells[-1] 为空串；白话列固定为第 6 格
        if len(cells) < 8:
            return row
        if cells[6].strip() != cell:
            cells[6] = f" {cell} "
            changed += 1
        return "|".join(cells)

    text = re.sub(r"^\| ([^|]+?) \| [^\n]*\|$", fix, text, flags=re.M)
    if changed:
        readme.write_text(text, encoding="utf-8", newline="\n")
    print(f"README 白话列更新 {changed} 行")
    return 0


if __name__ == "__main__":
    sys.exit(main())
