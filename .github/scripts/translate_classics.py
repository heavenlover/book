#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把「历史典籍」等繁体原文逐段译为白话文，供 GitHub Actions 云端运行。

- 只处理还没有「（白话文）」文件的篇目，或用 --books 指定；
- 每段原文对应一段白话，标题原样保留；
- 断点续译：进度记在 .github/translate-state.json；
- 每本书译完即写出文件，由 workflow 提交。
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PROGRESS_DIR = ROOT / ".github/translate-progress"

SYSTEM_PROMPT = (
    "你是古籍整理与今译专家。用户会给出一段未加标点的繁体文言文（可能残留 OCR 讹字）。"
    "请逐段处理：先依文意补足标点（，。：；？！“”），再译为通顺的现代汉语白话文。"
    "不改动专名（人名、地名、官名、书名），不加注释、不加译文以外的说明。"
    '只输出 JSON：{"items":[{"i":1,"zh":"白话译文"}]}，items 数量与输入的段数完全一致，顺序对应。'
)


def progress_path(out: Path) -> Path:
    return PROGRESS_DIR / f"{out.stem}.jsonl"


def load_progress(out: Path) -> dict[int, dict]:
    records: dict[int, dict] = {}
    path = progress_path(out)
    if not path.exists():
        return records
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            item = json.loads(line)
        except json.JSONDecodeError:
            continue
        records[int(item["chunk"])] = item
    return records


def save_progress(out: Path, records: dict[int, dict]) -> None:
    path = progress_path(out)
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = [json.dumps(records[i], ensure_ascii=False) for i in sorted(records)]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def split_blocks(text: str) -> list[tuple[str, str]]:
    """把原文切成 ('heading', 标题) 与 ('text', 段落) 两种块。"""
    blocks: list[tuple[str, str]] = []
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        if line.startswith("## "):
            blocks.append(("heading", re.sub(r"^#+\s*", "", line)))
        elif line.startswith("#"):
            continue
        elif line.startswith(">") or line.startswith("---") or line.startswith("<!--"):
            continue
        else:
            blocks.append(("text", line))
    return blocks


def chunk_paragraphs(blocks: list[tuple[str, str]], limit: int) -> list[list[tuple[str, str]]]:
    """按字数把块聚成若干批，标题总是单独成批的开始。"""
    chunks: list[list[tuple[str, str]]] = []
    buf: list[tuple[str, str]] = []
    size = 0
    for kind, body in blocks:
        if kind == "heading":
            if buf:
                chunks.append(buf)
                buf, size = [], 0
            buf.append((kind, body))
            continue
        if size + len(body) > limit and buf:
            chunks.append(buf)
            buf, size = [], 0
        buf.append((kind, body))
        size += len(body)
    if buf:
        chunks.append(buf)
    return chunks


def call_api(messages: list[dict], model: str, base: str, key: str, timeout: int = 180) -> str:
    payload = {
        "model": model,
        "messages": messages,
        "temperature": 0.2,
    }
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(
        base.rstrip("/") + "/chat/completions",
        data=data,
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {key}"},
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            body = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", "ignore")[:300]
        raise RuntimeError(f"HTTP {exc.code}: {detail}") from exc
    return body["choices"][0]["message"]["content"]


def parse_items(raw: str, expect: int) -> list[str] | None:
    text = raw.strip()
    text = re.sub(r"^```(?:json)?|```$", "", text, flags=re.M).strip()
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end <= start:
        return None
    try:
        obj = json.loads(text[start:end + 1])
    except json.JSONDecodeError:
        return None
    items = obj.get("items") or []
    out: list[str] = []
    for item in items:
        if isinstance(item, dict):
            value = item.get("zh") or item.get("text") or ""
        elif isinstance(item, list) and len(item) >= 2:
            value = item[1]
        else:
            value = str(item)
        out.append(str(value).strip())
    if len(out) != expect or any(not o for o in out):
        return None
    return out


def translate_chunk(paras: list[str], model: str, base: str, key: str, depth: int = 0):
    """返回与 paras 等长的白话列表；失败时对半拆分重试。"""
    numbered = "\n\n".join(f"[{i + 1}] {p}" for i, p in enumerate(paras))
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": f"共 {len(paras)} 段：\n\n{numbered}"},
    ]
    for attempt in range(2):
        try:
            raw = call_api(messages, model, base, key)
            items = parse_items(raw, len(paras))
            if items:
                return items
        except (urllib.error.URLError, TimeoutError, KeyError, json.JSONDecodeError, RuntimeError) as exc:
            print(f"    API 异常：{exc}", file=sys.stderr)
            if "HTTP 429" in str(exc):
                time.sleep(30 * (attempt + 1))
            else:
                time.sleep(5 * (attempt + 1))
    if len(paras) == 1 or depth >= 3:
        raise SystemExit(f"译文解析失败：{paras[0][:30]}…")
    mid = len(paras) // 2
    print("    拆分重试", file=sys.stderr)
    return (translate_chunk(paras[:mid], model, base, key, depth + 1)
            + translate_chunk(paras[mid:], model, base, key, depth + 1))


def translate_book(src: Path, out: Path, model: str, base: str, key: str,
                   limit: int, max_chars: int) -> bool:
    blocks = split_blocks(src.read_text(encoding="utf-8", errors="ignore"))
    chunks = chunk_paragraphs(blocks, limit)
    records = load_progress(out)
    spent = 0
    for index, chunk in enumerate(chunks):
        heading = ""
        paras: list[str] = []
        for kind, body in chunk:
            if kind == "heading":
                heading = body
            else:
                paras.append(body)
        if index in records:
            continue
        if paras:
            if spent and spent + sum(len(p) for p in paras) > max_chars:
                print(f"  达到本次字数预算 {max_chars}，先收工")
                break
            print(f"  第 {index + 1}/{len(chunks)} 批 {len(paras)} 段 {sum(len(p) for p in paras)} 字")
            try:
                translated = translate_chunk(paras, model, base, key)
            except SystemExit:
                print(f"  第 {index + 1} 批失败，保留进度退出", file=sys.stderr)
                break
            spent += sum(len(p) for p in paras)
        else:
            translated = []
        records[index] = {"chunk": index, "total": len(chunks), "heading": heading, "paras": translated}
        save_progress(out, records)
        write_output(out, records, chunks)
    write_output(out, records, chunks)
    return len(records) >= len(chunks)


def write_output(out: Path, records: dict[int, dict], chunks: list) -> None:
    parts = [f"# {out.stem}", ""]
    for index in range(len(chunks)):
        item = records.get(index)
        if not item:
            continue
        if item["heading"]:
            parts.extend([f"## {item['heading']}", ""])
        for para in item["paras"]:
            parts.extend([para, ""])
    out.write_text("\n".join(parts).rstrip() + "\n", encoding="utf-8", newline="\n")


def pending(out: Path) -> bool:
    """没有成品，或成品不完整（进度文件里 total > 已译批数）时仍需处理。"""
    records = load_progress(out)
    if not records:
        return not out.exists()
    total = max(int(item.get("total", 0)) for item in records.values())
    return len(records) < total


def pick_model(base: str, key: str, preferred: str) -> str:
    """探测接口是否可用；若指定模型不可用，则在候选模型里挑一个能用的。"""
    candidates = [preferred, "openai/gpt-4o-mini", "openai/gpt-4.1-mini",
                  "openai/gpt-4.1", "openai/gpt-4o", "meta/Llama-3.3-70B-Instruct",
                  "deepseek/DeepSeek-V3-0324", "mistral-ai/Mistral-Small-3.1"]
    seen: set[str] = set()
    for name in candidates:
        if not name or name in seen:
            continue
        seen.add(name)
        try:
            raw = call_api(
                [{"role": "user", "content": '只输出 JSON：{"items":[{"i":1,"zh":"学而时习之，不亦说乎"}]}'}],
                name, base, key, timeout=60,
            )
            if raw and "items" in raw:
                return name
        except Exception as exc:  # noqa: BLE001 - 探测失败即换下一个
            print(f"  模型 {name} 不可用：{str(exc)[:120]}", file=sys.stderr)
    raise SystemExit("没有可用模型")


def candidates(directory: Path) -> list[Path]:
    books: list[Path] = []
    for path in sorted(directory.glob("*.md")):
        if "（白话文）" in path.name or path.name.startswith("README"):
            continue
        out = directory / f"{path.stem}（白话文）.md"
        if not pending(out):
            continue
        books.append(path)
    books.sort(key=lambda p: p.stat().st_size)
    return books


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dir", default="历史典籍")
    parser.add_argument("--books", default="", help="逗号分隔的书名，留空则按体积从小到大取")
    parser.add_argument("--limit-per-book", type=int, default=1)
    parser.add_argument("--chunk", type=int, default=900)
    parser.add_argument("--max-chars", type=int, default=40000, help="本次运行最多翻译的原文汉字数")
    args = parser.parse_args()

    base = os.environ.get("TRANSLATE_API_BASE", "").strip()
    key = os.environ.get("TRANSLATE_API_KEY", "").strip()
    model = os.environ.get("TRANSLATE_MODEL", "").strip()
    if not key:
        # 没配自有 key 时退回 GitHub Models（Actions 内置 GITHUB_TOKEN 可用）
        gh = os.environ.get("GITHUB_TOKEN", "").strip()
        if gh:
            base = base or "https://models.github.ai/inference"
            key = gh
            model = model or "openai/gpt-4o-mini"
    if not (base and key and model):
        print("缺少 TRANSLATE_API_BASE / TRANSLATE_API_KEY / TRANSLATE_MODEL", file=sys.stderr)
        return 2
    print(f"接口：{base}  模型：{model}")

    if not args.books:
        model = pick_model(base, key, model)
        print(f"使用模型：{model}")

    directory = ROOT / args.dir
    if args.books.strip():
        wanted = [b.strip() for b in re.split(r"[,，\s]+", args.books) if b.strip()]
        queue = [directory / f"{name}.md" for name in wanted]
        queue = [p for p in queue if p.exists()]
    else:
        queue = candidates(directory)
    queue = queue[: max(args.limit_per_book, 1)]

    if not queue:
        print("没有待译篇目")
        return 0

    for src in queue:
        out = src.with_name(f"{src.stem}（白话文）.md")
        print(f"[{src.name}] -> {out.name}")
        finished = translate_book(src, out, model, base, key, args.chunk, args.max_chars)
        print("  完成" if finished else "  未完成，下次继续")
        if not finished:
            break
    return 0


if __name__ == "__main__":
    sys.exit(main())
