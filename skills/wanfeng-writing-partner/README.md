# wanfeng-writing-partner · 晚枫写作搭子

> **本文件给维护者看**——用户读 [SKILL.md](SKILL.md)。

---

## 这是什么

把「晚枫每天写公众号文章实际在用的流程」固化成一个 Skill：从一个 AI 热点 / 产品体验 / 官方资料，到一份可以直接复制进编辑器的 Markdown 成稿。

**核心特性**：

- 9 步工作流：选题素材 → 起标题 → 判类型搭结构 → 配图 → 素材归档 → 插入图片与链接 → 发布前检查 → 排版预览 + 一键复制到公众号 → 文章封面（写完必问，放到文章开头）
- **一篇文章一个子目录，正文配图不需要图床**：文章、图片、GIF、参考资料都在本文子目录的 `素材/` 里，预览直接引用本地文件，`scripts/init_article_dir.py` 一键建目录
- **第 8 步出本地预览页，不上传草稿**：全标签 inline style 的 HTML + 复制按钮（富文本 `text/html` + 纯文本 `text/plain`，带降级），粘到公众号排版不丢；**本地图片自动压缩内嵌（单张 ≤100KB、宽 ≤1000px）随正文一起粘过去**；不联网、不调公众号 API
- **第 9 步写完后必问封面**：用户同意后用 `scripts/cover_maker.py` 读 `cover.json` 直绘 2350×1000 深墨绿主封面（2 倍超采样、Pillow 画字贴图，不交给生图模型），目检后写到文章开头两处（frontmatter `cover:` + 正文第一行 `![文章封面](同一地址)`）；本机已有用户配好的图床就上传校验直链，没有就用本地 `素材/<YYMMDD>-<主题>-cover.jpg`（详见 `references/cover-workflow.md`）
- **写法来自 4 篇高互动实证文章**：利益前置标题、第一句给结果、主动亮短板、共情自嘲、决策信息表格化、结尾按类型（见 `references/viral-patterns.md`）
- **按文章类型分叉**：科普 / 教程 / 产品发布 / 免费福利 / 合作公告，不再一刀切「必含 AI 原理段、≤3 小节、Slogan 必写」
- 配图默认**代码生图**（不调生图模型）：`scripts/illustrate.py`，5 种风格（默认 `mograph` 剪视频（晚枫）；另有 warm / ink / note / editorial）× 6 种版式（flow / compare / checklist / quote / stats / heatmap），图里的字全部来自文章原文，spec 字段不合法会直接报错不出图；另有暖白示例图脚本与截图脱敏流程
- 附带按类型判定的文章格式自检脚本，发布前一键过一遍硬性规则；文末固定署名「本文由[晚枫写作搭子skill：https://github.com/CoderWanFeng/wanfeng-skills/tree/main/skills/wanfeng-writing-partner](https://github.com/CoderWanFeng/wanfeng-skills/tree/main/skills/wanfeng-writing-partner)写作，标题、配图、结构、排版均由它完成。」

---

## v1.9.0：文末固定署名（用写作搭子写的文章都加）

- **新增文末署名硬规则**：固定写 `*本文由[晚枫写作搭子skill：https://github.com/CoderWanFeng/wanfeng-skills/tree/main/skills/wanfeng-writing-partner](https://github.com/CoderWanFeng/wanfeng-skills/tree/main/skills/wanfeng-writing-partner)写作，标题、配图、结构、排版均由它完成。*`，放在「## 相关阅读」之后、最后一张引导图之前（复制到公众号时复制到这一行（含）为止，末尾引导图不复制）。凡是用写作搭子写的文章一律加，四个词「标题 / 配图 / 结构 / 排版」逐字保留，不改成同义词。
- **同步更新**：`SKILL.md`（v1.9.0，流程框图 `[结尾]` 行 + 第 7 步检查清单 + 顶部说明与三处 description）、`references/writing-guide.md` §八 新增第 10 项 + 通用骨架、`templates/article-template.md`（文末示例句）、`scripts/check_article.py`（新增文末署名检查）。
- **自检脚本**：`check_article.py` 找不到「本文由[晚枫写作搭子skill：https://github.com/CoderWanFeng/wanfeng-skills/tree/main/skills/wanfeng-writing-partner](https://github.com/CoderWanFeng/wanfeng-skills/tree/main/skills/wanfeng-writing-partner)写作」（允许带超链接）判 FAIL；写出但漏「标题 / 配图 / 结构 / 排版」，或署名不在「## 相关阅读」之后 / 其后还有其它内容（最后一张引导图除外）判 WARN。

## v1.8.0：第 9 步 · 文章封面（写完必问，放到文章开头）

- **工作流扩成 9 步**：第 8 步交付完，每次都先问用户「要不要给这篇文章生成一张公众号封面」；同意才动手，说不用就跳过，不生成、不上传、不改 frontmatter 和正文。
- **新增 `references/cover-workflow.md`**：把晚枫公众号封面打法固化成可复用流程 —— 2350×1000（2.35:1）深墨绿科技风主封面（与 `illustrate.py --style mograph`、`typeset_preview.py --theme mograph` 同源），含版面槽位坐标速查、配色表、文案硬规则（最大字回答「这是什么＋发生了什么」、数字/原话回正文核对、不写「不扣积分」「口播」、价格带「以页面为准」）、生成后自检清单、图床/本地二选一、隐私边界与实测踩坑。
- **新增 `scripts/cover_maker.py`**：读 `cover.json` 直绘（2 倍超采样后 LANCZOS 缩回 2350×1000，主文件 quality=94、归档副本 quality=93）。spec 字段拼错、缺 `title_lines`、截图文件不存在都会输出 JSON `errors` 并以退出码 1 结束；左栏文字右边界超过安全线时在 stdout JSON `warnings` 里提醒。缺 numpy 时背景退化为纯渐变；缺 Pillow 时明确报错。
- **封面放到文章开头**：定稿后改文章两处、写同一个地址 —— frontmatter `cover:` 与正文第一行 `![文章封面](<同一地址>)`（在「大家好，我是程序员晚枫。」之前）。本机已有用户配置好的图床 → 上传后校验直链（字节数/摘要 + 图片文件头或 Content-Type）再写 URL；没有图床或上传失败 → 写本地相对路径 `素材/<YYMMDD>-<主题>-cover.jpg`，交付说明里注明。
- **正文配图口径不变**：第 5 步仍是「不碰图床、素材放本地 素材/」；只有第 9 步封面允许使用用户自己已有的图床，不要求用户注册、不写任何人的账号/仓库/Token/配置路径。
- **同步更新**：`SKILL.md`（v1.8.0，九步工作流、第 9 步、边界与安全、失败兜底、相关文档）、`references/image-workflow.md` §六、`references/writing-guide.md`（cover 字段说明）、`templates/article-template.md`（封面放置注释）。

## v1.7.0：脚本与文档口径对齐（严格校验 + 完整模板 + cover 校验）

- **`illustrate.py` 严格校验 spec**：字段拼错（如 `titel`）、cards 为空或数量越界、heatmap 行列与 values 形状不匹配、stats 缺 `big`、未知字段，全部返回 JSON `error` + `errors` 并 exit 1，不再静默产出空图或 IndexError 崩溃。6 种版式卡片数量：flow 2–4 / compare 2–3 / checklist 1–5 / stats 1–4 / quote 需 title / heatmap 行列匹配。
- **`init_article_dir.py` 从 `templates/article-template.md` 复制完整骨架**（填 title/date），不再用 13 行极简硬编码；`cover` 初始值改为 `素材/封面图.jpg`（原 `素材/` 是目录，会被封面校验判失败）。stdout JSON 新增 `articleTemplate`。
- **`check_article.py` cover 校验加强**：占位符 FAIL；https URL 通过；目录或非图片扩展名 FAIL；本地封面文件不存在 FAIL；本地图片路径通过。
- **`init_examples.py` 场景口径更新**：字数口径改为「≥1500 汉字不设上限」、标题 18–32（硬上限 36）、正文结构按文章类型分叉、场景 7 改名「代码生图流程插图」并改用 `scripts/illustrate.py`（默认 mograph）、场景 11 补充按位置包装链接。
- **文档对齐**：SKILL.md / README / references / 模板统一为「5 风格 × 6 版式」、默认 mograph、预览产物名 `-预览.html` / `-预览-公众号正文.html`、cover 支持本地 `素材/` 相对路径。

## v1.6.2：隐私区硬禁项 + editorial 配图风格

- **隐私区硬禁项**：`check_article.py` 对本地绝对路径、`file://` 链接、隐私区目录引用判 FAIL，隐私区特征词判 WARN（详见 `references/privacy-checklist.md`）
- **第 5 种配图风格 `editorial` 深色杂志感（晚枫）**：墨底 + 56px 点阵 + 柠檬绿/朱红/琥珀三色分工，与公众号封面同套色；后续在 v1.6.2 同批提交中把默认风格由 `warm` 改为 `mograph`（AI 工具 / 产品评测类默认冷深墨，纯观点 / 生活向用 `warm`）
- **新增版式 `stats`（数据卡）与 `heatmap`（热力矩阵）**，补齐 6 种版式

## v1.6.0：剪视频（晚枫）——排版与配图与自动剪视频同源成套

晚枫的两套风格都标「（晚枫）」：`橙红（晚枫）` 是写作搭子自家的暖白系，新增的
`剪视频（晚枫）` 与 mograph-pro 自动剪视频**同一套设计令牌**（冷深墨 `#0A0E13` +
品牌绿 `#00D693`，令牌值冲突时以 mograph-pro `references/wanfeng-path.md` §4.1 为准）。

- **第 4 套排版主题 `mograph`**：整篇正文一块冷深墨卡片（渐变 `#0A0E13 → #101720`，`background-color` 兜底防微信剥渐变），白字 `#F3F6F8`；H2/引用左侧绿色刻度条、H3 与加粗走品牌绿（关键词染色，同视频字幕 `split_parts()` 走 ACCENT）、斜体走琥珀（§5.7「AMBER 只用于利益点」）、行内代码/表头/链接走亮青 `#9BF0D4`。**全部色值写死、不用 token**——预览页切主色对它无效，对应 mograph-pro W7「设计令牌勿改」；预览页整页同步切深色，纸张内边距交给正文 section，预览 = 粘贴后效果。
- **第 4 种配图风格 `--style mograph`**：竖向渐变 + 6% 白网格 + 左上品牌绿晕光（半透明元素走独立 RGBA 图层 alpha_composite，避免 Pillow 写死 RGB）、卡片白描边 + 左侧 6 段递减绿刻度条、实心绿胶囊配深墨字（§5.7 W10）、琥珀眉线。quote 版式自带实心长竖条，不再叠加刻度条。
- **成套使用**：`--theme mograph` 排版 ↔ `--style mograph` 配图，两套都是晚枫自家的视觉，不是第三方模板。warm / ink / note 三种旧风格与三套旧主题行为完全不变（回归已验证）。
- **主色预设新增 `brand` `#00D693`（品牌绿（晚枫·剪视频））**；浅色三主题也可用品牌绿，只是不与深色主题联动。

## v1.5.0：一篇文章一个子目录 + 本地图随复制进公众号

- **目录约定**：用户只指定一个根目录，每篇文章一个子目录；`article.md`、`素材/`（插图、下载图、截图、GIF、参考资料）、排版预览都在里面。新脚本 `scripts/init_article_dir.py` 一键创建，不覆盖已有文件。
- **不再需要图床**：文章图片用相对路径 `素材/xxx.jpg` 引用；预览页直接显示本地图；复制到公众号时本地图自动压成 data URI 内嵌进 `text/html`。第 5 步从「上传图床」改为「素材归档」，校验脚本接受本地相对路径并检查文件真实存在。
- **内嵌阈值（微信实测）**：单张 ≤100KB、宽 ≤1000px，超了微信编辑器会把 data URI 当纯字符串吐出来导致整页乱码——脚本自动按宽度/质量递降压到阈值内（PNG 调色板量化优先，保文字锐度），压不到的不内嵌并明确告警 + 列出手动插入清单；GIF 取首帧并提示手动插入原图。
- **配图默认代码生图**：新脚本 `scripts/illustrate.py`，spec 文字必须来自文章原文（脚本不编造内容）；风格 warm / ink / note 可选，版式 flow / compare / checklist / quote 按内容选。
- **备用片段带图**：`*-预览-公众号正文.html` 写入的是已内嵌图片的版本，文本编辑器全选复制也能带图。

## v1.4.0：排版预览 + 一键复制（不上传后台草稿）

第 8 步替代「上传公众号后台草稿」：定稿后由 `scripts/typeset_preview.py` 在本地生成预览页，点「复制到公众号」把带排版的全文写进剪贴板，用户自己到公众号编辑器粘贴。

- **为什么全是 inline style**：公众号编辑器粘贴时会过滤 `<style>` / `class` / `id` / CSS 变量 / 伪元素，只保留标签上的 `style`。脚本直接把样式写进每个标签，生成后自检 `all_inline`（本次实测 119 个开始标签全部带 style）。
- **复制双路径**：优先 `ClipboardItem` 同时写 `text/html` + `text/plain`；`file://` 或旧 webview 不可用时降级到 `contenteditable` + `execCommand('copy')`。
- **三套主题 + 主色实时切换**：`simple` / `grace` / `modern`，主色默认晚枫橙红 `#F07628`；预览页内切换不重跑脚本（模板里用 token，JS 按当前色还原）。
- **中文排版修正**：只做中英/中数之间加空格，跳过 frontmatter、代码块、URL、链接目标；不改任何一个字，可用 `--no-cjk-fix` 关闭。
- **明确不做**：上传草稿、调用公众号 API、发布、联网、修改文章内容。
- **许可**：排版思路参考 `JimLiu/baoyu-skills`（MIT，Copyright (c) 2026 Jim Liu）与 `doocs/md`（WTFPL），以及 MDnice 的交互形态；**未复制任何源码或 CSS**，渲染器独立实现，署名见 `references/wechat-typesetting.md §7`。

---

## v1.2.1：链接按位置包装

新增两条链接格式硬规则，落在 `references/writing-guide.md` §9.2、SKILL.md 第 6/7 步与文章模板：

| 链接出现的位置 | 写法 |
|---|---|
| 单独成段（一段里只有这一条链接） | `> [标题：完整URL](完整URL)` 引用块 |
| 嵌在正文句子里 | 前后用英文引号 `"` 包住：`规则写在 "[…](…)" 这一页` |

链接本体 `[标题：完整URL](完整URL)` 不变。口诀：**独占一段就上 `>`，夹在话里就上 `""`**。
保持原格式（豁免）：`### 参考链接` / `## 相关阅读` 列表项、图片来源斜体标注、front-matter、代码块内裸 URL、表格单元格内链接、官方原话引用块里原本带的链接。
`check_article.py` 增加两条 WARN 提醒（不硬判 FAIL），并排除上述豁免位置，避免误报。

---

## v1.2.0：高互动写法实证

从 4 篇已发布、被作者标记为高阅读高互动的公众号文章反推写法，新增 `references/viral-patterns.md`（**与 `writing-guide.md` 冲突时以实证为准**）。

修正了旧版三处与实际爆款冲突的一刀切规则：

| 旧规则 | 实证 | 现在 |
|---|---|---|
| 每篇必含一段 AI 原理 | 4 篇里 0 篇讲原理 | 仅科普 / 观点类必含 |
| 主体 ≤ 3 个 `##` | 教程 5 节、发布 7–8 节 | 按类型 3 / 6 / 8 / 5 / 4 |
| Slogan 一字不差 | 合作公告类不写 Slogan | 该类型可省略 |

同步升级 `check_article.py`：新增 `--type`（auto 按标题推断），按类型判定小节上限 / Slogan / 参考链接，并新增亮短板、共情、表格、官方口径等 WARN 提醒。

---

## 首次提示前的示例准备

v1.1.0 将平台入口示例与本地示例库分开：`examples_zh` / `examples_en` 各 3 条；Agent 实际调用 Skill 后，按 SKILL.md 第0步在第一次业务提示或选择前运行 `scripts/init_examples.py`。

- 输出到用户项目的 `workflow/写作搭子/示例/`，不写入 Skill 安装目录。
- 12 个场景文件，中英文各 1 条请求，共 24 条示例；另有 `00-使用说明.md` 索引。
- 纯标准库、离线生成，不执行示例里的写作、截图、绘图或上传请求。
- 重复调用只补缺失文件，保留已有内容；空文件、符号链接、目录占位或权限冲突会报错，不覆盖。
- 仅安装或扫描技能列表不会触发初始化；无执行能力时按 SKILL.md 的文件工具兜底规则处理，无写入权限时如实说明。

场景内容维护在脚本的 `SCENARIOS` 中，增删场景时同步 SKILL.md 的规则与数量。运行产物不放回 Skill 目录，不随发布 ZIP 打包。

---

## 目录结构

```
wanfeng-writing-partner/
├── SKILL.md                       # ⭐ 主入口（9 步工作流 + frontmatter）
├── README.md                      # 本文件（维护说明）
├── references/
│   ├── viral-patterns.md          # ⭐ 高互动写法实证（4 篇样本，冲突时以此为准）
│   ├── writing-guide.md           # 写作规范详解（标题 / 结构 / 排版 / 链接）
│   ├── image-workflow.md          # 配图与素材归档流程（截图 / 插图 / 归档 / 引用）
│   ├── cover-workflow.md          # 第 9 步文章封面流程（2350×1000 版面 / 配色 / 文案 / 图床或本地 / 踩坑）
│   ├── privacy-checklist.md       # 发布前脱敏检查清单
│   └── wechat-typesetting.md      # 公众号排版规范（内联样式 / 图片内嵌阈值 / 许可署名）
├── scripts/
│   ├── init_examples.py           # 首次提示前准备本地使用示例（纯标准库，只补缺）
│   ├── init_article_dir.py        # 新建「一篇文章一个子目录」（含 素材/，不覆盖）
│   ├── illustrate.py              # 多风格代码生图（默认配图方式，Pillow）
│   ├── cover_maker.py             # 文章封面渲染：读 cover.json 直绘 2350×1000（Pillow，numpy 可选）
│   ├── warm_illustration.py       # 暖白示例插图生成器（Pillow，跨平台字体探测）
│   ├── check_article.py           # 文章格式自检（纯标准库，无依赖）
│   └── typeset_preview.py         # 排版预览 + 一键复制 + 图片内嵌（核心纯标准库）
└── templates/
    └── article-template.md        # 标准文章骨架模板（init_article_dir.py 复制它建 article.md）
```

---

## 隐私红线（改这个 Skill 前必读）

本 Skill 面向他人分发，**绝不能携带任何人的隐私**：

- ❌ GitHub 用户名、图床仓库地址、PicGo 配置路径
- ❌ 任何本机绝对路径（家目录开头的完整路径）、账号 ID、Token、密钥
- ✅ 图床相关统一写「正文配图不碰图床 / 素材放本地目录」；文章封面只在「本机已有用户配好的图床」时用直链、没有就用本地 `素材/`，不绑定任何人的账号 / 仓库 / 密钥

改脚本或文档后，提交前务必跑一次隐私 grep。把下面尖括号替换成你自己的标识符再查（**不要把真实值写进这条命令、更不要提交进仓库**）：

```bash
# 检查是否残留个人信息：本机绝对路径 / PicGo 配置目录 / 你的用户名 / 你的图床仓库名
grep -rnE "/(Users|home)/|picgo|<你的GitHub用户名>|<你的图床仓库名>" .
```

预期零命中（模板/示例里出现 `example.com`、`os_xxx` 这类占位符是允许的）。

---

## 脚本速查

```bash
# 首次提问前：替换为已存在的用户项目目录；在 Skill 目录中执行此命令
python3 scripts/init_examples.py --project "<用户项目目录>"

# 开新文章：建「一篇文章一个子目录」（article.md + 素材/，不覆盖已有文件）
python3 scripts/init_article_dir.py --root "<文章根目录>" --title "文章短标题"

# 给文章某段配图（默认代码生图 mograph，冷深墨 + 品牌绿；不调生图模型；spec 里的文字来自原文）
python3 scripts/illustrate.py --spec spec.json --out "<文章目录>/素材/261201-flow.jpg"

# 纯观点 / 生活向文章改用暖白风格
python3 scripts/illustrate.py --spec spec.json --out "<文章目录>/素材/261201-flow.jpg" --style warm

# 生成暖白示例插图（需 Pillow，参考版式用）
python3 scripts/warm_illustration.py --out /tmp/illus

# 文章发布前自检（--type 可指定 science/tutorial/release/benefit/announce，默认 auto 推断）
python3 scripts/check_article.py /path/to/article.md
python3 scripts/check_article.py --type tutorial /path/to/article.md

# 第 8 步：生成排版预览页（用 present_files 打开，点「复制到公众号」；
# 带 Pillow 的解释器运行时本地图自动压缩内嵌；--theme mograph 为剪视频（晚枫）深色主题）
python3 scripts/typeset_preview.py /path/to/article.md --theme simple --color orange

# 第 9 步：文章封面（用户同意后；2 倍超采样直绘 2350×1000，主文件 quality=94、归档 quality=93）
python3 scripts/cover_maker.py --spec cover.json \
  --out "<文章目录>/素材/261218-xxx-cover.jpg" \
  --archive "<文章目录>/封面制作-261218-xxx/成品/261218-xxx-cover.jpg"
```
