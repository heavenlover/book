#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""按 catalog.json 更新总 README 的系列体积与合计。"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MB = 1048576


def main() -> int:
    catalog = json.loads((ROOT / "catalog.json").read_text(encoding="utf-8"))
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    series = catalog["series"]

    for item in series:
        name = re.escape(item["name"])
        pattern = re.compile(rf"(\| (?:\[{name}\]\([^)]*\)|{name}) \| \d+ \| )\d+ MB")
        readme, count = pattern.subn(rf"\g<1>{round(item['bytes'] / MB)} MB", readme)
        if count != 1:
            print(f"warning: row not updated: {item['name']} ({count})", file=sys.stderr)

    total_mb = round(catalog["total_bytes"] / MB)
    total_pattern = re.compile(
        r"合计 \d+ 个系列、\d+ 个内容文件（另有 \d+ 个 0 字节占位文件），约 \d+ MB。"
    )
    replacement = (
        f"合计 {len(series)} 个系列、{catalog['content_files']} 个内容文件"
        f"（另有 {len(catalog.get('placeholder_files', []))} 个 0 字节占位文件），约 {total_mb} MB。"
    )
    readme, count = total_pattern.subn(replacement, readme)
    if count != 1:
        print("warning: total line not updated", file=sys.stderr)

    (ROOT / "README.md").write_text(readme, encoding="utf-8", newline="\n")
    print(f"README: {len(series)} series, {catalog['content_files']} files, {total_mb} MB")
    return 0


if __name__ == "__main__":
    sys.exit(main())
