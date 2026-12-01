---
part_of: wanfeng-writing-partner
purpose: 第 8 步「排版预览 + 一键复制」的规范、原理与许可来源
last_modified: "2026-12-01"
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
| ✅ 允许 | 每个标签自带 `style`；`<p> <h1>–<h6> <ul> <ol> <li> <blockquote> <table> <pre> <code> <img> <a> <strong> <em> <hr> <section>` |
| ❌ 禁止 | `<style>` 标签、`class=`、`id=`、`<script>`、CSS 变量 `var()`、伪元素 `::before/::after`、`color-mix()`、外部字体、`<link>` |
| ⚠️ 会丢但无害 | `box-shadow`、`text-shadow`、渐变、flex/grid 布局——微信可能忽略，不依赖它们传递信息 |
| 图片 | `<img src="https://…">` 必须是**公开图床 URL**；本地路径粘过去会丢（第 5 步已保证） |
| 链接 | 公众号正文普通外链不可跳转。写作搭子的链接格式 `[标题：完整URL](完整URL)` 已把 URL 写进文字里，粘过去仍可读 |
| 代码块 | 用等宽字体 + 浅灰底 + `white-space:pre-wrap`，不引入 highlight.js 等第三方高亮 CSS |

> 宝玉的 `normalizeCssText` 专门把 `var()` 和 `color-mix()` 还原成具体值，就是因为微信不认这两样。我们直接不生成它们，从源头省掉这一步。

---

## 3. 三套主题

主色默认 **晚枫橙红 `#F07628`**（与写作搭子暖白插图的色板一致），底色 `#FAF7F1` 只用于预览页纸张，正文片段保持透明，粘到公众号不会带一块背景。

| 主题 | 气质 | 关键特征 |
|---|---|---|
| `simple`（默认） | 极简克制 | H2 左侧 4px 主色竖线、H3 加粗、引用左侧竖线、表格细线，无圆角无阴影 |
| `grace` | 优雅 | H2 圆角浅色底、引用圆角卡片、细边框 |
| `modern` | 现代 | H2 胶囊形主色底白字、大圆角、宽松行高 |

字号默认 16px，行高 1.75，段间距 1em。可切换主色：`orange`（默认）/ `blue` #0F4C81 / `green` #009874 / `red` #A93226 / `graphite` #333333 / 任意 `#RRGGBB`。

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
  [--theme simple|grace|modern] \
  [--color orange|blue|green|red|graphite|#RRGGBB] \
  [--out <预览.html>] \
  [--no-cjk-fix]
```

产出（默认与文章同目录）：

| 文件 | 用途 |
|---|---|
| `<文章名>-预览.html` | 带工具栏、主题切换、复制按钮的预览页（用 present_files 打开） |
| `<文章名>-公众号正文.html` | 纯内联样式片段，备用 / 排查 |

stdout 输出一行 JSON：`previewPath` / `fragmentPath` / `theme` / `color` / `images` / `cjkFix` / `checks`。
`checks` 全绿才交付：无 `<style>`、无 `class=`、无 `id=`、无 `var(`、无 `<script>`、图片全为 http(s) URL。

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
