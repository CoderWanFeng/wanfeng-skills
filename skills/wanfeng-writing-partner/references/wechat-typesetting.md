---
part_of: wanfeng-writing-partner
purpose: 第 8 步「排版预览 + 一键复制」的规范、原理与许可来源
last_modified: "2026-12-16"
---

# 公众号排版规范（微信内联样式）

## 1. 这一步要解决的问题

写作搭子前 7 步产出的是 **Markdown 成稿**。但公众号编辑器不认 Markdown，也不认外部 CSS：
粘贴时它会过滤掉 `<style>` 标签、`class`、`id`、CSS 变量、伪元素，**只保留标签上的 inline style**。

所以排版的核心只有一句话：**把每一条样式写进每一个标签的 `style="…"` 里**。
这也是 MDnice 和宝玉 `baoyu-markdown-to-html`（用 `juice` 做 CSS inlining）共同的思路。

本 Skill 的做法：本地脚本直接生成全内联样式 HTML 片段 → 塞进一个预览页 → 点「复制到公众号」把**富文本**写进剪贴板 → 到公众号编辑器 Cmd/Ctrl+V 粘贴，排版跟着过去。

**全程不联网、不调用公众号 API、不上传后台草稿、不发送任何请求。**

---

## 2. 微信兼容规则（脚本会自检，违反即报错）

| 类别 | 规则 |
|---|---|
| ✅ 允许 | 每个标签自带 `style`；块级元素一律用 `<section>`（见下），`<ul> <ol> <li> <table> <thead> <tbody> <tr> <th> <td> <pre> <code> <img> <a> <strong> <em> <br>` |
| ❌ 禁止 | `<style>` 标签、`class=`、`id=`、`<script>`、CSS 变量 `var()`、伪元素 `::before/::after`、`color-mix()`、外部字体、`<link>` |
| ⛔ 块级标签不用 p/h/blockquote/hr | **实测（2026-12-01）**：粘贴后微信编辑器会剥掉 `<p>`/`<h1>–<h6>` 的 `margin`（段落挤成一团），并对这些标签套用**它自己的默认主题**——截图里凭空出现的米色背景块就是它干的。`<blockquote>` 还会叠加微信默认灰色引用样式。所以正文所有块级元素（段落、标题、引用块、分隔线）一律输出为 `<section style="…">`，微信不碰 section 的内联样式和边距。这是 MDnice / doocs-md 能干净粘贴的核心原因 |
| ⛔ 文字背景必须够浅 | 主色浅色 tint（用于引用块/标题底色/表头背景）按「主色 10% 深度」计算（`lighten(P, .90)` 左右）。早期版本误用 8% 提亮，背景≈纯主色、深色文字压在上面完全看不清。边框线可以用中等深度（`lighten(P, .35)`） |
| ⛔ token 命名 = 比例 | 浅色 token 名里的数字就是提亮比例：`__P90__`/`__P85__`/`__P35__`。预览页 JS 按 token 名反推比例（`__P(\d+)__ → lighten(d/100)`），Python 端 `apply_tokens` 必须用同名同比例——两端不一致时，磁盘片段是对的、复制按钮物化出来的是错的（2026-12-01 实际踩过：只改比例没改 token 名，用户复制的仍是深橙背景） |
| ⚠️ 会丢但无害 | `box-shadow`、`text-shadow`、渐变、flex/grid 布局——微信可能忽略，不依赖它们传递信息 |
| 图片 | 本地图（`素材/…` 相对路径）在预览里原样显示；复制按钮按微信实测硬阈值压缩内嵌——**单张 ≤100KB、宽 ≤1000px**，超阈值时微信编辑器会把 data URI 当纯字符串吐出来导致整页乱码，所以压不到阈值的图不内嵌、保留相对路径并在页面底部列出手动插入清单。外链 `<img src="https://…">` 保持原 URL，微信编辑器粘贴时会自动转存 |
| 链接 | 公众号正文普通外链不可跳转。写作搭子的链接格式 `[标题：完整URL](完整URL)` 已把 URL 写进文字里，粘过去仍可读 |
| 代码块 | 用等宽字体 + 浅灰底 + `white-space:pre-wrap`，不引入 highlight.js 等第三方高亮 CSS |

> 宝玉的 `normalizeCssText` 专门把 `var()` 和 `color-mix()` 还原成具体值，就是因为微信不认这两样。我们直接不生成它们，从源头省掉这一步。

---

## 3. 四套主题

主色默认 **晚枫橙红 `#F07628`**（与写作搭子暖白插图的色板一致），底色 `#FAF7F1` 只用于预览页纸张，正文片段保持透明，粘到公众号不会带一块背景。

**晚枫的两套风格都标「（晚枫）」**：`橙红（晚枫）` 是写作搭子自家的暖白系，`剪视频（晚枫）` 是与 mograph-pro 自动剪视频同源的冷深墨系——两套都是晚枫工作室的原创视觉，只是不同产品线。

| 主题 | 气质 | 关键特征 |
|---|---|---|
| `simple`（默认） | 极简克制 | H2 左侧 4px 主色竖线、H3 加粗、引用左侧竖线、表格细线，无圆角无阴影 |
| `grace` | 优雅 | H2 圆角浅色底、引用圆角卡片、细边框 |
| `modern` | 现代 | H2 胶囊形主色底白字、大圆角、宽松行高 |
| `mograph` 剪视频（晚枫） | 冷深墨 + 品牌绿 | 整篇正文一块深色卡片（背景 `#0A0E13 → #101720` 渐变），白字 `#F3F6F8`；H2/引用左侧绿色刻度条、H3 与加粗走品牌绿 `#00D693`、斜体走琥珀 `#FFC24B`、行内代码与表头走亮青 `#9BF0D4`；预览页整页同步切到深色，主色下拉锁定（设计令牌勿改，对应 mograph-pro W7） |

**`mograph` 的设计令牌**（写死在 `typeset_preview.py` 的 `MG` 字典里，与 `mograph-pro/references/wanfeng-path.md` §4.1 同源，冲突以那边的规范为准）：

| 令牌 | 值 | 用在哪 |
|---|---|---|
| 背景渐变 | `#0A0E13 → #101720` | 外层 section 的 `background-color` + `background-image` 双写；微信若剥渐变仍有纯色底兜底 |
| 正文白 | `#F3F6F8` | 正文 / 标题 / 列表 / 表格 |
| 次要灰 | `#A8B2BC` | 图注 / 删除线 |
| 品牌绿 | `#00D693` | H3、加粗（关键词染色，同视频字幕 `split_parts()` 走 ACCENT）、刻度条 |
| 琥珀 | `#FFC24B` | 斜体（利益点），沿用 §5.7「AMBER 只用于利益点」铁律 |
| 亮青 | `#9BF0D4` | 行内代码 / 代码块 / 表头 / 链接（描边强调色） |
| 卡片 | `#121B26` / `#182633` | H2 卡片底 / 引用块底（引用比卡片再亮一档，避免深底糊成一团） |

**深色主题的两条注意**：① 整篇深底靠外层 `section` 的 inline `background-color` 保留，若编辑器吞掉背景，正文的显式白字仍在（不会出现白底白字）；② 配图请用 `illustrate.py --style mograph` 生成同款深底插图，排版与插图才整体成套——浅底截图也能用，只是观感不如成套图统一。

字号默认 16px，行高 1.75，段间距 1em。可切换主色：`orange`（默认，晚枫橙红）/ `brand` `#00D693`（品牌绿，晚枫·剪视频）/ `blue` #0F4C81 / `green` #009874 / `red` #A93226 / `graphite` #333333 / 任意 `#RRGGBB`；主色对 `mograph` 主题无效（设计令牌固定）。

预览页顶部可**实时切换主题与主色**，切换不需要重跑脚本；复制时复制的是当前选中的版本。

---

## 4. 中文排版修正（可选，默认开）

借鉴 `baoyu-format-markdown` 的 typography 思路，只做**不改一个字**的修正：

| 规则 | 例 |
|---|---|
| 中文与英文/数字之间加空格 | `用WorkBuddy写` → `用 WorkBuddy 写` |
| 数字与中文单位之间不加 | `4000 个` 保持（单位是中文，不插空格） |
| 全角标点后不再补空格 | `好用，AI` 不变成 `好用， AI` |

**跳过不改**：frontmatter、代码块、行内代码、URL、图片路径、表格分隔行。
关掉用 `--no-cjk-fix`。加空格不影响「正文汉字数」统计（空格不是汉字）。

> 不做「自动加标题/加粗/改写句子」——那是改内容，不是排版，写作搭子前 7 步已经定稿。

---

## 5. 复制按钮的工作原理

按钮点击后按两条路走，**优先富文本，失败自动降级**：

1. **主路径**：`navigator.clipboard.write([new ClipboardItem({…})])`，同时写入
   - `text/html` → 内联样式正文（公众号靠这个还原排版）
   - `text/plain` → 纯文本（其它编辑器兜底）
2. **降级路径**：`file://` 或旧版 webview 里 ClipboardItem 不可用时，把正文放进一个屏幕外的 `contenteditable` 区域，选中后用 `document.execCommand('copy')` 复制富文本。

两条路都要求**用户手势**（点按钮就是），不自动触发。
若内置预览面板的剪贴板受限，用系统浏览器打开同一个 HTML 文件再点一次即可。

---

## 6. 脚本用法

```bash
python3 "<Skill>/scripts/typeset_preview.py" <文章.md> \
  [--theme simple|grace|modern|mograph] \
  [--color orange|brand|blue|green|red|graphite|#RRGGBB] \
  [--out <预览.html>] \
  [--no-cjk-fix]
```

产出（默认与文章同目录）：

| 文件 | 用途 |
|---|---|
| `<文章名>-预览.html` | 带工具栏、主题切换、复制按钮的预览页（用 present_files 打开） |
| `<文章名>-预览-公众号正文.html` | 纯内联样式片段（已内嵌图片），备用 / 排查 / 文本编辑器全选复制 |

stdout 输出一行 JSON：`previewPath` / `fragmentPath` / `theme` / `color` / `images` / `cjkFix` / `checks`。
`checks` 全绿才交付：无 `<style>`、无 `class=`、无 `id=`、无 `var(`、无 `<script>`、无裸块级标签；本地图片已内嵌（`embedded` 数）或已在页面底部列出未内嵌清单。

---

## 7. 设计来源与许可（署名）

排版思路参考了以下开源项目，**本 Skill 未复制其中任何源码或 CSS 文件**，`typeset_preview.py` 与主题样式均由晚枫工作室独立实现；此处保留署名以满足各自许可证要求。

| 项目 | 许可证 | 版权 | 借鉴了什么 |
|---|---|---|---|
| [JimLiu/baoyu-skills](https://github.com/JimLiu/baoyu-skills)（`baoyu-markdown-to-html` / `baoyu-format-markdown` / `baoyu-post-to-wechat`） | **MIT** | Copyright (c) 2026 Jim Liu | 「CSS 内联化以适配公众号」的思路、多主题与中文排版修正的分类、富文本剪贴板需写 `text/html` 的做法 |
| [doocs/md](https://github.com/doocs/md)（经 `packages/baoyu-md/src` 移植部分） | **WTFPL** | Copyright (C) 2025 Doocs <admin@doocs.org> | 主题分层的组织方式 |
| MDnice | 仅作为交互参考 | — | 「一键复制 → 粘贴到公众号」的交互形态 |

**许可结论**：MIT 与 WTFPL 均允许免费使用、商用、修改与再分发；MIT 要求保留版权与许可声明（见上表），WTFPL 无附加要求。仓库内 `dist/code-themes/*` 来自 highlight.js（BSD-3-Clause），本 Skill 未使用。

---

## 8. 边界

- ❌ 不上传公众号后台草稿、不调用公众号 API、不发布、不联网
- ❌ 不改文章内容（不增删句、不重写、不自动加标题）
- ❌ 不处理 Mermaid / 公式 / 脚注等复杂扩展（写作搭子的文章用不到）
- ✅ 只做：Markdown → 内联样式 → 本地预览 → 复制到剪贴板
