#!/usr/bin/env python3
"""
wechat-illustrator · article2images.py

读一篇 markdown 文章 → 自动生成整套配图。

抽取规则（详见 references/content-extraction.md）:
  - 文章 h1 → 主标题
  - 文章顶部 quote 块（> ...）→ 系列名 / 期号 / 字数
  - 文章 h2 → 章节分隔图（每个 h2 出 1 张）
  - 显式 **粗体段落**（独立成段、整段加粗）→ 候选金句
  - 末尾的判断/收束句 → 数据卡片候选

用法:
  python3 article2images.py /path/to/article.md
    → 输出到 article.md 所在目录的 配图/ 子目录

  python3 article2images.py article.md --out /path/to/out --author "公众号名" --skip xhs
"""

import argparse
import re
import sys
from datetime import datetime
from pathlib import Path

from render import render

# 圆圈数字（① ② ③ ④ ⑤ ⑥ ⑦ ⑧ ⑨ ⑩）
NUMERALS = ["①", "②", "③", "④", "⑤", "⑥", "⑦", "⑧", "⑨", "⑩"]


def parse_article(md_path: Path) -> dict:
    """从 markdown 抽出结构化数据。"""
    text = md_path.read_text(encoding="utf-8")
    lines = text.split("\n")

    result = {
        "title": "",
        "subtitle": "",
        "series": "",
        "issue": "",
        "word_count": "",
        "chapters": [],   # [{numeral, num, title, subtitle}]
        "quotes": [],     # [str]
    }

    # h1（第一个 # 标题）
    for line in lines:
        m = re.match(r"^#\s+(.+)$", line.strip())
        if m:
            result["title"] = m.group(1).strip()
            break

    # 顶部引用块（h1 之后、第一个 --- 之前的 > 行）
    in_top_quote = False
    quote_lines = []
    h1_seen = False
    for line in lines:
        stripped = line.strip()
        if not h1_seen:
            if re.match(r"^#\s+", stripped):
                h1_seen = True
            continue
        if stripped.startswith("---"):
            break
        if stripped.startswith(">"):
            quote_lines.append(stripped.lstrip(">").strip())
            in_top_quote = True
        elif in_top_quote and stripped == "":
            continue

    # 解析顶部 quote：
    #   line 0 → series + issue（如 "「系列名」· 开篇"）
    #   line 1 → 字数（"约 3400 字"）
    if quote_lines:
        first = quote_lines[0]
        # 找系列名（书名号或全角引号包围）
        series_match = re.search(r'[「『《](.+?)[」』》]', first)
        if series_match:
            result["series"] = series_match.group(1)
        # 期号关键词
        if "开篇" in first or "Vol.01" in first or "01" in first:
            result["issue"] = "VOL.01 · 开篇" if "开篇" in first else "VOL.01"
        # 字数
        for ql in quote_lines:
            wm = re.search(r"约\s*(\d+)\s*字", ql)
            if wm:
                result["word_count"] = f"{wm.group(1)} 字"
                break

    # h2（章节）
    chapter_idx = 0
    for i, line in enumerate(lines):
        m = re.match(r"^##\s+(.+)$", line.strip())
        if not m:
            continue
        raw_title = m.group(1).strip()
        # 拆 "① 前提变了：他不和世界'讲道理'，他跟市场'算账'"
        # numeral / chapter_num / title / subtitle
        num_match = re.match(r"^([①②③④⑤⑥⑦⑧⑨⑩])\s*(.+)", raw_title)
        if num_match:
            numeral = num_match.group(1)
            rest = num_match.group(2)
        else:
            numeral = NUMERALS[chapter_idx] if chapter_idx < len(NUMERALS) else "•"
            rest = raw_title
        # rest 里如果有 "："拆主副
        if "：" in rest:
            ch_title, ch_sub = rest.split("：", 1)
        elif ":" in rest:
            ch_title, ch_sub = rest.split(":", 1)
        else:
            ch_title, ch_sub = rest, ""
        result["chapters"].append({
            "numeral": numeral,
            "num": f"{chapter_idx + 1:02d}",
            "title": ch_title.strip(),
            "subtitle": ch_sub.strip(),
        })
        chapter_idx += 1

    # 候选金句：整段被 ** 包围（粗体段落，作为独立段）
    # 例如:  **AI 只是放大我写的判断或者润色，而不能取代。**
    in_code = False
    for line in lines:
        if line.strip().startswith("```"):
            in_code = not in_code
            continue
        if in_code:
            continue
        # 整段加粗：去掉首尾空白后形如 **...**
        s = line.strip()
        m = re.match(r"^\*\*(.+?)\*\*$", s)
        if m and 8 <= len(m.group(1)) <= 80:
            quote_text = m.group(1).strip()
            # 去掉嵌套的 ** 标记
            quote_text = re.sub(r"\*+", "", quote_text)
            if quote_text not in result["quotes"]:
                result["quotes"].append(quote_text)

    # 副标：从 h1 截取或用第一个 quote 的金句
    if result["quotes"]:
        result["subtitle"] = result["quotes"][0]

    return result


def derive_subtitle(article: dict) -> str:
    """如果没有显式副标，挑一个简短的金句作 subtitle。"""
    for q in article["quotes"]:
        if 12 <= len(q) <= 36:
            return q
    return article.get("subtitle", "")


def make_issue(article: dict) -> str:
    """组装 ISSUE 字段。"""
    parts = []
    if article["issue"]:
        parts.append(article["issue"])
    if article["word_count"]:
        parts.append(article["word_count"])
    return " · ".join(parts) if parts else "VOL.01"


def generate_set(article: dict, out_dir: Path, author: str, skip: list, limit_quotes: int):
    """生成整套图。"""
    title = article["title"] or "未命名"
    subtitle = derive_subtitle(article)
    series = article["series"] or "Series"
    issue = make_issue(article)
    date_str = datetime.now().strftime("%Y.%m")

    common = {"SERIES": series, "ISSUE": issue, "AUTHOR": author}

    out_dir.mkdir(parents=True, exist_ok=True)

    seq = 1
    manifest = []

    def step(template, filename, data):
        nonlocal seq
        if template in skip:
            return
        out = out_dir / filename
        merged = {**common, **data}
        render(template, merged, out, scale=2)
        manifest.append((template, filename))
        seq += 1

    # 1. 头图
    step("cover", f"{seq:02d}-cover.png", {
        "TITLE": title,
        "SUBTITLE": subtitle,
    })

    # 2. 方形封面
    step("square", f"{seq:02d}-square.png", {
        "TITLE": title,
        "SUBTITLE": subtitle,
        "DATE": date_str,
    })

    # 3. 章节分隔（每个 h2 一张）
    for ch in article["chapters"]:
        step("divider", f"{seq:02d}-divider-{ch['num']}.png", {
            "NUMERAL": ch["numeral"],
            "CHAPTER_NUM": ch["num"],
            "CHAPTER_TITLE": ch["title"],
            "CHAPTER_SUB": ch["subtitle"],
        })

    # 4. 金句卡片（最多 limit_quotes 张）
    for i, q in enumerate(article["quotes"][:limit_quotes]):
        step("quote", f"{seq:02d}-quote-{i+1:02d}.png", {
            "QUOTE_TEXT": q,
            "ATTRIBUTION_TITLE": title,
            "ATTRIBUTION_NOTE": series,
        })

    # 5. 小红书钩子图（用第一个金句作 hook）
    if article["quotes"]:
        hook = article["quotes"][0]
        # 副钩子用第二个金句；body_list 用接下来 3 个金句
        subhook = article["quotes"][1] if len(article["quotes"]) > 1 else subtitle
        list_html = ""
        for i, q in enumerate(article["quotes"][2:5]):
            list_html += f'<div class="body-item"><span class="body-numeral">{NUMERALS[i]}</span><span>{q}</span></div>\n'
        step("xhs", f"{seq:02d}-xhs.png", {
            "HOOK": hook,
            "SUBHOOK": subhook,
            "BODY_LIST": list_html,
            "CTA": f"→ 公众号搜索「{author}」看完整版",
            "DATE": date_str,
        })

    # 写一份 manifest
    manifest_path = out_dir / "_manifest.txt"
    manifest_path.write_text(
        f"标题: {title}\n系列: {series}\n期号: {issue}\n\n生成清单:\n" +
        "\n".join(f"  - {fn} ({tpl})" for tpl, fn in manifest),
        encoding="utf-8"
    )

    print(f"\n📦 共 {len(manifest)} 张图 → {out_dir}")
    print(f"📋 清单见: {manifest_path}")


def main():
    parser = argparse.ArgumentParser(description="markdown 文章 → 整套公众号配图")
    parser.add_argument("article", help="markdown 文章路径")
    parser.add_argument("--out", help="输出目录（默认: 文章所在目录/配图）")
    parser.add_argument("--author", default="Author", help="作者/公众号名（显示在右下）")
    parser.add_argument("--skip", default="", help="跳过哪些模板，逗号分隔（如 'xhs,data'）")
    parser.add_argument("--limit-quotes", type=int, default=3, help="最多生成几张金句卡（默认 3）")
    args = parser.parse_args()

    md_path = Path(args.article).expanduser().resolve()
    if not md_path.exists():
        sys.exit(f"❌ 文章不存在: {md_path}")

    out_dir = Path(args.out).expanduser().resolve() if args.out else md_path.parent / "配图"
    skip = [s.strip() for s in args.skip.split(",") if s.strip()]

    article = parse_article(md_path)
    print(f"📄 解析完成: 《{article['title']}》")
    print(f"   系列: {article['series'] or '(未识别)'}")
    print(f"   章节数: {len(article['chapters'])}")
    print(f"   候选金句: {len(article['quotes'])}")
    print()

    generate_set(article, out_dir, args.author, skip, args.limit_quotes)


if __name__ == "__main__":
    main()
