#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""从 Kanripo 漢籍リポジトリ生成“历史典籍”原文 Markdown 系列。"""
from __future__ import annotations

import argparse
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "历史典籍"
MB = 1048576

BOOKS = [
    ("春秋左传", "KR1e0001", "左丘明", "编年"),
    ("国语", "KR2e0001", "左丘明（旧题）", "国别"),
    ("战国策", "KR2e0003", "刘向 编订", "国别"),
    ("华阳国志", "KR2i0003", "常璩", "地理"),
    ("前汉纪", "KR2b0003", "荀悦", "编年"),
    ("后汉纪", "KR2b0004", "袁宏", "编年"),
    ("贞观政要", "KR2e0006", "吴兢", "政书"),
    ("史通", "KR2o0001", "刘知几", "史评"),
    ("通典", "KR2m0001", "杜佑", "政书"),
    ("唐会要", "KR2m0002", "王溥", "政书"),
    ("通鉴纪事本末", "KR2c0001", "袁枢", "纪事本末"),
    ("宋史纪事本末", "KR2c0007", "陈邦瞻", "纪事本末"),
    ("元史纪事本末", "KR2c0008", "陈邦瞻", "纪事本末"),
    ("明史纪事本末", "KR2c0020", "谷应泰", "纪事本末"),
    ("左传纪事本末", "KR2c0022", "高士奇", "纪事本末"),
    ("续资治通鉴长编", "KR2b0019", "李焘", "编年"),
    ("建炎以来系年要录", "KR2b0024", "李心传", "编年"),
    ("三朝北盟会编", "KR2c0004", "徐梦莘", "编年"),
    ("宋史全文", "KR2b0032", "佚名", "编年"),
    ("水经注", "KR2k0058", "郦道元", "地理"),
    ("大唐西域记", "KR2k0137", "玄奘 述、辩机 撰", "地理"),
    ("竹书纪年", "KR2b0001", "佚名", "编年"),
    ("资治通鉴外纪", "KR2b0015", "刘恕", "编年"),
    ("稽古录", "KR2b0014", "司马光", "编年"),
    ("大事记", "KR2b0023", "吕祖谦", "编年"),
    ("皇王大纪", "KR2b0017", "胡宏", "编年"),
    ("续宋编年资治通鉴", "KR2b0026", "刘时举", "编年"),
    ("资治通鉴后编", "KR2b0040", "徐乾学", "编年"),
    ("宋季三朝政要", "KR2b0031", "佚名", "编年"),
    ("东观汉记", "KR2d0002", "班固 等", "别史"),
    ("建康实录", "KR2d0003", "许嵩", "别史"),
    ("十六国春秋", "KR2i0005", "崔鸿", "别史"),
    ("十国春秋", "KR2i0021", "吴任臣", "别史"),
    ("吴越春秋", "KR2i0001", "赵晔", "别史"),
    ("越绝书", "KR2i0002", "袁康、吴平（旧题）", "别史"),
    ("唐六典", "KR2l0001", "李林甫 等", "政书"),
    ("五代会要", "KR2m0003", "王溥", "政书"),
    ("西汉会要", "KR2m0006", "徐天麟", "政书"),
    ("东汉会要", "KR2m0007", "徐天麟", "政书"),
    ("通志", "KR2d0006", "郑樵", "政书"),
    ("文献通考", "KR2m0009", "马端临", "政书"),
    ("洛阳伽蓝记", "KR2k0090", "杨衒之", "地理"),
    ("东京梦华录", "KR2k0111", "孟元老", "地理"),
    ("元朝秘史", "KR2d0014", "佚名", "别史"),
    ("罪惟录", "KR2d0017", "查继佐", "明史"),
    ("古史", "KR2d0005", "苏辙", "通史"),
    ("逸周书", "KR2d0001", "佚名", "杂史"),
    ("御批资治通鉴纲目", "KR2o0020", "朱熹 撰，清圣祖 批", "纲目"),
    ("御批续资治通鉴纲目", "KR2o0022", "商辂 等撰，清圣祖 批", "纲目"),
    ("御定资治通鉴纲目三编", "KR2b0038", "清乾隆 敕撰", "纲目"),
    ("钦定续通典", "KR2m0016", "清乾隆 敕撰", "政书"),
    ("钦定皇朝通典", "KR2m0017", "清乾隆 敕撰", "政书"),
    ("钦定皇朝通志", "KR2m0018", "清乾隆 敕撰", "政书"),
    ("钦定续文献通考", "KR2m0014", "清乾隆 敕撰", "政书"),
    ("钦定皇朝文献通考", "KR2m0015", "清乾隆 敕撰", "政书"),
    ("唐律疏义", "KR2m0054", "长孙无忌 等", "政书"),
    ("大清律例", "KR2m0055", "清 官修", "政书"),
    ("钦定大清会典", "KR2m0012", "清 官修", "政书"),
    ("钦定大清会典则例", "KR2m0013", "清 官修", "政书"),
    ("东都事略", "KR2d0007", "王称", "别史"),
    ("契丹国志", "KR2d0009", "叶隆礼", "别史"),
    ("大金国志", "KR2d0010", "宇文懋昭", "别史"),
    ("马氏南唐书", "KR2i0017", "马令", "载记"),
    ("陆氏南唐书", "KR2i0018", "陆游", "载记"),
    ("安南志略", "KR2i0020", "黎崱", "载记"),
    ("晏子春秋", "KR2g0003", "晏婴（旧题）", "传记"),
    ("古列女传", "KR2g0017", "刘向", "传记"),
    ("御批历代通鉴辑览", "KR2b0037", "清乾隆 敕撰", "编年"),
    ("资治通鉴考异", "KR2b0008", "司马光", "编年"),
    ("通鉴续编", "KR2b0034", "陈桱", "编年"),
    ("中兴小纪", "KR2b0018", "熊克", "编年"),
    ("靖康要录", "KR2b0029", "佚名", "编年"),
    ("元和郡县图志", "KR2k0003", "李吉甫", "地理"),
    ("太平寰宇记", "KR2k0004", "乐史", "地理"),
    ("元丰九域志", "KR2k0005", "王存 等", "地理"),
    ("方舆胜览", "KR2k0007", "祝穆", "地理"),
    ("徐霞客游记", "KR2k0135", "徐霞客", "地理"),
    ("天下郡国利病书", "KR2k0037", "顾炎武", "地理"),
    ("钦定日下旧闻考", "KR2k0036", "于敏中 等", "地理"),
    ("武林旧事", "KR2k0119", "周密", "地理"),
    ("入蜀记", "KR2g0056", "陆游", "地理"),
    ("吴船录", "KR2g0055", "范成大", "地理"),
    ("宋朝事实", "KR2m0004", "李攸", "政书"),
    ("建炎以来朝野杂记", "KR2m0005", "李心传", "政书"),
    ("唐大诏令集", "KR2f0010", "宋敏求", "诏令"),
    ("钦定大清通礼", "KR2m0035", "清乾隆 敕撰", "政书"),
    ("钦定历代职官表", "KR2l0015", "清乾隆 敕撰", "职官"),
    ("崇文总目", "KR2n0001", "王尧臣 等", "目录"),
    ("郡斋读书志", "KR2n0002", "晁公武", "目录"),
    ("直斋书录解题", "KR2n0005", "陈振孙", "目录"),
    ("唐鉴", "KR2o0003", "范祖禹", "史评"),
    ("萧氏续后汉书", "KR2d0012", "萧常", "别史"),
    ("郝氏续后汉书", "KR2d0013", "郝经", "别史"),
    ("元朝名臣事略", "KR2g0033", "苏天爵", "传记"),
    ("宋名臣言行录前集", "KR2g0024", "朱熹", "传记"),
    ("名臣碑传琬琰之集", "KR2g0025", "杜大珪", "传记"),
    ("江南野史", "KR2i0009", "龙衮", "载记"),
    ("钓矶立谈", "KR2i0008", "史虚白（旧题）", "载记"),
    ("三楚新录", "KR2i0013", "周羽翀", "载记"),
    ("蜀梼杌", "KR2i0016", "张唐英", "载记"),
    ("佛国记", "KR2k0136", "法显", "地理"),
    ("长安志", "KR2k0092", "宋敏求", "地理"),
    ("长安志图", "KR2k0096", "李好文", "地理"),
    ("游城南记", "KR2k0133", "张礼", "地理"),
    ("蛮书", "KR2i0007", "樊绰", "地理"),
    ("岭外代答", "KR2k0116", "周去非", "地理"),
    ("诸蕃志", "KR2k0139", "赵汝适", "地理"),
    ("东西洋考", "KR2k0145", "张燮", "地理"),
    ("朝鲜史略", "KR2i0022", "佚名", "载记"),
    ("高士传", "KR2g0018", "皇甫谧", "传记"),
    ("唐才子传", "KR2g0032", "辛文房", "传记"),
    ("伊洛渊源录", "KR2g0023", "朱熹", "传记"),
    ("元儒考略", "KR2g0041", "冯从吾", "传记"),
    ("明儒学案", "KR2g0046", "黄宗羲", "传记"),
    ("遂初堂书目", "KR2n0003", "尤袤", "目录"),
    ("千顷堂书目", "KR2n0010", "黄虞稷", "目录"),
    ("经义考", "KR2n0011", "朱彝尊", "目录"),
    ("六朝通鉴博议", "KR2o0010", "李焘", "史评"),
    ("旧闻证误", "KR2o0013", "李心传", "史评"),
    ("涉史随笔", "KR2o0009", "葛洪", "史评"),
    ("史通通释", "KR2o0002", "浦起龙", "史评"),
    ("宋大事记讲义", "KR2o0011", "吕中", "史评"),
    ("两汉诏令", "KR2f0011", "林虙 编", "诏令"),
    ("包孝肃奏议", "KR2f0013", "包拯", "诏令"),
    ("御选明臣奏议", "KR2f0041", "清乾隆 敕选", "诏令"),
    ("历代名臣奏议", "KR2f0039", "黄淮、杨士奇 等编", "诏令"),
    ("九朝编年备要", "KR2b0025", "陈均", "编年"),
    ("北狩见闻录", "KR2e0011", "曹勋", "杂史"),
    ("明会典", "KR2m0010", "申时行 等", "政书"),
    ("历代兵制", "KR2m0050", "陈傅良", "政书"),
    ("两朝纲目备要", "KR2b0030", "佚名", "编年"),
    ("西汉年纪", "KR2b0028", "王益之", "编年"),
    ("辽史拾遗", "KR2a0034", "厉鹗", "别史"),
    ("通鉴总类", "KR2h0002", "沈枢", "史钞"),
]

EDITION_NAMES = {"SBCK": "四部丛刊本", "WYG": "文渊阁四库全书本"}


def header_prop(text: str, key: str) -> str:
    match = re.search(rf"^#\+PROPERTY:\s*{re.escape(key)}\s+(.+?)\s*$", text, re.MULTILINE)
    return match.group(1).strip() if match else ""


def file_key(path: Path) -> tuple[int, str]:
    match = re.search(r"_(\d+)\.txt$", path.name)
    return (int(match.group(1)) if match else 10**9, path.name)


def extract_lines(text: str) -> list[tuple[int, str]]:
    lines: list[tuple[int, str]] = []
    for raw in text.splitlines():
        stripped = raw.strip()
        if not stripped or stripped.startswith("#"):
            continue
        raw = re.sub(r"<pb:[^>]+>", "", raw)
        for part in raw.split("¶"):
            part = re.sub(r"</?[A-Za-z][^>]*>", "", part)
            if not part.strip(" \t\u3000\r"):
                continue
            lead = len(part) - len(part.lstrip(" \t\u3000"))
            content = part.strip(" \t\u3000\r")
            if content:
                lines.append((lead, content))
    return lines


def to_paragraphs(lines: list[tuple[int, str]]) -> list[str]:
    paragraphs: list[str] = []
    buf: list[str] = []
    length = 0

    def flush() -> None:
        nonlocal buf, length
        if buf:
            paragraphs.append("".join(buf))
            buf = []
            length = 0

    baseline = 0
    if lines:
        baseline = Counter(lead for lead, _ in lines).most_common(1)[0][0]

    for lead, content in lines:
        deviates = abs(lead - baseline) >= 2
        short_heading = (
            deviates
            and len(content) <= 30
            and not re.search(r"[，。；：、！？]", content)
        )
        if buf and deviates:
            flush()
        buf.append(content)
        length += len(content)
        if short_heading or length >= 180:
            flush()
    flush()
    return paragraphs


def juan_heading(juan: str, index: int) -> str:
    value = juan.strip()
    if not value:
        return f"卷{index}"
    if value in {"0", "00", "000"}:
        return "卷首"
    if "卷" in value:
        return value
    if value.isdigit():
        return f"卷{value}"
    return value


def parse_juan(text: str) -> tuple[str, str, str, list[str]]:
    juan = header_prop(text, "JUAN")
    edition = header_prop(text, "BASEEDITION")
    title = ""
    match = re.search(r"^#\+TITLE:\s*(.+?)\s*$", text, re.MULTILINE)
    if match:
        title = match.group(1).strip()
    lines = extract_lines(text)
    return juan, edition, title, to_paragraphs(lines)


def build_book(title: str, repo_id: str, author: str, category: str, directory: Path) -> dict:
    if not directory.is_dir():
        raise FileNotFoundError(f"缺少源目录：{directory}")
    pattern = re.compile(rf"^{re.escape(repo_id)}_\d+\.txt$")
    files = sorted(
        [path for path in directory.glob("*.txt") if pattern.match(path.name)],
        key=file_key,
    )
    if not files:
        raise FileNotFoundError(f"{repo_id} 未找到 txt 原文文件")

    parts = [f"# {title}", ""]
    editions: list[str] = []
    missing = 0
    sections = 0
    for path in files:
        juan, edition, _source_title, paragraphs = parse_juan(
            path.read_text(encoding="utf-8-sig", errors="ignore")
        )
        if not paragraphs and not juan:
            continue
        sections += 1
        if edition and edition not in editions:
            editions.append(edition)
        parts.extend([f"## {juan_heading(juan, sections)}", ""])
        if paragraphs:
            parts.extend(["\n\n".join(paragraphs), ""])
        else:
            parts.extend(["（原文缺）", ""])
            missing += 1

    edition_label = "、".join(EDITION_NAMES.get(code, code) for code in editions) or "Kanripo 底本"
    parts[2:2] = [
        f"> 作者：{author}  ",
        f"> 底本：{edition_label}（Kanripo 漢籍リポジトリ，繁体原文）",
        "",
    ]
    content = re.sub(r"\n{3,}", "\n\n", "\n".join(parts)).strip() + "\n"
    output = OUT / f"{title}.md"
    output.write_text(content, encoding="utf-8", newline="\n")
    size = output.stat().st_size
    print(f"{title}: {sections} 卷/篇，{size / MB:.2f} MB，缺文 {missing}")
    return {
        "title": title,
        "author": author,
        "category": category,
        "sections": sections,
        "missing": missing,
        "size": size,
    }


def build_readme(records: list[dict]) -> None:
    rows = []
    for item in records:
        note_parts = []
        if item["missing"]:
            note_parts.append(f"{item['missing']} 卷原文缺")
        translation = OUT / f"{item['title']}（白话文）.md"
        if translation.exists():
            note_parts.append("有白话全译")
        trans_link = (
            f"[白话](<{item['title']}（白话文）.md>)" if translation.exists() else "—"
        )
        rows.append(
            f"| {item['title']} | {item['author'] or '—'} | {item['category']} | "
            f"{item['sections']} | [{item['size'] / 1024:.0f} KB](<{item['title']}.md>) | "
            f"{trans_link} | {'；'.join(note_parts)} |"
        )
    text = (
        "# 历史典籍\n\n"
        "[← 返回总目录](../README.md)\n\n"
        "史部典籍，以编年、纪事本末、纲目、别史、载记、政书、诏令、地理、职官、目录、传记、史钞与史评为主。"
        "以繁体原文为主，部分篇目附现代汉语白话译文；可与「二十四史」「资治通鉴」互参。\n\n"
        "| 书名 | 作者 | 类别 | 卷/篇 | 原文 | 白话 | 说明 |\n"
        "| --- | --- | --- | ---: | --- | --- | --- |\n"
        + "\n".join(rows)
        + "\n\n## 来源与说明\n\n"
        "- 底本：Kanripo 漢籍リポジトリ（四部丛刊、文渊阁四库全书等系统），逐卷合并为单文件。\n"
        "- 原文均为公版；Kanripo 录入整理数据的使用请遵循上游仓库说明。\n"
        "- 底本中的双行夹注以括号保留；部分篇目附现代汉语白话全译，译文仅供对照参考。\n"
    )
    (OUT / "README.md").write_text(text, encoding="utf-8", newline="\n")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", default="/tmp/krp")
    args = parser.parse_args()
    source = Path(args.source)
    OUT.mkdir(parents=True, exist_ok=True)
    records = []
    for title, repo_id, author, category in BOOKS:
        records.append(build_book(title, repo_id, author, category, source / repo_id))
    build_readme(records)
    keep = {"README.md"}
    for title, *_ in BOOKS:
        keep.add(f"{title}.md")
        keep.add(f"{title}（白话文）.md")
    for path in OUT.glob("*.md"):
        if path.name not in keep:
            path.unlink()
            print(f"清理已移除书目：{path.name}")
    print(f"total: {len(records)} books, {sum(item['size'] for item in records) / MB:.1f} MB")
    return 0


if __name__ == "__main__":
    sys.exit(main())
