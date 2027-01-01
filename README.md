# 晚枫 Skills

> 一套**可复用的 AI Skill 集合**：让 AI Agent 通过对话完成自媒体内容生产、短视频剪辑、个人建站、开源协作等场景的完整工作流。

[![GitHub](https://img.shields.io/badge/GitHub-CoderWanFeng%2Fwanfeng--skills-blue?logo=github)](https://github.com/CoderWanFeng/wanfeng-skills)
[![AtomGit](https://img.shields.io/badge/AtomGit-CoderWanFeng1%2Fwanfeng--skills-orange?logo=git)](https://atomgit.com/CoderWanFeng1/wanfeng-skills)
[![skills.sh](https://img.shields.io/badge/skills.sh-Install%20Skills-black?logo=vercel)](https://www.skills.sh/coderwanfeng/wanfeng-skills)
[![skills.sh installs](https://img.shields.io/badge/dynamic/json?url=https%3A%2F%2Fraw.githubusercontent.com%2FCoderWanFeng%2Fwanfeng-skills%2Fmain%2Fdocs%2Fskills-stats.json&query=%24.total&label=skills.sh%20installs&color=black&logo=vercel&cacheSeconds=1800)](https://www.skills.sh/coderwanfeng/wanfeng-skills)

---

## 🚀 快速开始

### 方式一：skills CLI 一键安装（推荐）

无需克隆仓库，一条命令把 Skill 装进你本地的 AI Agent（Claude Code / Cursor / Codex / Cline 等 20+ 客户端）：

```bash
# 安装单个 skill（以 mograph 为例）
npx skills add CoderWanFeng/wanfeng-skills --skill mograph

# 浏览仓库内全部 skill 后交互选择
npx skills add CoderWanFeng/wanfeng-skills
```

### 方式二：克隆仓库手动加载

```bash
# GitHub
git clone https://github.com/CoderWanFeng/wanfeng-skills.git

# 国内网络打不开 GitHub？用 AtomGit 镜像（内容与路径完全一致）
git clone https://atomgit.com/CoderWanFeng1/wanfeng-skills.git
```

然后在你的 AI Agent（Trae / Cursor / Claude Code 等）中加载对应目录的 `skills/<name>/SKILL.md` 即可触发。

### 装好之后，直接开口说：

| 你说 | 触发 |
|---|---|
| 「全网热搜今天值得跟什么」 | hot-topic-radar |
| 「我想搭一个个人博客」 | personal-website-builder |
| 「我想学 XX 这个开源项目怎么用」 | opensource-housekeeper |
| 「这条口播视频帮我自动剪辑，加点动效卡」 | mograph |
| 「这里只有我随手拍的视频和照片，帮我剪成一条 vlog」 | mograph-vlog |
| 「分析一下账号后台数据，看看什么选题最涨粉」 | wanfeng-hit-ops |
| 「把这个商品做成一条带货视频，我不出镜」 | wanfeng-ai-sales-video |
| 「这个选题做一条不出镜的 MG 短视频，横屏」 | ai-style-video |
| 「不登录把这篇公众号文章存下来」 | mp-saver |
| 「把今天的热点写成一篇能发的文章，写完顺手配张封面」 | wanfeng-writing-partner |
| 「给我做一张公众号封面」 | cover-hero |
| 「这条口播帮我剪成晚枫风格的成片，开头先用实拍钩住」 | mograph-pro |
| 「用数字人把这份文稿做成口播视频」 | wanfeng-digital-human |
| 「给我推荐一个免费的 AI，我想做视频」 | wanfeng-free-ai-selector |
| 「用这张官方截图制作小绿书」 | wanfeng-ai-image-post |

---

## 📚 Skill 一览

24 个开源 Skill（含旗舰完整版 mograph-pro 与独立的 mograph-vlog），按场景分组（详细触发词与选用决策表见 [skills/README.md](skills/README.md)）：

### 🔍 选题与资讯

| Skill | 一句话用途 |
|---|---|
| [aihot-topic-selector](skills/aihot-topic-selector/)（已归档） | 每天从 AIHOT 热点数据里自动选题，建 task 目录 [👉 介绍文章](https://www.python4office.cn/ads/ai/tools/AI热点选题/20261116-aihot选题skill-每天自动选一条/) |
| [hot-topic-radar](skills/hot-topic-radar/)（已归档） | 7×24h 监控全网热搜，按关键词过滤 + 热度打分 [👉 介绍文章](https://www.python4office.cn/ads/ai/tools/选题雷达/20261116-选题雷达skill-全网热搜自动收集打分/) |
| [free-ai-models](skills/free-ai-models/) | 搜罗全网可白嫖的大模型（免费站点 / 软件内置 / API 额度）[👉 介绍文章](https://www.python4office.cn/ads/ai/tools/免费大模型查找器/20261116-免费大模型查找器skill-3轮对话问出能白嫖的大模型/) |
| [wanfeng-free-ai-selector](skills/wanfeng-free-ai-selector/) | 晚枫免费 AI 选择器：两问（想做什么 × 打算怎么用）→ 2–3 个能上手的推荐，附实测教程、保质期判断与踩坑提醒（过期或复核超 30 天不出卡，资格不够先给条件备选）[👉 介绍文章](https://www.python4office.cn/ads/ai/tools/晚枫免费AI选择器/261203-101条里挑3个-我的免费AI选择器只问两句话/) [👉 SkillHub](https://skillhub.cn/skills/user_bf8c5b73/wanfeng-free-ai-selector) |

### ✍️ 图文创作

| Skill | 一句话用途 |
|---|---|
| [cover-hero](skills/cover-hero/)（已归档） | 公众号 / 小红书 / 抖音等 8 平台的封面 + 配图（HTML 模板渲染；小红书 / 抖音有专用竖版模板，标题 / 副标题等文案可命令行注入，免手改 HTML）[👉 在线体验](https://qclaw.qq.com/as/BQ2Cw50sNfcy) |
| [wanfeng-writing-partner](skills/wanfeng-writing-partner/) | 晚枫写作搭子：AI 热点 / 产品体验 / 官方资料 → 可直接发布的中文长文，9 步全流程（选题→标题→结构→配图→素材归档→引用→检查→本地排版预览一键复制→文章封面写完必问、放文章开头），一篇文章一个子目录、正文免图床（封面有图床用直链、没有用本地） |
| [wanfeng-ai-image-post](skills/wanfeng-ai-image-post/) | 晚枫AI贴图：一张官方截图 → 公众号小绿书五件套（深墨绿封面 1080×1440 / 纯文本文案 / 原图字节原样归档 / 可重跑脚本 / 期次 README），标题 ≤20 字且 ≠ 封面大字，分栏目文案口径＋治理登记＋两根 QC 校验；只制作不发布 |
| [mp-saver](skills/mp-saver/)（已归档） | 不登录保存公众号文章为单文件 MHTML，离线可看、可直接喂 LLM；v2.0 起纯 Python 标准库零依赖，支持批量保存并生成 index.md 清单 [👉 介绍文章](https://www.python4office.cn/ads/ai/tools/公众号保存侠/20261116-公众号保存侠skill-不登录存成单个文件/) |
| [doc-speedreader](skills/doc-speedreader/) | 晚枫速读侠：任意文档（PDF/Word/PPT 等 15+ 格式）一键转 Markdown + 摘要 [👉 SkillHub](https://skillhub.cn/skills/user_bf8c5b73/wanfeng-doc-speedreader) |

### 🎬 短视频

| Skill | 一句话用途 |
|---|---|
| [knowledge-short-video](skills/knowledge-short-video/)（已归档） | 知识类短视频全流程：口播稿 → 视觉 → 动画 → TTS → 渲染 [👉 介绍文章](https://www.python4office.cn/ads/ai/tools/知识短视频/20261116-知识短视频skill-口播稿到成片一条命令/) |
| [ai-style-video](skills/ai-style-video/) | 晚枫AI动画：一句话生成 MG 短视频，8 风格 × 6 画幅 × 3 配音档，全程零付费；另可做 3–15 分钟 16:9 横版不露脸长片（已有口播 / 录屏 + SRT，画面全自绘）[👉 SkillHub](https://skillhub.cn/skills/user_bf8c5b73/wanfeng-ai-style-video) |
| [wanfeng-ai-model](skills/wanfeng-ai-model/) | 晚枫模特换装：模特图 + 服装图 → 分步确认参数，自动换装、生成卡点音乐、合成 9:16 短片并逐帧质检（生成前确认积分） |
| [mograph](skills/mograph/)（已归档） | 晚枫自动剪视频：给真人口播视频按讲话内容定时弹出字卡 / 数据 / 图表并渲染成片 [👉 SkillHub](https://skillhub.cn/skills/user_bf8c5b73/wanfeng-mograph) |
| [mograph-pro（旗舰开源版）](skills/mograph-pro/) | 开头先选「我自己提供口播 / 用数字人生成口播」，选完再走对应成片流程：语义分镜、逐帧动效、宽屏可选、品牌 logo 自动采集、字幕校订（字幕里品牌名写法先问你改不改）、响度归一、封面换皮；素材不够或自绘动画将超 50% 时去 Pexels 补主题相关可商用素材，动画占比实测 ≤50%；开头前几秒先用实拍素材钩住观众（用户素材优先 → Pexels 实拍 → 自绘兜底）；源码、文档、引擎全部开源（MIT-0） |
| [mograph-vlog（晚枫自动剪vlog）](skills/mograph-vlog/) | 日常碎片 vlog：只给随手拍的视频 / 照片目录，AI 看素材、选形式、写第一人称旁白、排转场与动效，先出几秒样片再成片；不需要口播、稿子或数字人 |
| [wanfeng-digital-human](skills/wanfeng-digital-human/) | 数字人两条路：4–10 秒短片零成本（只扣软件积分）；或用 MiniMax H3 / 千问AI平台 HappyWan 生成长视频（可选 4K/HDR），文稿 / 自有录音驱动口型、画质档位按秒计费 [👉 SkillHub](https://skillhub.cn/skills/user_bf8c5b73/wanfeng-digital-human) |
| [wanfeng-digital-human-pro](skills/wanfeng-digital-human-pro/) | **⚠️ 已停止更新（归档维护，末版 v4.1.0）**，日常做数字人用上面的 `wanfeng-digital-human`。开源 Pro：一次对接八家平台（可灵 / Vidu / HeyGen / D-ID / 百炼万相 / 火山 / MiniMax / ComfyUI）直接调官方 API 出数字人，本地先体检素材与报价，不单独售卖（第三方平台费用另计） |
| [wanfeng-ai-sales-video](skills/wanfeng-ai-sales-video/) | 晚枫 AI 带货视频：商品链接 / 商品图 / 卖点文字 → 9:16 竖屏 24.6 秒、9 场景的**不出镜带货片**（商品图 + MG 动画卡 + TTS 配音），全程本地零付费；商品信息卡为唯一事实源，带货五段式口播稿 ≤125 字，广告法合规闸不过就停；复用 ai-style-video 渲染后端，不接药品 / 医疗器械 / 保健食品 / 医美 / 金融 / 法律类目 |

### 🌐 建站与开源

| Skill | 一句话用途 |
|---|---|
| [personal-website-builder](skills/personal-website-builder/) | 对话式引导建个人网站（博客 / 知识库 / 作品集 / 简历）+ 多平台一键部署 [👉 SkillHub](https://skillhub.cn/skills/user_bf8c5b73/wanfeng-personal-website-builder) |
| [opensource-housekeeper](skills/opensource-housekeeper/) | 晚枫开源管家：每次打开先问「今天想找哪方面的 AI 项目？」，选完方向跑遍国内外所有开源平台找项目，再零基础陪跑「找到 → 讲清 → 跑通 → 读懂 → 改一处用出效果」，也能反向发布 [👉 SkillHub](https://skillhub.cn/skills/user_bf8c5b73/wanfeng-opensource-housekeeper) |
| [repowiki-generator](skills/repowiki-generator/) | 晚枫知识库：为任意项目生成结构化 Wiki 文档，让 Agent 秒懂项目 [👉 SkillHub](https://skillhub.cn/skills/user_bf8c5b73/wanfeng-repowiki-generator) |
| [workbuddy-daily-credits](skills/workbuddy-daily-credits/)（已归档） | WorkBuddy 成长中心每日积分自动领取（签到 / 猫猫旅行 / 开盲盒）[👉 介绍文章](https://www.python4office.cn/ads/ai/tools/WorkBuddy积分/20261116-workbuddy积分skill-签到猫猫盲盒自动领/) |
| [wanfeng-ai-speed](skills/wanfeng-ai-speed/) | 晚枫AI加速器：AI 客户端变慢 / 卡顿 / 吃内存 / 占磁盘的只读体检（五层取证、自动发现本机客户端）→ 按性价比给动作 → 分级清理（默认预演、删除前过白名单，数据库 / 技能 / 会话历史 / 密钥不碰），macOS / Linux / Windows 三平台通用 |

### 📊 数据与运营

| Skill | 一句话用途 |
|---|---|
| [wanfeng-hit-ops](skills/wanfeng-hit-ops/) | 晚枫爆款数据分析：多平台账号后台数据 → 归类 → 解析 → 爆款归因 → 月度运营报告。**不看播放量看每千播放涨粉与收藏**，识别真爆款与伪爆款，产出带数据范围声明与反例的复盘稿 |

> **公开的 24 个 Skill 全部开源**：旗舰完整版 **mograph-pro** 的源码、文档与配套资产同样公开（MIT-0），与 **wanfeng-digital-human-pro** 一样不再单独售卖。仓库里另有 `mograph-pro-pay`，是私有 mograph-pro 的支付宝按任务授权适配器，只做验付与授权、不属于公开交付物，因此不计入上表。

---

## 🔗 推荐链路

Skill 之间相互独立，但串起来就是完整生产线：

```
图文线   [选题雷达/AIHOT] → [wanfeng-writing-partner] 写长文（含配图/本地排版预览/文章封面）→ 发布
小绿书线  一张官方截图 → [wanfeng-ai-image-post] 五件套（深墨绿封面 + 分栏目文案 + 治理登记 + QC）→ 发布
短视频线  [选题] → [knowledge-short-video] 出镜片 / [ai-style-video] 不出镜 MG 片（竖版短视频或 3–15 分钟横版长片）→ 发布
口播包装  已拍口播视频 + 讲稿 → [mograph] 弹卡动效成片 / [mograph-pro] 语义分镜 + Pexels 补素材（动画占比 ≤50%）+ 开头实拍钩子 → [cover-hero] 同视觉封面
数字人线  文稿 / 自有录音 → [wanfeng-digital-human] 4–10 秒零成本短片，或 MiniMax H3 / 千问AI平台 HappyWan 长视频（可选 4K/HDR）
vlog 线   随手拍视频 / 照片目录 → [mograph-vlog] 选形式 + 写旁白 + 排转场 → 出片
存档线    [mp-saver] 公众号文章 → MHTML → [doc-speedreader] 转 Markdown → 喂 LLM
建站线    [personal-website-builder] 建站 → [opensource-housekeeper] 推 GitHub
数据线    [wanfeng-hit-ops] 后台数据 → 爆款归因 → 月度报告 → 下期选题实验 → 回到选题
选工具线  [wanfeng-free-ai-selector] 想做什么 × 怎么用两问 → 2–3 个免费 AI + 保质期与坑 → 再进对应的生产线
带货线    [wanfeng-ai-sales-video] 商品链接 / 商品图 / 卖点 → 商品信息卡 → 合规预检 → 9 句口播稿 → 复用 ai-style-video 渲染 → 封面 + 发布包
```

---

## 🏗️ Skill 结构与设计原则

每个 Skill 都是一个自包含目录，`SKILL.md` 是对外契约（AI 读 frontmatter 决定何时触发，读正文决定怎么做）：

```
skills/<skill-name>/
├── SKILL.md      # ⭐ 核心：对话流程定义
├── references/   # 参考文档（命令速查、模板、配置说明）
├── scripts/      # 可执行脚本（以 Python 标准库为主）
├── templates/    # 模板文件
└── assets/       # 静态资源
```

所有 Skill 遵守同一套 UX 契约：**纯对话式 · 一问一答 · 默认推荐 · 人话解释 · 失败兜底（5 段式） · 零假设 · 不强推**。

---

## 📦 分发渠道

| 渠道 | 形态 |
|---|---|
| [GitHub](https://github.com/CoderWanFeng/wanfeng-skills) / [AtomGit 镜像](https://atomgit.com/CoderWanFeng1/wanfeng-skills) | 源码与内容源头 |
| [skills.sh](https://www.skills.sh/coderwanfeng/wanfeng-skills) | `npx skills add` 一键安装；安装量每日自动统计并显示在顶部徽章 |
| [SkillHub](https://skillhub.cn/skills/user_bf8c5b73) | 开源 Skill 发布页 |
| WorkBuddy 开放平台 | ZIP 包上架（含 mograph-pro） |

---

## 📝 添加新 Skill

在仓库根 `todo/` 目录建待办文件夹（设计笔记 + 需求起点），然后用 `skill-creator` 创建 Skill 到 `skills/` 下。
成熟范式参考 [personal-website-builder](skills/personal-website-builder/SKILL.md)。

---

## 📄 License

根仓库默认采用 **MIT**，见 [LICENSE](LICENSE)。

各 Skill 目录若有独立许可说明，以该目录为准（例如 `mograph` 为 MIT-0）；SkillHub 等发布包以对应发布元数据为准。

`mograph-pro` 已开源，采用 **MIT-0**（与 `mograph` 一致），见 [LICENSE.md](skills/mograph-pro/LICENSE.md)。其中封面底图含晚枫本人形象，该形象素材仅授权用于「固定底图换字换 logo」的封面换皮用途，不得用于训练模型或二次分发。本次开源不追溯改变其他 Skill 的既有授权。
