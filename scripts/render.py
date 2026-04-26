#!/usr/bin/env python3
"""
wechat-illustrator · render.py

把 templates/<name>.html + 一份 JSON 数据 → @2x PNG。

用 chromium headless 二进制 + subprocess（绕开 Playwright Python wrapper
在 Python 3.14 上的 greenlet 兼容问题）。

支持两类模板:
  · 包装类（cover / square / quote / data / divider / xhs）
  · 概念类（compare / flow / metaphor / structure / matrix / timeline）

用法:
  python3 render.py --template compare --data '{"title":"...","left":{"label":"...","rows":["a","b"]},"right":{...}}'
  python3 render.py --template flow --data-file payload.json --out flow.png
"""

import argparse
import html as html_lib
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parent.parent
TEMPLATES_DIR = SKILL_ROOT / "assets" / "templates"


def find_chromium() -> str:
    pw_cache = Path.home() / "Library/Caches/ms-playwright"
    candidates = []
    if pw_cache.exists():
        for d in pw_cache.glob("chromium_headless_shell-*/chrome-mac/headless_shell"):
            candidates.append(d)
        for d in pw_cache.glob("chromium-*/chrome-mac/Chromium.app/Contents/MacOS/Chromium"):
            candidates.append(d)
    candidates += [
        Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"),
        Path("/Applications/Chromium.app/Contents/MacOS/Chromium"),
    ]
    for c in candidates:
        if c.exists():
            return str(c)
    sys.exit("❌ 找不到 chromium 二进制。运行: python3 -m playwright install chromium")


CHROMIUM = find_chromium()

CANVAS_SIZES = {
    # 包装类
    "cover":    (900, 383),
    "square":   (1080, 1080),
    "quote":    (1200, 900),
    "data":     (1200, 900),
    "divider":  (1200, 400),
    "xhs":      (1242, 1660),
    # 概念类
    "compare":  (1200, 900),
    "flow":     (1600, 900),
    "metaphor": (1200, 900),
    "structure":(1200, 1200),
    "matrix":   (1200, 1200),
    "timeline": (1600, 800),
}

DEFAULTS = {
    "cover":    {"TITLE": "标题占位", "SUBTITLE": "副标占位", "SERIES": "系列名", "ISSUE": "VOL.01", "AUTHOR": "公众号名"},
    "square":   {"TITLE": "标题占位", "SUBTITLE": "副标", "SERIES": "系列名", "ISSUE": "VOL.01", "AUTHOR": "公众号名", "DATE": "2026.04"},
    "quote":    {"QUOTE_TEXT": "金句占位", "ATTRIBUTION_TITLE": "文章标题", "ATTRIBUTION_NOTE": "出处补充", "SERIES": "系列名", "ISSUE": "VOL.01", "AUTHOR": "公众号名"},
    "data":     {"LABEL": "判断", "BIG_TEXT": "占位", "DESCRIPTION": "解释占位", "SOURCE": "出处", "SERIES": "系列名", "ISSUE": "VOL.01", "AUTHOR": "公众号名"},
    "divider":  {"NUMERAL": "①", "CHAPTER_NUM": "01", "CHAPTER_TITLE": "章节标题", "CHAPTER_SUB": "章节副标", "SERIES": "系列名"},
    "xhs":      {"HOOK": "钩子占位", "SUBHOOK": "副钩子", "BODY_LIST": "", "CTA": "→ 公众号搜索 XXX 看完整版", "SERIES": "系列名", "ISSUE": "VOL.01", "AUTHOR": "公众号名", "DATE": "2026.04"},
    # 概念类的默认值仅占位，真实使用必须传 data
    "compare":  {"TITLE": "对比图", "SUBTITLE": "", "LEFT_LABEL": "旧", "RIGHT_LABEL": "新", "LEFT_ROWS": "", "RIGHT_ROWS": "", "FIGURE_NO": "01", "SERIES": "系列名", "ISSUE": "VOL.01", "AUTHOR": "公众号名"},
    "flow":     {"TITLE": "流程图", "SUBTITLE": "", "STEPS_HTML": "", "N_STEPS": "4", "FIGURE_NO": "02", "SERIES": "系列名", "ISSUE": "VOL.01", "AUTHOR": "公众号名"},
    "metaphor": {"TITLE": "隐喻", "SUBTITLE": "", "FROM_LABEL": "A", "FROM_DESC": "", "TO_LABEL": "B", "TO_DESC": "", "TRANSFORM": "演变", "FIGURE_NO": "03", "SERIES": "系列名", "ISSUE": "VOL.01", "AUTHOR": "公众号名"},
    "structure":{"TITLE": "结构图", "SUBTITLE": "", "CENTER": "中心", "NODES_HTML": "", "SVG_LINES": "", "FIGURE_NO": "04", "SERIES": "系列名", "ISSUE": "VOL.01", "AUTHOR": "公众号名"},
    "matrix":   {"TITLE": "矩阵", "SUBTITLE": "", "X_LABEL": "X", "X_LEFT": "低", "X_RIGHT": "高", "Y_LABEL": "Y", "Y_TOP": "高", "Y_BOTTOM": "低", "QUADRANTS_HTML": "", "FIGURE_NO": "05", "SERIES": "系列名", "ISSUE": "VOL.01", "AUTHOR": "公众号名"},
    "timeline": {"TITLE": "时间线", "SUBTITLE": "", "EVENTS_HTML": "", "N_EVENTS": "4", "FIGURE_NO": "06", "SERIES": "系列名", "ISSUE": "VOL.01", "AUTHOR": "公众号名"},
}


# ============================================================
# 概念图 preprocess: 把 high-level data → 模板字段
# ============================================================

def _esc(s: str) -> str:
    return html_lib.escape(str(s) if s is not None else "")


def _rows_html(rows):
    return "\n".join(f'<div class="row">{_esc(r)}</div>' for r in rows or [])


def prep_compare(d):
    out = dict(d)
    left = d.get("left", {})
    right = d.get("right", {})
    out["LEFT_LABEL"] = left.get("label", "")
    out["RIGHT_LABEL"] = right.get("label", "")
    out["LEFT_ROWS"] = _rows_html(left.get("rows"))
    out["RIGHT_ROWS"] = _rows_html(right.get("rows"))
    return out


def prep_flow(d):
    out = dict(d)
    steps = d.get("steps", [])
    parts = []
    for i, s in enumerate(steps, start=1):
        parts.append(
            f'<div class="step">'
            f'<div class="step-num">{i:02d}</div>'
            f'<div class="step-label">{_esc(s.get("label",""))}</div>'
            f'<div class="step-desc">{_esc(s.get("desc",""))}</div>'
            f'</div>'
        )
    out["STEPS_HTML"] = "\n".join(parts)
    out["N_STEPS"] = str(max(len(steps), 1))
    return out


def prep_metaphor(d):
    out = dict(d)
    fr = d.get("from", {})
    to = d.get("to", {})
    out["FROM_LABEL"] = fr.get("label", "")
    out["FROM_DESC"] = fr.get("desc", "")
    out["TO_LABEL"] = to.get("label", "")
    out["TO_DESC"] = to.get("desc", "")
    out["TRANSFORM"] = d.get("transform", "演变")
    return out


def prep_structure(d):
    out = dict(d)
    out["CENTER"] = d.get("center", "")
    nodes = d.get("nodes", [])
    n = len(nodes)
    # 三元: top / bottom-left / bottom-right
    # 四元: top-left / top-right / bottom-left / bottom-right
    if n == 3:
        positions = ["top", "bottom-left", "bottom-right"]
    elif n == 4:
        positions = ["top-left", "top-right", "bottom-left", "bottom-right"]
    elif n == 2:
        positions = ["bottom-left", "bottom-right"]
    else:
        positions = ["top", "bottom-left", "bottom-right"][:n]

    parts = []
    # SVG 视口 1040×880（template 里写死）
    # 中心点 (520, 440)。卫星节点的 viewBox 坐标（与 CSS 大致对齐）
    sat_centers = {
        "top":          (520, 80),
        "top-left":     (170, 80),
        "top-right":    (870, 80),
        "bottom-left":  (170, 700),
        "bottom-right": (870, 700),
    }
    cx, cy = 520, 440
    line_parts = []
    for pos, node in zip(positions, nodes):
        sx, sy = sat_centers.get(pos, (520, 80))
        line_parts.append(
            f'<line x1="{cx}" y1="{cy}" x2="{sx}" y2="{sy}" '
            f'stroke="#D9D4C8" stroke-width="1.5" stroke-dasharray="6,5"/>'
        )
        parts.append(
            f'<div class="satellite" data-pos="{pos}">'
            f'<div class="satellite-tag">{_esc(node.get("tag", "维度"))}</div>'
            f'<div class="satellite-label">{_esc(node.get("label",""))}</div>'
            f'<div class="satellite-desc">{_esc(node.get("desc",""))}</div>'
            f'</div>'
        )
    out["NODES_HTML"] = "\n".join(parts)
    out["SVG_LINES"] = "\n".join(line_parts)
    return out


def prep_matrix(d):
    out = dict(d)
    x_axis = d.get("x_axis", {})
    y_axis = d.get("y_axis", {})
    out["X_LABEL"] = x_axis.get("label", "")
    out["X_LEFT"] = x_axis.get("left", "")
    out["X_RIGHT"] = x_axis.get("right", "")
    out["Y_LABEL"] = y_axis.get("label", "")
    out["Y_TOP"] = y_axis.get("top", "")
    out["Y_BOTTOM"] = y_axis.get("bottom", "")

    # quadrants: list of {position: tl|tr|bl|br, label, items[], highlight?}
    quads = d.get("quadrants", [])
    by_pos = {q.get("position"): q for q in quads}
    parts = []
    pos_tags = {
        "tl": "QUAD I · ↖",
        "tr": "QUAD II · ↗",
        "bl": "QUAD III · ↙",
        "br": "QUAD IV · ↘",
    }
    for pos in ["tl", "tr", "bl", "br"]:
        q = by_pos.get(pos, {})
        items = q.get("items", []) or []
        items_html = "\n".join(f'<li class="q-item">{_esc(it)}</li>' for it in items)
        highlight = "true" if q.get("highlight") else "false"
        parts.append(
            f'<div class="quadrant {pos}" data-highlight="{highlight}">'
            f'<div class="q-tag">{pos_tags[pos]}</div>'
            f'<div class="q-name">{_esc(q.get("label","—"))}</div>'
            f'<ul class="q-items">{items_html}</ul>'
            f'</div>'
        )
    out["QUADRANTS_HTML"] = "\n".join(parts)
    return out


def prep_timeline(d):
    out = dict(d)
    events = d.get("events", [])
    parts = []
    for e in events:
        major = "true" if e.get("major") else "false"
        parts.append(
            f'<div class="event" data-major="{major}">'
            f'<div class="event-date">{_esc(e.get("date",""))}</div>'
            f'<div class="event-label">{_esc(e.get("label",""))}</div>'
            f'<div class="event-note">{_esc(e.get("note",""))}</div>'
            f'</div>'
        )
    out["EVENTS_HTML"] = "\n".join(parts)
    out["N_EVENTS"] = str(max(len(events), 1))
    return out


PREPROCESSORS = {
    "compare": prep_compare,
    "flow": prep_flow,
    "metaphor": prep_metaphor,
    "structure": prep_structure,
    "matrix": prep_matrix,
    "timeline": prep_timeline,
}


# ============================================================
# 核心: fill template + 渲染 PNG
# ============================================================

def fill_template(template_name: str, data: dict) -> str:
    template_path = TEMPLATES_DIR / f"{template_name}.html"
    if not template_path.exists():
        sys.exit(f"❌ 模板不存在: {template_path}")

    # 概念图先 preprocess
    if template_name in PREPROCESSORS:
        data = PREPROCESSORS[template_name](data)

    html = template_path.read_text(encoding="utf-8")
    merged = {**DEFAULTS.get(template_name, {}), **{k.upper(): v for k, v in data.items()}}

    def repl(match):
        key = match.group(1)
        val = merged.get(key, "")
        return str(val) if val is not None else ""

    return re.sub(r"\{\{([A-Z_]+)\}\}", repl, html)


def render(template_name: str, data: dict, out_path: Path, scale: int = 2):
    if template_name not in CANVAS_SIZES:
        sys.exit(f"❌ 未知模板: {template_name}（可选: {list(CANVAS_SIZES.keys())}）")

    width, height = CANVAS_SIZES[template_name]
    html = fill_template(template_name, data)

    with tempfile.NamedTemporaryFile(
        mode="w", suffix=".html", delete=False, encoding="utf-8",
        dir=str(TEMPLATES_DIR), prefix="_tmp_"
    ) as f:
        tmp_path = Path(f.name)
        f.write(html)

    out_path = out_path.resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)

    cmd = [
        CHROMIUM,
        "--headless",
        "--no-sandbox",
        "--disable-gpu",
        "--hide-scrollbars",
        "--default-background-color=00000000",
        f"--force-device-scale-factor={scale}",
        f"--window-size={width},{height}",
        f"--screenshot={out_path}",
        "--virtual-time-budget=4000",
        f"file://{tmp_path}",
    ]

    try:
        result = subprocess.run(cmd, capture_output=True, timeout=30)
        if result.returncode != 0:
            print(f"⚠️  chromium 报错:\n{result.stderr.decode(errors='ignore')[:500]}")
        if not out_path.exists():
            sys.exit(f"❌ 截图失败: {out_path} 未生成")
    finally:
        tmp_path.unlink(missing_ok=True)

    print(f"✅ {template_name} → {out_path.name}")


def main():
    parser = argparse.ArgumentParser(description="wechat-illustrator 单图渲染")
    parser.add_argument("--template", required=True, choices=list(CANVAS_SIZES.keys()))
    parser.add_argument("--data", help="JSON 字符串")
    parser.add_argument("--data-file", help="JSON 文件路径")
    parser.add_argument("--out", required=True, help="输出 PNG 路径")
    parser.add_argument("--scale", type=int, default=2, help="device scale factor（默认 2 = @2x）")
    args = parser.parse_args()

    if args.data and args.data_file:
        sys.exit("❌ --data 和 --data-file 二选一")

    data = {}
    if args.data:
        data = json.loads(args.data)
    elif args.data_file:
        data = json.loads(Path(args.data_file).read_text(encoding="utf-8"))

    render(args.template, data, Path(args.out), args.scale)


if __name__ == "__main__":
    main()
