---
name: leezea
description: 把 markdown 文章自动生成全套中文公众号 / 视频号 / 小红书配图 — 6 类包装图（头图 / 方形封面 / 金句卡 / 数据卡 / 章节分隔 / 小红书钩子）+ 6 类概念图（对比 / 流程 / 隐喻 / 结构 / 矩阵 / 时间线）。米底 + 衬线 + 单冷色调的杂志感视觉，HTML/CSS 模板 + Chromium 渲染输出 @2x PNG。当用户说"配图""出封面""做小红书图""给文章生图""画个对比图""画个流程图"时使用。
---

# Leezea · 中文长文配图生成器

## 这个 Skill 做什么

12 个 HTML/CSS 模板 + Chromium headless 渲染管线，把一段 markdown / 一份结构化 JSON → 高清 @2x PNG。设计语言是"电子杂志 + 电子墨水"：米底大留白、衬线大字、单一冷色强调、双细线工艺、Lucide 风格不用 emoji。

**12 类模板**：

### 包装类（直接套已有文字）

| 模板 | 尺寸（CSS 像素） | 用途 |
|---|---|---|
| `cover` | 900×383（2.35:1） | 公众号文章头图 |
| `square` | 1080×1080 | 视频号 / 朋友圈 / 小红书首图 |
| `quote` | 1200×900 | 金句卡片，正文 / 转发素材 |
| `data` | 1200×900 | 大数字 / 反主流判断卡 |
| `divider` | 1200×400 | 章节分隔图 |
| `xhs` | 1242×1660（3:4） | 小红书引流钩子图 |

### 概念类（拆解内容→视觉结构）

| 模板 | 尺寸 | 用途 |
|---|---|---|
| `compare` | 1200×900 | 左右两栏对比（before/after、A vs B） |
| `flow` | 1600×900 | 横向流程箭头（步骤 1→2→3→4） |
| `metaphor` | 1200×900 | A→B 隐喻 / 状态变化 |
| `structure` | 1200×1200 | 中心+辐射结构（三/四元） |
| `matrix` | 1200×1200 | 四象限矩阵 |
| `timeline` | 1600×800 | 横向时间线 / 演化图 |

## 何时使用

**合适**：
- 写完一篇公众号长文，要"全套配图"（封面 + 章节图 + 金句 + 小红书钩子）
- 文章里有"四变对比""借势 vs 生态""黑箱→乐高"这类**论证性概念图**需求
- 系列文章要保持**统一视觉语言**

**不合适**：
- 真人照片 / 复杂插画 / 信息图表（用专业工具或 illustration skill）
- 单张高度自定义版面（直接写 HTML 更快）

## 工作流

### 模式 A · 一键全套（包装图）

```bash
python3 ~/.claude/skills/leezea/scripts/article2images.py \
  /path/to/article.md \
  --author "你的笔名 / 公众号名" \
  --out /path/to/output-dir
```

脚本会：
1. 读 markdown，抽 h1（标题）/ h2（章节）/ 顶部 quote 块（系列+期号）/ 整段加粗（候选金句）
2. 自动生成：1 张头图 + 1 张方形封面 + N 张章节分隔图（每个 ##）+ 最多 3 张金句卡 + 1 张小红书钩子
3. 输出到 `--out`（默认: 文章同级 `配图/` 目录），文件名带序号

### 模式 B · 单图按需（最常用于概念图）

```bash
python3 ~/.claude/skills/leezea/scripts/render.py \
  --template compare \
  --data-file payload.json \
  --out fig-01.png
```

或者 inline JSON：

```bash
python3 .../render.py --template flow \
  --data '{"title":"四步法","steps":[{"label":"拆解","desc":"..."}]}' \
  --out flow.png
```

### 模式 C · agent 模式（用户说话即可）

用户说："给我刚写的这篇做封面 + 3 张金句卡 + 一张'四变对比'的图"

agent 应该：
1. 找到 markdown 文章（路径不明就问）
2. 读 md，提取 title / subtitle / 候选金句
3. **金句让用户挑**（不要 AI 自动选——金句是用户的判断，不该外包）
4. 概念图（compare/flow/...）让用户口述结构，agent 转 JSON 调 render.py
5. 输出到 `配图/`，列清单

## 模板字段 schema

12 个模板的字段都见 `examples/<template>.json` 里的样例 payload。复制一份改字段就能跑。

**包装类（用占位符 `{{KEY}}` 替换）**：
- 共享：`series`, `issue`, `author`
- `cover` / `square` / `quote` / `data` / `divider` / `xhs` 各有特定字段

**概念类（结构化数据，render.py 内部 preprocess）**：

```jsonc
// compare
{"title":"...","subtitle":"...",
 "left":{"label":"A","rows":["..."]},
 "right":{"label":"B","rows":["..."]},
 "figure_no":"01"}

// flow
{"title":"...","steps":[{"label":"...","desc":"..."}]}

// metaphor
{"title":"...","from":{"label":"A","desc":"..."},
 "to":{"label":"B","desc":"..."},"transform":"催化剂"}

// structure
{"title":"...","center":"...","nodes":[
  {"tag":"维度·1","label":"...","desc":"..."}]}
// nodes 数量: 2 / 3 / 4，自动定位

// matrix
{"title":"...","x_axis":{"label":"X","left":"低","right":"高"},
 "y_axis":{"label":"Y","top":"高","bottom":"低"},
 "quadrants":[{"position":"tr","label":"...","items":[...],"highlight":true}]}

// timeline
{"title":"...","events":[
  {"date":"...","label":"...","note":"...","major":true}]}
```

## 视觉规格 · 默认主题

写在 `assets/base.css` 顶部 `:root` 块。**改这一处**，所有 12 个模板自动同步：

```css
:root {
  --paper:      #F6F1E3;  /* 底色：手工米底 */
  --ink:        #1D1D1F;  /* 标题/正文：近黑 */
  --accent:     #2C3E50;  /* 强调：深石板蓝 */
  --rule:       #D9D4C8;  /* 分割线：米线 */
  --paper-tint: #EDEAE0;  /* 卡片底：米底浅 */
  --meta:       #7A8C80;  /* 次要文字：苔灰 */

  --font-serif: 'Noto Serif SC', 'Playfair Display', serif;
  --font-sans:  'Inter', 'Noto Sans SC', sans-serif;
  --font-mono:  'IBM Plex Mono', 'SF Mono', monospace;
}
```

**自定义主题**：复制 `base.css` 改色板/字体即可。CSS 走全 `var(--...)`，无需碰模板 HTML。

**默认主题的设计哲学**：
- 衬线打头（大标题永远衬线）
- 单冷色强调（不混搭多个强调色）
- 双细线（h1 / 卡片边框 / 主区分隔）
- 留白胜装饰（不靠阴影/色块/图标堆，靠字号 + 字体对比 + 网格）
- 序号用 ① ② ③ ④ Unicode（不用 emoji）
- 苔灰做次要文字层，深石板蓝做强调层

## 资源文件导览

```
leezea/
├── SKILL.md                ← 你正在读
├── README.md               ← GitHub 入口
├── LICENSE                 ← MIT
├── assets/
│   ├── base.css            ← 主题 + 通用工艺（改 :root 即换主题）
│   └── templates/          ← 12 个 HTML 模板
├── scripts/
│   ├── render.py           ← 单图渲染（chromium subprocess）
│   └── article2images.py   ← markdown → 整套包装图
└── examples/               ← 12 份示例 JSON payload
```

## 依赖

- **Python 3.10+**
- **Playwright Chromium**（仅用其二进制）
  ```bash
  pip install playwright
  python3 -m playwright install chromium
  ```
- macOS / Linux

## 核心设计原则

1. **金句必须用户亲手挑** — agent 不要自作主张挑句子做卡片
2. **默认主题是起点不是终点** — 视觉允许迭代，但每次改 `:root` 要写清楚为什么
3. **衬线打头** — 所有大标题用 `Noto Serif SC`
4. **留白胜装饰** — 单张图只承载一个核心信息
5. **不要 emoji** — 用 ① ② ③ ④ 或 Lucide 图标
6. **概念图是结构表达** — compare/flow/metaphor/structure/matrix/timeline 各自对应一种内容结构，挑错了模板 = 没把内容讲清楚

## 已知边界

- **真人照片 / 论证性插画**不在能力范围内
- **字体加载**：默认用 Google Fonts CDN，需要联网。Chromium 的 `--virtual-time-budget=4000` 给字体留 4 秒
- **中文标题字数**：cover 主标 ≤ 16 字超过自动换行（最多 2 行）；quote 金句 ≤ 60 字
