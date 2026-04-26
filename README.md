# Leezea · Chinese Long-form Article Illustrator

> 把一篇 markdown 文章 → 一整套高清公众号 / 视频号 / 小红书配图。
> Turn a markdown article into a full set of WeChat / Xiaohongshu illustrations.

**Claude Code Skill** · 12 layouts · brand-v1 magazine theme · Chromium-rendered @2x PNG.

---

## What it generates

**6 packaging layouts**（直接套已有文字）：

| Template | Size | Use |
|---|---|---|
| `cover` | 900×383 | 公众号头图 / WeChat article banner |
| `square` | 1080×1080 | 视频号封面 / 朋友圈 / 小红书首图 |
| `quote` | 1200×900 | 金句卡片 / Pull-quote card |
| `data` | 1200×900 | 大数字 / 反主流判断卡 / Hero stat card |
| `divider` | 1200×400 | 章节分隔图 / Chapter divider |
| `xhs` | 1242×1660 | 小红书钩子图 / Xiaohongshu hook slide |

**6 concept layouts**（拆解内容→视觉结构）：

| Template | Size | Use |
|---|---|---|
| `compare` | 1200×900 | 左右两栏对比 / Side-by-side comparison |
| `flow` | 1600×900 | 横向流程 / Linear process |
| `metaphor` | 1200×900 | A→B 隐喻 / State transition |
| `structure` | 1200×1200 | 中心+辐射 / Central node with satellites |
| `matrix` | 1200×1200 | 四象限 / 2×2 matrix |
| `timeline` | 1600×800 | 时间线 / Timeline |

All output is **@2x PNG** with Chinese serif (Noto Serif SC) + sans (Inter / Noto Sans SC) + mono (IBM Plex Mono).

---

## Installation

```bash
# Clone into Claude Code skills dir
git clone https://github.com/<YOUR_USERNAME>/leezea.git ~/.claude/skills/leezea

# Install dependencies
pip install playwright
python3 -m playwright install chromium
```

That's it. Restart Claude Code and the skill auto-registers.

---

## Usage

### A. One-shot: markdown → full image set

```bash
python3 ~/.claude/skills/leezea/scripts/article2images.py \
  path/to/article.md \
  --author "Your Pen Name" \
  --out path/to/output-dir
```

The script reads `# h1` → title, `## h2` → chapter dividers, `**bold paragraphs**` → quote candidates, and a top `> blockquote` → series + issue metadata. Outputs cover + square + dividers + quote cards + Xiaohongshu hook into the output dir.

### B. Single image (most useful for concept diagrams)

```bash
python3 ~/.claude/skills/leezea/scripts/render.py \
  --template compare \
  --data-file examples/compare.json \
  --out my-compare.png
```

Each template has a sample payload in `examples/`. Copy one, edit the fields, render.

### C. Through Claude Code

Just say "用 leezea 给这篇文章配全套图" or "用 leezea 画个'A vs B'的对比图，A 是 ..., B 是 ...". The agent reads `SKILL.md` and figures out the rest.

---

## Customizing the theme

Default theme is **brand-v1** — magazine-feel: ivory paper, near-black ink, single slate-blue accent, hairlines.

To customize, edit `assets/base.css` lines 12–30 (the `:root` block):

```css
:root {
  --paper:      #F6F1E3;  /* canvas background */
  --ink:        #1D1D1F;  /* headlines + body */
  --accent:     #2C3E50;  /* single accent color (links, rules, badges) */
  --rule:       #D9D4C8;  /* hairlines */
  --paper-tint: #EDEAE0;  /* card background */
  --meta:       #7A8C80;  /* secondary text */

  --font-serif: 'Noto Serif SC', 'Playfair Display', serif;
  --font-sans:  'Inter', 'Noto Sans SC', sans-serif;
  --font-mono:  'IBM Plex Mono', 'SF Mono', monospace;
}
```

All 12 templates use these CSS variables — change once, all templates update.

**Don't**:
- Use multiple accent colors (visual cohesion breaks immediately)
- Add emoji to templates (use Unicode ① ② ③ ④ or Lucide icons instead)
- Use red / orange / warm-brown / brass — the default theme is intentionally cool & cerebral; warm palettes need a different visual system

---

## Example output

After running on a 4000-word article:

```
配图/
├── 01-cover.png            (900×383)
├── 02-square.png           (1080×1080)
├── 03-divider-01.png       (1200×400)
├── 04-divider-02.png
├── ...
├── 14-quote-01.png         (1200×900)
├── 15-quote-02.png
├── 16-quote-03.png
└── 17-xhs.png              (1242×1660)
```

Plus any concept figures (compare / flow / metaphor / ...) you generate via `render.py`.

---

## Why this skill

The default theme is opinionated — built for long-form Chinese content where the writer wants a **clean, magazine-feel, time-resistant** look (think *Monocle*, *A Book Apart*, *The Browser*). It deliberately avoids the "course-seller" aesthetic (loud colors, screaming bold, decorative gradients) and the "consumer-app UI" aesthetic (rounded shadows, illustration mascots, emoji).

If your content lives in this register — measured judgment, contrarian observation, slow-burn ideas — the defaults will fit. If not, fork it and rebuild the `:root` block; the layout system is theme-agnostic.

---

## Acknowledgments

Layout philosophy borrowed from [`guizang-ppt-skill`](https://github.com/op7418/guizang-ppt-skill) (typography hierarchy, hairline craft, restraint over decoration). Used to bootstrap the visual language of this skill.

## License

MIT — see [LICENSE](LICENSE).
