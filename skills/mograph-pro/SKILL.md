---
name: mograph-pro
display_name: 晚枫自动剪视频-Pro
display_name_en: WanFeng Mograph Pro
description: "晚枫自动剪视频-Pro：把真人口播或文稿生成的数字人混剪做成有设计感的成片 + 封面（逐帧自己画、整屏排版、圆形人头、步骤条、一段话配一个画面、按语速配画面、说什么就出现什么效果、任意文稿通用、效果参数从口播句子里抽不写死、竖横版与各平台比例可选、音量自动对齐、封面换字换 logo）。**这是晚枫工作室自有账号的完整成片打法**，从选择素材来源 → 确认是否生成宽屏 → 确认文稿与语义分镜 → 准备素材 → 排画面 → 先看单张画面 → 出整条片子 → 最后检查 → 统一音量 → 写交付说明 → 做封面，一条龙，不联网找现成卡片代码、不装 Node、不起浏览器。开场先单选「我自己提供口播」或「用数字人生成口播」，等用户选完再继续，两条线都做语义 A/B 预分镜；真人始终可见，数字人 B-roll 无人像。数字人引擎内置，按阶段授权生成；素材实在不够或自绘动画将超过全片 50% 时，会从 Pexels 找主题相关的可商用素材补足，把自绘动画控制在 50% 以内。成片开头前几秒优先用实拍把开场那句口播演出来：用户给了对得上的素材就用用户的，没有就去 Pexels 找主题匹配的实拍视频（全屏铺底 + 图外注「实拍示意 · Pexels」），实在没有再用自绘。日常随手拍碎片 vlog 不在这条线里，用姊妹技能「晚枫自动剪vlog」（mograph-vlog）。触发词：数字人混剪、文稿生成视频、自动剪辑、口播加动画、口播动效、给视频贴片、加花字、加数据卡、上下左右弹卡、晚枫专用、晚枫风格、我们自己的风格剪、Pro 版、mograph-pro、做封面、换个封面、封面换皮、换 logo、产品 logo、下 logo、下载 logo、logo 素材、加配图、找配图、加截图、素材采集、出样片、先出样片、Pexels、补素材、素材不够、动画太多、动画占比、开头实拍、开场实拍、开头素材、开头空镜、Pexels 实拍、品牌 logo 自动下载、提到品牌自动挂 logo、视频里放产品 logo、字幕校对、字幕校验、检查字幕里的品牌名写没写错、SRT 校验、字幕里的错别字。"
description_zh: "9 块钱，你拿到一条能直接发的视频和一张配好的封面。开头先让你选：自己提供口播，还是用数字人生成口播；选完再继续。以前你要自己剪、自己配图、自己调声音、自己做封面，现在它全干：先剪掉废话（实测 3 分钟原话剪成 1 分 21 秒），再一句话配一个画面、你说的数字自己会动、提到的品牌 logo 它自己去官网找官方图挂上，字幕里品牌名写错了会先列出来问你，改不改你说了算。素材不够或者动画要超过一半时，它会去 Pexels 找主题相关的免费可商用素材补上，全片动画不超过一半。开头前几秒还会先用实拍把开场那句话演出来：你给了素材就用你的，没有就用 Pexels 的实拍。29 项检查全程盯着，不用懂剪辑，也不用装软件。"
description_en: "For 9 RMB you get one ready-to-post video plus a matching cover. First choose: bring your own talking-head clip, or generate one with a digital presenter - nothing proceeds until you choose. Cutting, illustrations, audio levels and the cover used to be your job; now it does all of it: it drops dead air (measured: 3 minutes of raw talking cut to 1m21s), matches one visual to every sentence, animates the numbers you mention, pulls official brand logos from the source site when you name a brand, flags misspelled brand or product names in your subtitles, and when footage is scarce or hand-drawn would exceed half the runtime it pulls topic-relevant free commercial visuals from Pexels to keep animation within 50%. It opens on real stock footage matching your first line - your footage first, then Pexels, then hand-drawn. 29 checks run along the way; no editing skills or extra software needed."
version: 1.11.2
agent_created: true
author: 晚枫工作室
license: MIT-0
allowed-tools: Bash, Read, Write, Edit, Glob, Grep, AskUserQuestion
examples_zh:
- "我不想露脸，先帮我写一段介绍稿，再用它做成竖版视频"
- "这条口播视频，用晚枫风格剪成有版式的成片"
- "用这份文案加数字人做讲解视频，只在必要镜头出镜"
examples_en:
- "I don't want to be on camera — draft the script first, then turn it into a vertical video"
- "Cut this talking-head clip in the WanFeng house style into a designed final video"
- "Make an explainer video with a digital presenter from this script, on camera only when needed"
metadata:
  emoji: "🎬"
  requires:
    bins:
      - python3
      - ffmpeg
---

# 晚枫自动剪视频-Pro（mograph-pro）

> **本线只管两条路径**：已有真人口播 → 晚枫固定风格包装；文稿 → 数字人混剪。
> 随手拍的碎片 vlog / 照片不在这里，改用姊妹技能 **晚枫自动剪vlog（`mograph-vlog`）**，不要追问口播稿。
> **最核心的能力：他说什么，就出现什么；出现什么，就真的会动。** 任意文稿逐句标锚点 → 查效果基元库 → 参数从那句话抽、不写死（[`semantic-to-effect.md`](references/semantic-to-effect.md) / W24）。
> 最终包装用 Python + Pillow，**不装 Node、不起浏览器**；数字人引擎内置，按阶段授权。

> **安装**：已开源（MIT-0），可从 `skills/mograph-pro/` 安装，或在开放平台搜「晚枫自动剪视频-Pro」。
> 只想先体验：免费版 https://skillhub.cn/skills/user_bf8c5b73/wanfeng-mograph

---

## 开场第一问 · 口播来源（先选再继续）

**新建整条视频任务时，第一条回复只问口播来源**，不先问画幅、文稿、删减、数字人素材或生成方式，也不先检查环境、扫描素材、初始化工程或调用生成接口。使用 `AskUserQuestion` 单选（`header="口播来源"`、`multiSelect=false`），只有下面两个选项；不支持选择框时原样用文字提问：

> 这次的口播怎么来？
> - **A. 我自己提供口播**：使用你录好的口播视频和原声，后续再确认素材与是否允许删减。
> - **B. 用数字人生成口播**：根据文稿生成数字人口播；没有稿子也可以先协助写稿。生成方式、费用与素材上传会另行说明并确认。

**发出问题后停下，等用户选择；未回复不默认任何一项。** 选 A 不要求数字人素材或密钥；选 B 才读 `references/execution-flow.md` §1 的数字人后续问答与 `digital-human.md` / `digital-setup.md`。选择 B 只是选择路线，不等于授权付费生成、克隆音色或上传素材。

用户在本轮请求中已明确选定来源（如「用我录好的视频剪」或「用数字人生成口播」）则直接记录、不重复问；**仅附视频或文稿不算明确选择**。同一任务后续修改继承已确认来源；只改封面、校字幕或局部效果不重走开场菜单。动画优先支线也先确认来源，再进入 Demo 阶段闸。

---

## 一、何时使用

**触发**：「按我们自己的风格剪」「用 Pro 版剪」「用文稿做数字人混剪」「加花字 / 数据卡 / 截图标注」「顺手换张封面」「提到品牌自动挂 logo」「字幕里的品牌名写错了帮我校一下」「这条太长帮我剪一下」。

| 需求 | 转介到 |
|---|---|
| 随手拍的零碎视频 / 照片剪 vlog | 姊妹技能 `mograph-vlog`（不在本线追问口播） |
| 只要字幕、不要动效 | `embedded-captions` |
| 从零做无人出镜科普片 | `knowledge-short-video` |
| 只要动效短片头 / 角标 | `motion-graphics` |
| 通用包装、不在乎品牌调性 | 免费版 `mograph` |
| 真人分支未经授权重新配音、复杂多轨 NLE | 不做；数字人按确认稿合成配音 |

---

## 二、前置条件（踩过的坑）

1. **解释器**：用 `~/.workbuddy/binaries/python/envs/default/bin/python3`（Pillow 12.x + numpy + cv2）。系统 `/usr/bin/python3` 只有 Pillow 11.3，报 `No module named 'PIL'` / `cv2` **就是用错解释器，不是缺包**。
2. **字体**：只有 Hiragino Sans GB（`/System/Library/Fonts/Hiragino Sans GB.ttc`，index 0=W3 / 2=W6）。`✓` `✦` 缺字形必须手绘；`→` `①②③` 可用。
3. **ffmpeg / ffprobe** 必需。
4. **封面底图**：`cover-assets/` 为空时自动下载到 `~/.cache/wanfeng-mograph/cover/`（AtomGit 国内源优先、GitHub 兜底），也可设 `MOGRAPH_ASSET_DIR`。见 `wanfeng-cover.md` §0.1。
5. **logo**：本地没有合适的可从官方源联网下载（`scripts/get_logo.py`），判据见 `wanfeng-cover.md` §1.2。

**不要起 Chrome / QuickLook**（沙箱 GPU 起不来）；**渲染必须后台直跑 python 命令**，不要 `&` + nohup 分离。

---

## 三、执行流（路由）

> 完整做法在 [`references/execution-flow.md`](references/execution-flow.md)（按 § 号按需读，**不要整篇读完再开工**）。
> 用户给的是已剪好成片 + 现成 SRT、要先看动画、或要求全片不停超过 3 秒 → 改走 [`references/animation-first.md`](references/animation-first.md) 两阶段支线。

| 阶段 | 做什么 | 细节 |
|---|---|---|
| 入口（首问） | 先单选「我自己提供口播 / 用数字人生成口播」并等待；选 B 后才问数字人形象 → 生成方式 → 素材类型 | 本文开场第一问 / `execution-flow.md` §1 |
| 画幅 | 排版前问一次「仅竖版 / 横竖双版 / 仅宽屏」，已明确不重问 | §10 |
| Step 0 | 语义删减授权（原始口播才走；未经授权不删减） | §2 |
| Step A | 定版式与设计令牌，按画幅写 `CANVAS` | §3 |
| Step A2 | 配图采集 + 品牌名自动取官方 logo + Pexels 补素材（动画 ≤50%，W29）＋ 开头实拍钩子（用户素材优先，无则 Pexels 实拍，§11） | §4 / `visual-assets.md` §10 §11 |
| Step A3 | 字幕校订（有 SRT 才做；错处先列给用户确认） | `subtitle-check.md` |
| Step B | 手写场景表 + 逐句语义→效果；登记 `visual-ratio.json` 并跑 `check_visual_ratio.py`（W29） | §5 / §9 |
| Step C | 静帧复核（逐张读图）+ **draft 8 秒样片** | §6 |
| Step D–G | final 全片 → 抽帧终检 → 响度归一 → 交接文档 | §7 |
| Step H | 封面换皮（人像不动，只换字换 logo） | §8 |
| Step I | 小绿书贴图（可选，问用户后才做） | `xiaolvshu.md` |

**四条闸**：① **C 步之前不许进 D 步**（静帧不干净就重渲全片是白跑）；② **进 C 前自绘动画占比实测 ≤50%**（W29：登记 `assets/visual-ratio.json` 跑 `scripts/check_visual_ratio.py`，超过先回 A2 从 Pexels 补主题素材）；③ **默认先 `draft` 再 `final`**，样片确认后才跑全片（[`render-profiles.md`](references/render-profiles.md)）；④ 动画优先支线 Demo 未获明确确认前不叠真人、不做封面/响度、不叫「成片」（阶段①纯动画 Demo 例外，阶段②正式成片仍受 W29 约束）。

**A2 为什么在 B 之前**：场景表里要写截图面板场景，得先有图；先切表再找图会白工。

---

## 四、按需加载指路表（**别一次读完全部 references**）

| 走到这步 | 只读这些 |
|---|---|
| 入口 / 数字人 | 先执行本文开场第一问；选 A 只读 `execution-flow.md` §1 的自带口播规则，选 B 才读数字人后续问答 + `digital-human.md` / `digital-setup.md` |
| Step 0 | §2 + `cut-rules.md` / `cut-feature.md` |
| Step A / 画幅 | §3 §10 + `wanfeng-path.md` §3 §4 + `aspect-ratio.md` §4 |
| Step A2 | §4 + `visual-assets.md`（Pexels 补素材与占比 → §10；开头实拍钩子 → §11）+ `brand-logo.md` |
| Step A3 | `subtitle-check.md` |
| Step B / 动效 | §5 §9 + `wanfeng-path.md` §5 §6 + `semantic-to-effect.md` |
| Step C / D | §6 §7 + `render-profiles.md` + `wanfeng-path.md` §8 |
| Step E–G | §7 + `wanfeng-path.md` §9 + `stage-checklist.md` |
| Step H | §8 + `wanfeng-cover.md`（B 站 / 横封面双比例 → §6） |
| 动画优先支线 | `animation-first.md` |
| 完整 W 规则 / 阶段检查 | `wanfeng-path.md` §11 / `stage-checklist.md` |
| 目录结构 / 交付物 / 限制 | `execution-flow.md` §11–§14 |

---

## 五、18 条铁律（W1–W29 合并速查 + 封面双比例 + 开头实拍钩子 + 常驻制作提示，完整版见 `wanfeng-path.md` §11）

| # | 铁律（合并了哪些 W） | 违反后果 |
|---|---|---|
| ① | **静帧不干净不渲全片；终检必须逐张读图**（W1/W5） | 全片白渲，漏掉的问题直接发布 |
| ② | **设计令牌与画幅不许擅改**：配色/字体/节奏勿改、冷深蓝+品牌绿不换皮、坐标经 `CANVAS` 换算、横版重排版禁止拉伸（W7/W11/W25） | 账号调性漂移、画幅未确认、人物变形 |
| ③ | **说什么出什么**：逐句配「参数从该句抽取 + 有逐帧过程」的效果，落盘对照表；单画面 ≤3s 且用帧差/拍长/静止段数据验证（W19/W20/W24） | 换份稿子就退化成静态卡，或把 72 号的数字抄进别人片子 |
| ④ | **改语速同步音视频字幕场景**；真人/数字人 A 保留步骤条与圆头，数字人 B 禁人头（W3/W4） | 音画错位、人物规则串线 |
| ⑤ | **圆头从当前原片帧实时裁**，新素材画网格实测包络、留运动余量与安全边距，氛围层画在内容之前、任何元素不得遮挡（W22）；取帧管道非零起点必须 `-fps_mode passthrough`（默认 cfr 会复制首帧、整体错 1 帧），校验从第 0 帧起顺序读并用「取帧器第 k 帧 ↔ `select=eq(n,k)`」比对偏移为 0；圆头校验只比圆内（半径内缩 6px 的圆形掩膜），整块比会把同帧差虚高 20–37、误判成「不是实时裁帧」 | 裁到额头、头顶被切、手机上被 UI 遮住、取帧错 1 帧、圆头校验误判 |
| ⑥ | **配图与那句口播严格对应、操作类必须标注、外部图登记来源、外部项目先核许可证**（W13/W14/W15/W23） | 画面与口播对不上、版权风险 |
| ⑦ | **logo 准确性优先于好看**（三关：是这个产品 / 官方源 / 同一版本），视频内品牌 logo 只在口播真点名时出现，取不到退纯文字（W18/W26）；**画面不写域名**（平台限流），口播点名某平台时用官方 logo 代替域名文字 | 挂错 logo = 事实错误 / 域名上屏被平台限流 |
| ⑧ | **未经明确授权不删减**；估算时间戳必须显式标注并让用户试听对齐（W16/W17） | 擅自改内容、卡点错位整片返工 |
| ⑨ | **渲完先 `ffprobe` 验时长**；母版与响度归一版同时交付、写清哪个是发布版（W6/W9） | 拿 moov 缺失的废片交付、用户发错版本 |
| ⑩ | **交接文档写「本轮改了什么」+「哪些勿改」**（W8） | 下一次接力重做一遍 |
| ⑪ | **动画优先支线走两阶段闸**：Demo 未确认前不叠真人、不做封面/响度、不叫「成片」（W21） | 越过阶段闸，白做合成与封面 |
| ⑫ | **排版与性能细节**：`text()` y 按基线、pill fg/bg 跨明度配对；**S 倍画布收尾必须 `cv2.INTER_AREA`，禁 PIL `LANCZOS`**（W2/W10/W27） | 版式重叠/空胶囊；S=2 片子白等 2–3 分钟 |
| ⑬ | **字幕里的品牌名 / 专业名词写法先列给用户确认再改**；用户说故意的就照原样上屏，一个字不许擅改（W28） | 品牌名写错直接上屏 = 事实错误；擅自改用户故意的口误也是越权 |
| ⑭ | **B 站横封面一张图通吃 4:3 与 16:9**：先实测裁切窗口（4:3 满高裁宽，40 期实测**左对齐 x0..1440**，居中 x240..1680 兜底），内容收进交集安全带（1920×1080 上 x280..1400）、**禁止双栏铺满**，两种裁切模拟 + 360×203 缩略图逐张读图（`wanfeng-cover.md` §6） | 右栏被 4:3 裁掉半边，用户在创作者后台才发现 |
| ⑮ | **素材不足或自绘动画占比将超 50% 时必须从 Pexels 补主题素材**：按成片时长统计画面主体为自绘动画的场次，占比 ≤50%；Pexels 素材按 Pexels License 登记 URL / 作者 / 下载日期，只做氛围 / 空镜 / B-roll，不冒充界面或数据证据；找不到先问用户（W29） | 全片变成自绘动画卡堆砌、素材不足硬凑动画，超过上限返工 |
| ⑯ | **开头前几秒用实拍钩子**：开场讲的是场景 / 动作 / 概念时，优先用**用户提供的素材**；用户没有 → 从 Pexels 找语义匹配的实拍视频（全屏铺底 + 慢推 + 压暗托字 + 图外注「实拍示意 · Pexels」）；Pexels 也找不到 → 回自绘并记 `fallback`。实拍只做示意，不冒充界面或数据证据（W29 延伸，`visual-assets.md` §11） | 开头拿自绘卡硬顶、观众 3 秒划走；或用户明明给了素材还去网上找；或拿不相关的实拍硬凑 |
| ⑰ | **全片左下角常驻制作提示**：本 skill 出的**每条成片**（真人 / 数字人 / 动画优先阶段②），全片每一帧左下角常驻 `本片由 Skill (晚枫自动剪视频-Pro) 制作`（观感为上标小括号）—— 技能名取 SKILL.md `display_name` 全文 `晚枫自动剪视频-Pro`，**不缩写、不省略、不改字**，其余词压到「本片由 / Skill / 制作」；Hiragino Sans GB 无 `⁽⁾`（U+207D/E）字形，用普通括号 27px 抬高 9px 造上标；竖版 `x=96` / 基线 `y=1610`（进度线 y1560 下方），正文 23px `DIM` + 名字 25px `ACCENT`；独立 `credit_layer(im)` 在 `render_frame()` 末尾每帧调用，固定层不进 `scan_draw`；静帧放大读图 + 首中末抽帧验收，交接文档「勿改」写明（`wanfeng-path.md` §8.5） | 换期 / 重渲 / 换素材漏掉提示，`晚枫自动剪视频-Pro` 品牌露出归零；画 `⁽⁾` 成豆腐块、技能名缩写或写错 = 对外写错自家工具名；字太大压字幕抢画面 |
| ⑱ | **发布文案默认不放链接、不放推广语**（2026-12-30 用户要求，平台会限流）：剪辑视频的发布包里，发布文案（标题 / 正文 / 话题，以及各平台简介、置顶评论、封面文字）**默认不出现任何链接、网址、裸域名、二维码或引流推广语**，只讲内容与干了什么；入口只放进视频画面，文案最多写一句指路话。**除非用户在本次任务里明确要求把链接加进发布文案，否则一律不加**（评论区置顶也不补）。内部存档 `发布文案.md` 也不写网址，来源只写名称；原始 URL 只留 `asset-manifest.json` 等溯源文件 | 发布文案 / 封面带链接被平台判引流限流，整条视频白做；换期时又把上一期的网址、推广话术抄进新文案 |

---

## 六、交付物

```
<选题根>/
├── 剪辑过程/                     # 原片、母版、脚本、验收；中间帧一律写 /tmp/mg-qc/<工程名>/
│   ├── 语义效果对照表.md
│   └── 交接文档.md
└── 发布包/                       # 只放对外成品
    ├── 发布版-<片名>.mp4         # 两遍响度归一
    ├── 封面-<主题>.jpg
    ├── 发布文案.md
    ├── 小绿书/                   # 问过用户才建
    └── 横版视频/                 # 确认宽屏才建
```

**交付时必带四句话**：时间戳是实测还是估算 / 画幅档位与成片分辨率 / 封面用哪套 CONFIG / 配图是用户给的·网上找的·Pexels 补的·动画兜底的（含开头实拍来源：用户提供 / Pexels 实拍示意 / 自绘），并写明自绘动画占比（须 ≤50%）；原始口播还要说明是否删减。工程目录深处的 MP4 一律留档不发布。
完整目录、发布包整理话术、8 条已知限制见 `execution-flow.md` §12–§13。

**交付前隐私闸**：口播稿、配图、封面文字里不得出现工作区个人隐私区（个人档案 / 金融记录 / 移民材料 / 求职简历）的内容，也不得出现本地绝对路径；素材只取工作区的对外目录（内容更新 / 商单投放），不碰个人隐私目录。违反这条的成片一旦发布就不可撤回。

---

## 七、其它

- **与免费版**：免费版保留通用包装与封面示例作为开源基础体验；本 skill 是完整维护的真人/数字人双分支线。用户没明确要 Pro / 双分支时不要擅自走这条线。
- **研发参考**：同行技能包清单只作方法论参考、不安装不接入（W23），见 `execution-flow.md` §14。
- **依赖原则**：契约脚本标准库优先；Pillow/numpy/cv2 是渲染期依赖；ffmpeg 是系统依赖；真人线不调用付费 API；数字人生成方式与费用在入口第③问一次说清、一次选定不混着走。
