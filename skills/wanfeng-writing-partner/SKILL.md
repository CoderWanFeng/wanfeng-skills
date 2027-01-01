---
name: wanfeng-writing-partner
display_name: 晚枫写作搭子
display_name_en: WanFeng Writing Partner
description: 晚枫写作搭子：把热点事件、官方文档或产品体验变成一篇可以直接发布的中文长文。覆盖全流程——事实核验、按文章类型搭结构、利益前置标题、主动亮短板的反公关写法、配图（默认代码生图，多风格插图 + 网页截图）、素材归档（一篇文章一个子目录，不需要图床）、链接位置格式、分类型发布前检查、本地排版预览页（参考 MDnice）点「复制到公众号」带排版粘贴、文末固定署名「本文由[晚枫写作搭子skill：https://github.com/CoderWanFeng/wanfeng-skills/tree/main/skills/wanfeng-writing-partner](https://github.com/CoderWanFeng/wanfeng-skills/tree/main/skills/wanfeng-writing-partner)写作，标题、配图、结构、排版均由它完成。」，以及写完必问的文章封面（2350×1000 深墨绿主封面，放到文章开头，有图床用图床直链、没有用本地素材/）。不上传后台草稿、不调用公众号接口。写法来自 4 篇高互动实证文章归纳。触发词：「写篇文章」「帮我写教程」「这个产品写个评测」「把这篇改写成文章」「起个标题」「配图怎么做」「新建文章目录」「排版预览」「复制到公众号」「生成文章封面」。
description_zh: "把任何 AI 热点、产品体验或官方资料，变成一篇可以直接发到公众号的中文长文。9 步走完全流程：事实核验、按类型搭结构、利益前置标题、主动亮短板、配图（默认代码生图多风格插图和网页截图）、素材归档（一篇文章一个子目录）、链接位置格式、分类型格式检查、本地排版预览页一键复制带排版的全文、文末固定署名「本文由[晚枫写作搭子skill：https://github.com/CoderWanFeng/wanfeng-skills/tree/main/skills/wanfeng-writing-partner](https://github.com/CoderWanFeng/wanfeng-skills/tree/main/skills/wanfeng-writing-partner)写作」，最后必问要不要生成 2.35:1 主封面（放文章开头，有图床用图床直链、没有用本地素材/）。不上传草稿、不调接口。写法来自 4 篇高互动实证文章归纳。"
description_en: "Turn any AI news, product experience, or official document into a publish-ready Chinese long-form article. Full 9-step pipeline: fact verification, type-aware structure, benefit-first headlines, honest limitation disclosure, illustrations (code-drawn multi-style by default + web screenshots), a per-article asset folder, position-aware link formatting, type-aware pre-publish checks, a local typeset preview page with one-click 'copy to WeChat' (inline-styled HTML, no draft upload or API calls), a fixed author credit line at the very end ('本文由[晚枫写作搭子skill：https://github.com/CoderWanFeng/wanfeng-skills/tree/main/skills/wanfeng-writing-partner](https://github.com/CoderWanFeng/wanfeng-skills/tree/main/skills/wanfeng-writing-partner)写作'), and an article cover step that asks the user, renders a 2350×1000 cover, and places it at the article top (image-host URL if configured, otherwise a local 素材/ path). Patterns distilled from 4 high-engagement published articles."
version: 1.9.0
author: 晚枫工作室
examples_zh:
- "帮我用 WorkBuddy 新功能写篇公众号文章"
- "这个 AI 产品怎么起一个吸引人的标题"
- "文章写完了，帮我生成一张流程插图"
examples_en:
- "Write an article about this new AI feature"
- "Help me come up with a title for this product review"
- "Generate a flow diagram illustration for my article"
---

# 晚枫写作搭子（wanfeng-writing-partner）

> **它替你解决的事**：从「看到一个 AI 热点/产品，想写一篇公众号文章」到「本地有一份可以直接复制进编辑器的 Markdown 成稿 + 一张已经放进文章开头的公众号主封面」，中间所有步骤——查资料、起标题、搭结构、做配图、归档素材、检查格式、排版预览、生成封面——它都带你走一遍，**正文配图全程不需要图床**（只有封面在用户自己配好图床时才走图床直链）。
>
> **你会拿到**：一篇正文 ≥ 1500 汉字的中文长文 Markdown 文件，**不设字数上限**，放在「一篇文章一个子目录」的目录里（图片、GIF、参考资料都在该子目录的 素材/ 里），包含 frontmatter、正文、配图、参考链接和结尾（文末固定署名「本文由[晚枫写作搭子skill：https://github.com/CoderWanFeng/wanfeng-skills/tree/main/skills/wanfeng-writing-partner](https://github.com/CoderWanFeng/wanfeng-skills/tree/main/skills/wanfeng-writing-partner)写作，标题、配图、结构、排版均由它完成。」）。字数按正文汉字数算（不含标点、英文、数字、链接 URL 与 Markdown 符号），篇幅由内容需要决定，不为了凑数删内容。
>
> **最后还多给一份**：本地排版预览页（HTML），打开就能看到公众号里的实际排版效果——预览直接引用本地图片；点「复制到公众号」时本地图自动压缩内嵌、随正文一起粘过去，**不上传后台草稿、不调用任何接口、不联网、不需要图床**。
>
> **写完必问一句**：第 8 步交付后，每次都问用户要不要生成 2350×1000 的文章封面；要的话生成后直接写到文章开头，有图床用图床直链、没有就用本地 `素材/` 相对路径。
>
> **这套方法来自晚枫实际在用的流程 + 4 篇高互动实证文章的写法归纳**，不是理论框架。
> **动笔前先判文章类型**（科普 / 教程 / 产品发布 / 免费福利 / 合作公告），不同类型用不同结构 —— 见 [references/viral-patterns.md](references/viral-patterns.md)。

---

## 何时使用

✅ **使用本 Skill 的场景**：

- 看到一个 AI 热点/产品发布，想写一篇公众号文章
- 已有素材（官方文档、截图、体验记录），需要整理成结构化长文
- 文章写完了，需要起标题、检查格式、生成配图
- 文章写完了，要生成一张 2350×1000 的公众号主封面并放到文章开头
- 需要把网页截图脱敏后放进本文素材目录、插入文章
- 想把一篇旧文章按新规范改写

❌ **不要使用**：

- 纯代码开发文档（用 repowiki-generator）
- 短视频脚本（用 knowledge-short-video）
- 小红书笔记（本 Skill 面向 1500+ 字长文）

---

## 第0步 · 首次提示前准备本地示例（必须先执行）

**触发时机**：Agent 实际调用本 Skill、加载正文后，在第一次业务提示、提问或让用户选择之前执行本步骤；仅安装、扫描技能列表或读取 frontmatter 不会自动运行脚本。即便用户只需要起标题、配图或脱敏，也先完成本步骤。用户明确禁止写文件或宿主要求授权时，遵守其限制，不绕过授权。

### 生成与保留规则

- `examples_zh` / `examples_en` 是平台入口示例，**各最多 3 条**；更多示例只在运行时生成到用户项目，禁止回写 frontmatter。
- 从用户指定的项目或当前已打开的工作区确定项目根目录，不把 Skill 安装目录当项目，不猜测用户主目录、不扫描私人资料。输出固定为 `<用户项目>/workflow/写作搭子/示例/`。
- 默认生成 **12 类场景，每类中文请求和英文请求各 1 条，共 24 条**：热点长文、官方文档教程、产品体验评测、标题优化、正文结构、旧文改写、代码生图流程插图、网页截图规划、截图脱敏、素材归档、图片与引用链接、发布前检查。
- 每类单独一个 Markdown 文件，包含「需要准备、中文请求、英文请求、预期产物、注意边界」，另生成 `00-使用说明.md` 作为索引。内容由 [scripts/init_examples.py](scripts/init_examples.py) 的场景规则生成。
- 示例只教用户怎么提需求，产品、素材、URL 用明确占位符；不生成冒充实测的完整文章，不包含真实账号、配置或密钥。
- 初始化仅离线写文本：**不执行示例请求、不联网、不安装依赖、不绘图、不上传任何远程服务、不发布、不调用付费接口**。
- 每个项目首次调用时生成，后续调用检查并只补缺；已存在的非空 UTF-8 文件保留，包括用户修改的内容。空文件、目录占位、符号链接或权限问题均报错，不自动覆盖、删除或跟随。

### Agent 执行动作

1. 解析本 Skill 实际所在目录和用户项目目录，将下方占位路径替换成真实路径；**由 Agent 执行，不先要求用户手工建示例或选择场景**：

   ```bash
   python3 "<Skill所在目录>/scripts/init_examples.py" --project "<用户项目目录>"
   ```

   仅依赖 Python 3 标准库；如果现有 Python 3 的命令是 `python`，使用已经确认的该解释器，不自动安装。

2. 检查退出码为 0、JSON 中 `ok` 为 `true`，确认 `index` 和示例文件已实际存在。根据 `created` / `kept` 如实说明新建或复用，不把保留的用户改写文件说成刚生成的默认内容。
3. 完成后才给第一次业务提示：提供本地索引链接，最多展示 2–3 个相关入口；用户已经说清需求时直接进入对应步骤，不强迫重复选择。需要补充信息时一次只问一个缺失项。
4. 若没有 Python / 执行工具，但有文件写入工具且已知可写的用户项目，可读取脚本中的场景规则，按相同目录、数量、字段和保留规则生成，并逐个确认文件存在且非空；不能只在聊天中贴示例就声称已落盘。
5. 若没有明确项目、写入权限、写文件工具或用户禁止落盘，不强行生成。首次响应先如实说明“本地示例尚未准备”，可提供不落盘的简短示例并继续力所能及的帮助；仅在确有必要时询问目录或请求授权。文件冲突保留原状，说明冲突路径，待用户处理后重试。

---

## 文章目录约定（一篇文章一个子目录）

用户只指定一个根目录 A（默认 `<用户项目>/workflow/写作搭子/`，用户另有指定就听用户的），每篇文章在 A 下面占一个子目录，这篇文章相关的一切都在里面：

```text
<A>/<YYMMDD>-<文章短标题>/
├── article.md                       ← 文章（正文引用图片只写相对路径 素材/xxx.jpg）
├── 素材/                             ← 代码生成的插图、下载的图、截图、GIF、参考资料
│   ├── README.md                    ← 放什么、怎么命名、怎么引用（首次创建时写入）
│   └── <YYMMDD>-<主题>-cover.jpg     ← 第 9 步的文章封面（本地分支引用它；图床分支也留原件）
├── 封面制作-<YYMMDD>-<主题>/          ← 第 9 步封面工程（spec / 脚本 / 底图 / 成品副本）
├── article-预览.html                 ← 第 8 步生成，预览直接读 素材/ 里的本地文件
└── article-预览-公众号正文.html       ← 备用片段（图片已内嵌，文本编辑器复制也能带图）
```

> 预览页与片段实际文件名由第 8 步脚本按「文章文件名 stem + `-预览` / `-预览-公众号正文`」生成，以 stdout JSON 的 `previewPath` / `fragmentPath` 为准。

- **不需要图床**：正文配图和预览页直接引用本地文件就能显示；复制到公众号时，本地图自动压缩成
  内嵌图片随正文一起粘过去（单张 ≤100KB、宽 ≤1000px，压不到的会明确告警并列出文件名）。
  只有第 9 步的封面在用户**本机已有配好的图床**时才上传拿直链，没有图床就用本地 `素材/` 相对路径（见 [references/cover-workflow.md](references/cover-workflow.md)）。
- 开新文章用：`python3 "<Skill>/scripts/init_article_dir.py" --root <A> --title "短标题"`，
  会从 `templates/article-template.md` 复制完整骨架并填好 `title` / `date`（含小节结构、两种链接格式、Slogan、参考链接与相关阅读位置），同时建好 `素材/README.md`；已有文件一律保留、绝不覆盖；模板缺失时退回内置最小骨架。老文章没有 素材/ 目录的，先补建再继续。
- 文章里引用图片**只写相对路径**：`![说明](素材/261201-xxx.jpg)`；不写绝对路径、
  不写 `file://`、不需要图床 URL。外链 http(s) 图片也可以，微信编辑器会自行转存。

---

## 九步工作流

### 第1步 · 确认选题与素材

第0步完成后，复用用户已给的信息，逐项补齐三件事（一次只问一个缺失项）：

1. **写什么**：具体产品名、事件或功能（必须有专有名词，不接受"AI 行业"这种泛指）
2. **给谁看**：目标读者是谁，能不能用这个产品
3. **素材在哪**：官方文档 URL、已有截图、体验记录

**事实核验**（不可跳过）：

- 打开官方文档/产品页，确认功能描述、价格、规则与你的理解一致
- 数字（价格、用户数、日期）必须有可溯源的出处
- 规则类信息（退款、收费、限制）以官方当前文档为准，不凭旧记忆

**文章目录**：按上面的目录约定确认本文子目录（用户没指定根目录就问一句）；新文章用
`scripts/init_article_dir.py` 创建，老文章没有 素材/ 目录先补建，后续所有产物都落在这里。

### 第2步 · 起标题

用 `lengyi-title` 方法（如果已安装），或按以下规则（**优先用实证模板**）：

- **利益前置公式**（4 篇高互动样本 4/4 命中）：`免费/白嫖/领 + 具体数字 + 平台或产品名 + 低门槛承诺`
  - 例：`免费领取 WorkBuddy 3万积分，教程来了！`、`在 WorkBuddy 里做视频，简单到 3 步就出片`
- 建议 **18–32 字**，硬上限 36 字（含英文产品名可到 36）
- 必须含具体产品名**和**具体数字（带单位；不写「大幅」「超多」「海量」）
- 前 15 字把利益说完，后半段给结果或承诺，不重复前半段
- 禁用 `揭秘` `震惊` `不看后悔` `深度解析` 类空洞词

挑 6–8 个候选，实测字数，选最佳。详见 [references/viral-patterns.md](references/viral-patterns.md) P1。

### 第3步 · 判类型 + 搭正文结构

**先判类型再搭骨架**。4 篇实证里**没有一篇讲 AI 原理**，别为了凑旧规范硬塞科普段：

| 类型 | 主体 `##` 数 | 小标题风格 | AI 原理段 |
|---|---|---|---|
| 科普 / 观点 | ≤ 3 | 判断句，不像目录 | **必含** |
| 手把手教程 | 4–6 | `01 / 02 / 03` 编号 + 动作 | 不必 |
| 产品发布 / 评测 | 6–8 | 口语短句 | 不必 |
| 免费福利 / 活动 | 3–5 | 「不当 X，也有 Y 的办法」 | 不必 |
| 合作 / 身份公告 | 3 | 时间线（去年 → 今年 → 接下来） | 不必 |

```text
[开头] 固定问候「大家好，我是程序员晚枫」+ 第一句给结果 + 具体日期/身份 + 读者原话当钩子
   ↓
[主体] 按上表选结构，语义递进
   - 每段 ≤ 3 行，重点加粗
   - 决策 / 对比 / 费用 / 评分信息一律表格化
   - 写「能做什么」的同一节必须写「不能做什么 / 差在哪 / 多少钱」
   - 区分「官方说的」与「我实测的」；官方原话用 > 引用块
   ↓
[结尾] 升华 + 具体互动 + 一条可复制指令 + 入口 + Slogan（按类型）+ 参考链接 + 相关阅读 + 文末署名（相关阅读之后）+ 引导图（最后一张，不复制进公众号）
```

**四条实证硬规则**（详见 [references/viral-patterns.md](references/viral-patterns.md)）：

1. **亮短板**：每篇至少 1 处主动摊开代价 / 边界，放在读者做决策之前，不藏文末；第三方评测指出不足要照写并认下来。
2. **共情自嘲**：站读者一边（「大家都是靠薅免费额过日子的穷人，懂你」），只嘲讽现象和自己，不催单。
3. **证据链**：每张截图配 `*图片来源：…*` 斜体注；官方邮件 / 证书 / 报告原话用 `>` 引用块；评测连分项得分和不足一起写。
4. **口径严谨**：权益、费用、入选、规则类信息带「以官方审核和实际安排为准」「技能显示的是预估，不是最终账单」。

**Frontmatter 格式**（5 字段，顺序固定）：

```yaml
---
title: 文章标题
date: YYYY-MM-DD HH:MM:SS
tags: [公众号文章, 标签1, 标签2]
categories: [公众号文章]
cover: 已验证的封面图URL或素材/封面图.jpg
---
```

- `cover` 必须是可访问的外链图片 URL，或本文 `素材/` 下真实存在的图片文件相对路径（不能是目录）；公众号封面在后台单独上传。生成封面并定稿后，第 9 步会把 `cover:` 与正文第一行的 `![文章封面](同一地址)` 一起写好。

详细写作规范见 [references/writing-guide.md](references/writing-guide.md)；实证写法见 [references/viral-patterns.md](references/viral-patterns.md)。

### 第4步 · 配图：截图或插图

每张图先问：**这一段在讲什么？**

| 内容类型 | 用什么图 | 方法 |
|---------|---------|------|
| 工具/网站/后台怎么用 | **真实截图** | 打开官网 → 截取相关区域 → 脱敏 |
| 流程/原理/数据/对比/清单/观点 | **代码生图插图** | `scripts/illustrate.py`（默认；5 风格 6 版式可选） |
| 品牌/产品/发布会 | 官网素材 | 从 Press Kit 或产品页下载 → 存入本文 素材/ |

**截图规范**：

1. 打开官方页面，只截必要区域（不留浏览器地址栏和无关侧栏）
2. 等比缩放到 1000–1200px 宽
3. 脱敏：遮盖真实姓名、头像、账号 ID、邮箱、手机号、订单号
4. 商品公开昵称（如开发者展示名）可以保留
5. 图片下方用斜体标注来源

**插图规范（默认代码生图，不调生图模型、不联网、不花钱）**：

- Agent 读文章后，把要画的段落内容写进 spec.json —— **图里的字严格来自原文，不编造**；字段契约与各版式必填项见 [references/image-workflow.md](references/image-workflow.md)。脚本会严格校验 spec：字段名拼错、cards 为空、卡片数量越界、heatmap 行列对不上都会直接退出码 1 报错，不会静默出空图
- 运行 `python3 "<Skill>/scripts/illustrate.py" --spec spec.json --out "<文章目录>/素材/<YYMMDD>-xxx.jpg"`
- **风格让用户选，不选就用 mograph**：`mograph` 剪视频（晚枫，**默认**）冷深墨 +
  品牌绿，与 mograph-pro 自动剪视频同一套设计令牌，**与排版主题 `--theme mograph`
  成套使用**；`warm` 暖白橙 / `ink` 纯白极简 / `note` 浅黄便签 /
  `editorial` 深色杂志感（墨底 + 柠檬绿，晒数据晒对比用，与封面同套色）。
  AI 工具 / 产品测评类文章默认就是 mograph；纯观点、生活向的文章再切 warm
- **版式按内容选（6 种）**：`flow` 步骤流程（2–4 张卡）/ `compare` 多列对比（2–3 张卡）/ `checklist` 边界清单（1–5 张卡）/ `quote` 观点卡（引文放 `title`）/ `stats` 大数字（1–4 张卡，每张含 `big`）/ `heatmap` 热力图（`row_labels` / `col_labels` / `values`）
- 生成的图、下载的图、截图、GIF、参考资料**全部放本文 素材/ 子目录**，命名
  `<YYMMDD>-<主题>-<用途>.jpg`
- 2 倍超采样 + `fit_text` 防溢出；生成后逐张打开目检：文字不溢出、脚注没被压住、一张图只讲一件事
- 旧的多张示例图脚本 `warm_illustration.py` 保留可用；给文章配图优先用 illustrate.py

详细配图流程见 [references/image-workflow.md](references/image-workflow.md)。

### 第5步 · 素材归档（不需要图床）

图片处理完，**直接放进本文的 素材/ 子目录**，文章里用相对路径引用：

1. 图片统一放 `<文章目录>/素材/`，命名 `<YYMMDD>-<主题>-<用途>.jpg`
2. 文章里写 `![说明](素材/文件名.jpg)` —— **相对路径，不写绝对路径、不写 `file://`**
3. 预览页（第 8 步）直接引用这些本地文件，打开就能看到图
4. 复制到公众号时，本地图自动压缩成内嵌图片随正文一起粘过去（单张 ≤100KB、
   宽 ≤1000px；压不到的图脚本会告警并列出文件名，到时在公众号编辑器里从
   素材/ 手动拖入即可）
5. GIF 会被拍成首帧静态图，要保留动效在编辑器里手动插入原 GIF

> ⛔ 正文配图**不碰图床**：不要求用户注册图床、不调用任何上传接口、
> 不把任何人的图床地址 / Token 写进文章。用户已有的外链图想用也可以，微信会自动转存。
> 唯一例外是第 9 步的文章封面：用户本机已有配好的图床时可上传拿直链，没有就用本地 `素材/` 相对路径。

### 第6步 · 插入图片与链接

图片放好之后，按格式写入文章：

```markdown
![这段在解释什么](素材/261201-xxx.jpg)

*图：说明文字 · 晚枫自制插图*
```

截图类（来源必须标）：

```markdown
![产品功能页面](素材/261201-product-page.jpg)

*图：XXX 功能界面 · 来源：[官方文档：https://example.com/docs](https://example.com/docs)*
```

**链接格式**：非微信链接本体统一 `[标题：完整URL](完整URL)`，**再按它在正文里的位置包装**，本体写法不变：

1. **单独成段**（一段里只有这一条链接）→ 用 `>` 引用块包住：

   ```markdown
   > [WorkBuddy 官方活动页：https://example.com/act](https://example.com/act)
   ```

2. **嵌在正文句子里** → 链接前后用**英文引号 `"`** 包住：

   ```markdown
   活动规则写在 "[WorkBuddy 官方说明：https://example.com/rules](https://example.com/rules)" 这一页。
   ```

**保持原格式、不套上面两条**：`### 参考链接` / `## 相关阅读` 列表项、图片与 `*图片来源：…*` 图注、front-matter、代码块内裸 URL、表格单元格里的链接、官方原话引用块里原本带的链接（详见 [references/writing-guide.md](references/writing-guide.md) §9.3）。微信文章间的链接仍是 `[标题](https://mp.weixin.qq.com/s/xxx)`，不加 URL 重复。

### 第7步 · 发布前检查

逐项确认（**标 ⭐ 的按文章类型判断，不是一刀切**）：

- [ ] 标题 18–32 字（硬上限 36），含**具体数字 + 产品名**，前 15 字把利益说完
- [ ] 正文 ≥ 1500 汉字（只判下限、不设上限；字数提醒属酌情项，**不得据此删减内容**）
- [ ] ⭐ 主体 `##` 数符合所选类型上限（科普 ≤3 / 教程 ≤6 / 发布 ≤8 / 福利 ≤5 / 公告 ≤4）
- [ ] ⭐ 科普类才有「讲透 AI 原理」段；教程 / 发布 / 福利 / 公告类不硬塞
- [ ] **至少 1 处主动亮短板**，且位于读者做决策之前
- [ ] 至少 1 处共情 / 自嘲；区分「官方说的」与「我实测的」
- [ ] 决策 / 对比 / 费用信息已表格化；每张图有 `*图片来源：…*`
- [ ] 权益 / 费用 / 入选类信息带「以官方为准」口径
- [ ] 结尾有具体互动 + 一条可复制指令 + 入口
- [ ] 所有数字可溯源（官方文档 / 自己的截图），无编造
- [ ] frontmatter 五字段齐全；`cover` 是可访问的外链图片 URL 或 素材/ 下真实存在的图片文件（不能是目录）；若第 9 步已生成封面，正文第一行的 `![文章封面](…)` 与 `cover:` 写同一个地址
- [ ] 图片为相对路径 `素材/…`（文件真实存在）或可访问的外链，没有占位链接
- [ ] 截图已脱敏（无真实姓名、头像、账号 ID）
- [ ] **隐私区零泄漏**：没有搬用工作区个人隐私区（`个人情况/`）的任何内容 —— 正文与配图无隐私区目录名、无本地绝对路径、无 `file://` 链接，也没有隐私区的具体事实（账户 / 金额 / 持仓 / 标的 / 机构 / 时间 / 文件名）；抽象表述可用（写「我做过量化交易」可以，写具体持仓与收益不行）
- [ ] 链接格式正确（非微信链接用 `[标题：URL](URL)`）
- [ ] 链接按位置包装：单独成段用 `> 引用块`，嵌入正文用英文引号 `"` 包住
- [ ] ⭐ 参考链接：科普 / 评测 / 福利类 ≥ 3 条；纯教程 / 公告类不强求
- [ ] ⭐ 结尾 Slogan：教程 / 福利 / 发布类一字不差；合作公告类可省略
- [ ] **文末署名**：固定写 `*本文由[晚枫写作搭子skill：https://github.com/CoderWanFeng/wanfeng-skills/tree/main/skills/wanfeng-writing-partner](https://github.com/CoderWanFeng/wanfeng-skills/tree/main/skills/wanfeng-writing-partner)写作，标题、配图、结构、排版均由它完成。*`（用写作搭子写的文章一律加，放在「## 相关阅读」之后、最后一张引导图之前；复制到公众号时复制到这一行为止，末尾引导图不复制）
- [ ] 代码围栏配对（` ``` ` 数量为偶数），且**每处代码块都标了语言类型**（`bash` / `python` / `json` / `yaml` / `markdown`）——不写裸 ` ``` `，也不用 `text` / `txt` / `plaintext`（发布工具的高亮词表不认，会被拦截）
- [ ] 已生成排版预览页（第 8 步），`checks` 全绿、本地图已内嵌或已把手动插入清单转告用户，并用复制按钮自测一次
- [ ] 第 8 步交付后已问过用户要不要生成文章封面（第 9 步）；用户同意的话，封面已放到文章开头两处、地址一致（本地文件真实存在，或图床直链已校验）

用 `scripts/check_article.py --type <类型> <文章.md>` 自动检查大部分项；`--type auto` 自动推断类型。

### 第8步 · 排版预览 + 一键复制（替代上传草稿）

文章定稿、第 7 步检查通过后，**不再上传公众号后台草稿，也不调用任何公众号接口**。本地直接生成一份预览页，点一下按钮就能把排版好的全文复制到剪贴板，到公众号编辑器 `Cmd/Ctrl + V` 粘贴。

```bash
python3 "<Skill>/scripts/typeset_preview.py" "<文章.md>" \
  --theme simple \
  --color orange
```

产出（默认与文章同目录）：

| 文件 | 用途 |
|---|---|
| `<文章名>-预览.html` | 预览页：顶部可切主题 / 主色，右上「复制到公众号」按钮；图片直接引用 素材/ 本地文件 |
| `<文章名>-预览-公众号正文.html` | 备用片段：图片已内嵌成 data URI，文本编辑器全选复制也能带图 |

> 例：文章是 `article.md`，产出就是同目录的 `article-预览.html` 与 `article-预览-公众号正文.html`；以 stdout JSON 的 `previewPath` / `fragmentPath` 为准。

**Agent 必须做的三件事**：

1. 跑完脚本读 stdout 的 JSON，确认 `checks` 全为 `true`；`embedded` 是随复制内嵌的本地图张数，`embedSkipped` > 0 时把 warnings 里的手动插入清单转告用户。
2. **用 `present_files` 把预览页打开给用户看**，不要只报一个路径。
3. 告诉用户：点「复制到公众号」→ 到公众号编辑器粘贴；标题在公众号里单独填（正文已自动去掉 H1），封面图在后台单独上传（文件在 素材/ 里）。交付完**接着问一句要不要生成文章封面**（第 9 步）。

**可选参数**：`--theme simple|grace|modern|mograph`（`mograph` = 剪视频（晚枫）冷深墨品牌绿，固定配色不随主色变，对应 mograph-pro W7「令牌勿改」）、`--color orange|brand|blue|green|red|graphite|#RRGGBB`（`brand` = 品牌绿（晚枫·剪视频）；对 mograph 主题无效）、`--no-cjk-fix`（关闭中英空格修正）、`--keep-title`（保留正文 H1）、`--out <路径>`。

**原理与边界**：公众号编辑器只保留标签上的 inline style，所以脚本把每条样式写进每个标签；本地图片按微信实测硬阈值（单张 ≤100KB、宽 ≤1000px）压缩成 data URI，复制时随 `text/html` 一起进剪贴板——粘贴后图片直接出现在公众号编辑器里，无需图床；外链图保持原 URL，微信会自动转存；没有 Pillow 时跳过内嵌并给出手动插入清单。复制时同时写入 `text/html`（带排版）与 `text/plain`（纯文字），`ClipboardItem` 不可用时自动降级到 `execCommand`。全本地、零联网。详见 [references/wechat-typesetting.md](references/wechat-typesetting.md)。

> ⛔ 这一步**不做**的事：上传草稿、调用公众号 API、发布、联网、改文章内容（不增删句、不重写、不自动加标题）。排版思路参考宝玉 skills 与 MDnice，许可证与署名见该文档 §7。

### 第9步 · 文章封面（写完必问，放到文章开头）

第 8 步交付完，**每次都先问用户一句**：「要不要给这篇文章生成一张公众号封面？」（AskUserQuestion 或一句话）。得到肯定答复才动手；用户说不用就跳过——不生成、不上传、不改 frontmatter 和正文。

用户同意后，按 [references/cover-workflow.md](references/cover-workflow.md) 走：

1. **读文章抓主信息**：最大的一行字回答「这是什么 ＋ 发生了什么」；数字、原话、日期逐字回正文核对，不编造；说人话。先核对正文分节数与数字口径（正文是 5 个问题，封面就别写旧版的 8 问）。
2. **定系列与备素材**：AI 工具 / 产品默认深墨绿科技风（与 `illustrate.py --style mograph`、`typeset_preview.py --theme mograph` 同源），纯观点 / 生活向可换暖白或 editorial；官方白字 logo 只用官方素材，没有就只写文字品牌行；右侧可放 1–3 张真实截图，先脱敏；没有明确要求不放头像，不让 AI 编脸。
3. **写 spec 出图**（2350×1000，2 倍超采样，文字/logo/截图全用 Pillow 画和贴，不交给生图模型）：

   ```bash
   python3 "<Skill>/scripts/cover_maker.py" --spec cover.json \
     --out "<文章目录>/素材/<YYMMDD>-<主题>-cover.jpg" \
     --archive "<文章目录>/封面制作-<YYMMDD>-<主题>/成品/<YYMMDD>-<主题>-cover.jpg"
   ```

   读 stdout JSON 确认 `size` 为 `[2350, 1000]`、`warnings` 为空；字段拼错、缺 `title_lines`、截图文件不存在会以退出码 1 报 JSON `errors`，不会静默出空图。槽位特殊时按 cover-workflow 的坐标与配色自己写 Pillow 脚本。
4. **目检（不可跳过）**：打开成品全图 + 局部裁切图，确认副标题、分隔线、引文、chips、署名互不重叠，胶囊没压住截图关键句；错位就改坐标重画。
5. **放到文章开头**：改文章两处，写**同一个地址**——
   - frontmatter 的 `cover:` 字段
   - 正文第一行（frontmatter 结束后，在「大家好，我是程序员晚枫。」之前）：`![文章封面](<同一地址>)`

   **载体二选一**：
   - **本机已有用户配置好的图床**（已存好凭据的图床 CLI / 客户端 / 配置，或用户本次说明了上传方法）→ 上传后**校验直链**（下载比对字节数 / 摘要，并确认响应是图片：前三个字节 `ff d8 ff` 或 Content-Type 为 `image/*`；只看到 HTTP 200 不算数）→ 两处写直链。文件名 `<YYMMDD>-<英文描述>-cover.jpg`，远端已有同名文件不覆盖。
   - **没有图床**（或上传失败）→ 两处都写本地相对路径 `素材/<YYMMDD>-<主题>-cover.jpg`，交付说明里说一句「未配置图床，封面用本地路径」。

   不要求用户注册图床；不把任何人的图床账号、仓库名、Token、配置路径写进 Skill 或文章；不为拿直链编一个没验证过的 URL。旧封面和正文口径对不上时另存 `-v2` 新文件，旧版原样保留。

> 完整版面坐标速查、配色、文案硬规则、自检清单、第 8 步预览衔接与实测踩坑见 [references/cover-workflow.md](references/cover-workflow.md)；渲染脚本是 [scripts/cover_maker.py](scripts/cover_maker.py)。

---

## 边界与安全

| 行为 | 是否执行 |
|------|---------|
| 联网查官方文档核实事实 | ✅ |
| 生成多风格代码插图（mograph / warm / ink / note / editorial） | ✅ |
| 打开网页截图 | ✅ |
| 裁剪/脱敏截图 | ✅ |
| 图片/截图/下载图放进本文 素材/ 目录 | ✅ |
| 生成本地排版预览页 + 复制到剪贴板（含图片内嵌） | ✅ |
| 写完后问用户要不要生成 2350×1000 封面；同意后用 cover_maker.py 出图并放到文章开头 | ✅ |
| 用用户本机**已有**的图床上传封面（上传后校验直链才写进文章） | ✅（用户同意做封面后） |
| 部署网站 / 发布到公众号 | ❌ |
| 上传公众号后台草稿 / 调用公众号 API | ❌ |
| 要求用户注册图床 / 擅自上传图床 / 未经询问生成封面 | ❌ |
| 在文章中编造数据 | ❌ |
| 写成只夸不提代价 / 边界的公关稿 | ❌ |
| 暴露任何人的图床地址、账号、密钥 | ❌ |
| 引用工作区个人隐私区（`个人情况/`）的内容 | ❌ |

---

## 失败兜底

遇到以下情况，按「原文 + 人话 + 根因 + 3 步 + 兜底」回应：

- 官方页面打不开：换浏览器 UA 重试 → 用 WebFetch → 找缓存/存档 → 标注"截至发稿时无法验证"
- 本地图压不到内嵌阈值（100KB）：缩尺寸或降质量后重跑 → 还不行把文件名列给用户 → 在公众号编辑器从 素材/ 手动拖入
- 插图文字溢出：减小内容量或增大卡片尺寸 → 拆成两张图
- 预览页复制失败：换系统浏览器打开同一个 HTML → 确认剪贴板权限 → 用「仅复制文字」按钮兜底
- 粘贴到公众号后图片丢失：确认复制时勾了「图片随复制内嵌」→ 看预览页底部的未内嵌清单 → 从 素材/ 目录拖进公众号编辑器
- 封面脚本报 `errors` / 缺 Pillow：读 JSON 里每条错误（字段拼错、缺 `title_lines`、截图找不到）逐项修 spec；换带 Pillow 的解释器再跑；缺 numpy 背景会退化成纯渐变，可用但质感略降 → 建议装 numpy 后重画
- 封面图床上传失败或直链打不开：接口成功但直链暂不可达时写明校验状态；接口也失败就两处改写本地 `素材/…-cover.jpg`，交付说明里注明未配置图床 / 上传失败

---

## 相关文档

- **⭐ 高互动写法实证（冲突时以此为准）**：[references/viral-patterns.md](references/viral-patterns.md)
- **写作规范详解**：[references/writing-guide.md](references/writing-guide.md)
- **配图与素材归档流程**：[references/image-workflow.md](references/image-workflow.md)
- **第 9 步文章封面流程（版面 / 配色 / 文案 / 图床与本地二选一 / 踩坑）**：[references/cover-workflow.md](references/cover-workflow.md)
- **发布前脱敏检查清单（含工作区隐私区硬禁项）**：[references/privacy-checklist.md](references/privacy-checklist.md)
- **多风格代码生图脚本（默认配图方式）**：[scripts/illustrate.py](scripts/illustrate.py)
- **文章封面渲染脚本（读 cover.json 直绘 2350×1000）**：[scripts/cover_maker.py](scripts/cover_maker.py)
- **新建文章子目录脚本**：[scripts/init_article_dir.py](scripts/init_article_dir.py)
- **暖白示例插图脚本**：[scripts/warm_illustration.py](scripts/warm_illustration.py)
- **本地示例初始化脚本**：[scripts/init_examples.py](scripts/init_examples.py)
- **文章检查脚本**：[scripts/check_article.py](scripts/check_article.py)
- **公众号排版规范（内联样式 / 主题 / 许可署名）**：[references/wechat-typesetting.md](references/wechat-typesetting.md)
- **排版预览生成器（含一键复制）**：[scripts/typeset_preview.py](scripts/typeset_preview.py)
- **文章模板**：[templates/article-template.md](templates/article-template.md)
