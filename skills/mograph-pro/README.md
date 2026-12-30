# 晚枫自动剪视频-Pro（mograph-pro）

> **v1.11.0：每条成片全片左下角常驻制作署名** —— 本 skill 出的每条成片（真人 / 数字人 / 动画优先阶段②）全片每帧左下角 `本片由 Skill (晚枫自动剪视频-Pro) 制作`（观感上标小括号）；技能名取 `display_name` 全文不缩写，字号 23/25px、竖版 `x=96 / y=1610`，`credit_layer(im)` 每帧调用（`SKILL.md` §五 ⑰、`wanfeng-path.md` §8.5）。
> **v1.10.0：成片开头前几秒先用主题实拍素材钩住观众** —— 开场讲场景 / 动作 / 概念时，优先用**用户提供的素材**；用户没有就去 Pexels 找语义匹配的实拍视频，全屏铺底 + 慢推 + 压暗托字 + 图外注「实拍示意 · Pexels」；Pexels 也没有就回自绘并记 `fallback`（`SKILL.md` §五 ⑯、`visual-assets.md` §11）。
> **v1.9.0：素材不够或动画太多时，自动去 Pexels 找主题相关的免费可商用素材补上** —— 自绘动画按成片时长实测不能超过 50%，超了就从 https://www.pexels.com/ 补图片 / 视频到原本要自绘动画的场次（登记来源与 Pexels License；只配氛围 / 空镜，不冒充界面或数据证据）。
> **v1.8.1：开头先选口播来源** —— 「我自己提供口播」或「用数字人生成口播」，选完再继续；不会一上来就要稿子、问画幅或选生成平台。
> **v1.8.0：字幕里的品牌名写错了会先列出来问你，改不改你说了算**（大小写 / 空格 / 连字符 / 常见错拼都查得出来，你说故意的就照原样上屏）。
> **v1.7.0：主线瘦身 74% + 新增 draft/final 两档渲染** —— SKILL.md 从 50KB 压到 13KB（细节按需加载），改版式先出 8 秒样片，实测 3.9 秒出片，不再每次等全片。
> **v1.6.0：口播里提到品牌名，画面上自动长出那个品牌的官方 logo**（识别 → 取件 → 上屏 → 兜底，一条龙）。
> **v1.5.0：日常碎片 vlog 已拆分为独立技能「晚枫自动剪vlog」（`mograph-vlog`），本 Pro 回到真人口播 / 数字人两条成片路径。**
> 真人口播 / 文稿生成数字人混剪 → 确认是否出宽屏 → 成片 + 封面 + 可选小绿书贴图。第一步选择来源；两线都做语义 A/B 分镜。真人全程有人，数字人只在 A 段出镜、B 段为纯素材且旁白连续。
> 晚枫工作室自己账号用的成片打法，全流程写死成一个 skill：不用装 Node、不用起浏览器、不联网找现成的卡片效果代码。
> 本次更新内容与「还没验的部分」见 [CHANGELOG.md](CHANGELOG.md)。

---

## 一、30 秒看懂

**日常随手拍的碎片视频 / 照片剪 vlog 不在本 skill**：那条线已经独立成姊妹技能 [晚枫自动剪vlog（`mograph-vlog`）](../mograph-vlog/README.md)——只给素材目录，AI 看素材、选形式、写第一人称旁白、排转场与动效，不要求口播或稿子。下面的固定风格、圆头和封面是**本 Pro 的口播 / 数字人路径**。

免费版继续保留通用路径、晚枫专用路径和封面示例。下表重点比较**免费版通用路径**与 Pro 完整维护版；Pro 另提供完整打包交付、配套资产、持续更新与使用支持。

| | 免费版 `mograph` 通用路径 | **本 skill（Pro）** |
|---|---|---|
| 定位 | 给任何口播做**通用包装** | 晚枫账号的**专属成片线** |
| **说什么出什么（最核心）** | 贴静态字卡 | **任意文稿逐句配对应、且真的会动**的效果；参数从那句话里抽、不写死；换使用者、换稿子照样成立。你用大白话说「数字给我滚起来」也能直接改出来（`semantic-to-effect.md`） |
| **宽屏可选** | 固定一种 | 成片排版前一次选定：只做竖版 9:16（推荐）、横竖各一份、只做宽屏 16:9。宽屏按左右分栏重排，配独立横版封面（`aspect-ratio.md`） |
| 卡片怎么排 | 按内容自动判断卡片类型，自动放到上下左右 | **一段话配一个画面**，一个一个自己定 |
| 用什么工具做 | Remotion / HyperFrames / ffmpeg | **逐帧自己画**（本地包装用 CPU；数字人另选生成后端） |
| 整体样式 | 跟你的参考片走 | 固定一套样式（冷深蓝 `#0A0E13` + 品牌绿 `#00D693`） |
| 招牌排版 | — | **整屏排版**：背景 + 标题 + 主体卡 + **步骤条**；真人及数字人 A 保留圆形人头（**留手机安全边距，不贴上下边缘**），数字人 B 无人头 |
| 原始口播剪干净 | 有（先问过你） | 有，且**规则连具体数字一起给你**（71 号实证：184.14s → 114.32s，刀口 7/7 命中人工标注、零误删）；已剪成片 + 自带字幕则整步跳过、恒等映射 |
| 动画优先两阶段 | 无 | **有**（72 号实证）：先出纯动画 Demo 等你确认，再叠真人层；口播点名「动画」处逐帧真动，**全片任一画面不停超过 3 秒**，帧差数据验收 |
| 开头提速 | 无 | 真人保留底片与时间映射同步提速；数字人默认 1.0×，避免破坏口型 |
| 音量统一 | 无 | 有（自动量一遍，音量对齐到平台要求，出 **-14.4 LUFS** 的上传版） |
| 封面 | 无 | 有（**固定底图换字换 logo，人像完全不动**，自动检查三处；文案按视频号缩略图适配：更粗、更靠下） |
| **视频里的品牌 logo** | 无 | 有（**口播提到 GLM / MiniMax / WorkBuddy… 就自动取官方 logo 并上屏**；自动去白底裁留白、自动登记来源；取不准就退纯文字，**不拿近似 logo 硬凑**） |
| **字幕里的品牌名 / 专业名词** | 无 | 有（有 SRT 时先校一遍：`chatgpt` → `ChatGPT`、`Langchain` → `LangChain`、`nodejs` → `Node.js`；**错处逐条问你，你说故意的就照原样上屏，一个字不改**） |
| **素材不足 / 动画占比 ≤50%** | 无 | 有（素材实在不够或自绘动画将超全片 50% 时，自动去 **Pexels** 找主题相关的图片 / 视频补进原本要自绘动画的场次，按成片时长实测占比 ≤50%，见 `visual-assets.md` §10） |
| **开头实拍钩子** | 无 | 有（开场讲场景 / 动作 / 概念时，前几秒先用实拍把这句话演出来：**用户提供素材优先 → 没有就去 Pexels 找语义匹配的实拍视频**（全屏铺底 + 慢推 + 图外注「实拍示意 · Pexels」）→ 也没有就回自绘并记 fallback，见 `visual-assets.md` §11） |
| 小绿书 / 小红书贴图 | 无 | 有（发布包整理时问一次，3:4 竖版 1080×1440，1 张主封面 + 3–4 张内页，深墨绿终端工作台风，`xiaolvshu.md`） |
| 交付说明 | 简版 | 八节交付说明（写清「本轮改了什么」「哪些勿改」） |

---

## 二、你买到的是什么

![晚枫自动剪视频-Pro · 执行流总览](assets/execution-flow.png)

**双来源、统一成片流程**，保留原真人剪辑功能，数字人引擎已内置，无需安装其他 Skill：

```
入口  首问单选      → 我自己提供口播 / 用数字人生成口播；等你选择后才继续
画幅 是否生成宽屏   → 未明确则一次选定：仅竖版 / 横竖双版 / 仅宽屏
0   确定可用文稿    → 真人先问删减；数字人无稿先协助写稿并确认
预分镜 语义 A/B     → 内容与素材需求（估时不能当最终时间）
数字人 素材准备    → plan → 配音试听 → 第一段出镜样段 → 补齐 → 完整时间轴
A   定版式与令牌    → mograph-task 工程骨架
A2  配图素材采集    → 截图 / 配图 / 红框标注 + 来源登记表 + 素材不足时 Pexels 补主题素材（动画 ≤50%）+ 开头实拍钩子（用户素材优先 → Pexels → 自绘）
A2-2 品牌 logo 采集 → 口播提到品牌名 → 自动取官方 logo 并上屏
A3  字幕校订        → 有 SRT 才做：品牌名 / 专业名词写法逐条问用户
B   切场景表        → build_scenes()，逐句对齐 SRT
C   静帧复核        → 秒级出图，改版式只要几秒
D   重渲全片        → 逐帧渲染 + ffmpeg 管道
E   抽帧终检        → 每个场景抽一帧，逐张读图
F   响度归一        → 两遍法，出发布版
G   交接文档        → 八节接力文档
H   封面换皮        → 固定底图换字换 logo
I   小绿书贴图      → 发布包整理时问一次；要则出 3:4 竖版贴图套装（可选）
```

**外加三样可以直接抄走的东西**：

1. **设计令牌与版式库**（`references/wanfeng-path.md` §4–§5）：配色、字幕条、卡片圆角、胶囊配对铁律、
   `fs` 全屏分层坐标、圆形人头位置半径、步骤条、截图面板与红框规格 —— **每一行都是四轮用户反馈收敛出来的**，不是审美玄学。
2. **29 条硬规则（W1–W29）**：`SKILL.md` 只留 17 条合并速查，完整版（含「违反的后果」）在 `references/wanfeng-path.md` §11，按阶段怎么勾看 `references/stage-checklist.md`。其中 **W24「说什么出什么」是面向任意文稿 / 使用者的通用引擎**（映射表 + 效果基元库 + 指令通道 + 逐句对照表，见 `references/semantic-to-effect.md`）；**W25「宽屏选择」**（排版前一次选定；横屏独立排版和验收，见 `references/aspect-ratio.md`）；**W26「视频内品牌 logo」**（提到才上、三关准确、每片 ≤3 次，见 `references/brand-logo.md`）；**W27「S 倍画布收尾用区域平均」**（禁 PIL LANCZOS，全片快 3 倍）；**W28「字幕校订」**（品牌名写法先列给用户确认，见 `references/subtitle-check.md`）；**W29「Pexels 补素材 / 动画占比 ≤50%」**（素材不足或自绘动画将超 50% 时从 Pexels 找主题相关可商用素材，按成片时长实测占比 ≤50%，见 `references/visual-assets.md` §10）；**W29 延伸「开头实拍钩子」**（开头前几秒优先用用户素材、没有则 Pexels 实拍、再没有回自绘，见 `references/visual-assets.md` §11）；**铁律 ⑰「全片左下角常驻制作提示」**（每条成片全片每帧左下角 `本片由 Skill (晚枫自动剪视频-Pro) 制作`，技能名完整不缩写、上标小括号，见 `references/wanfeng-path.md` §8.5）。22 条踩坑清单逐条附解法
   （基线锚点、胶囊同明度、语速只改一半、`✓` 字形缺失、投影盖字、椅子渗进墙面、宽光带盖正文、翻牌器重影、横版拉伸竖版帧……）。
3. **实证数据底账**：71 号原片的 30 块全表（含时长与 ASR 原文）、发布版保留的 25 句对照、
   删除量构成、阈值检验 —— 规则为什么这么定，写在数据里，不靠「经验」二字糊弄。

---

## 三、它跑起来是什么样子

**成片解剖**（81.3s / 1080×1920@30，真实发布）：

| # | 时间 | 版式 | 内容 |
|---|---|---|---|
| 1 | 0.2–8.4s | `fs` | 开场全屏设计：标签 + 三行标题 + 产品速览卡 + 步骤条，**人脸在左下**，字幕上移 |
| 2 | 8.5–10.9s | `overlay` | ¥0 大字卡 |
| 3 | 10.9–15.3s | `overlay` | 自曝卡「这条视频是它剪的」 |
| … | … | … | … |
| 15 | 75.8–81.3s | `overlay` | 片尾 CTA |

**节奏规律**：开场必 `fs` → 每 2–3 个 `overlay` 插一个 `fs` → 收尾回到 `overlay`。

**封面**：在固定底图上只换字、只换 logo，人像一像素不动；
三闸自检全是像素实测 —— 净空闸（字底到发顶 ≥ 30px）、明度闸（逐通道差 ≤ 6）、字号闸（拉丁号 = int(中文号×0.98/0.95)）。
模板脚本已与真实交付成品做过**逐像素比对，max diff = 0**。

**logo 不用你操心**：本地素材里有合适的就用；**没有合适的，它会自己从网上下载官方 logo**
（矢量优先、自动去白底裁留白、自动登记来源），并按「**在准确的前提下要好看**」的标准挑 ——
是不是这个产品、是不是官方源、是不是同一版本，三关全过才用，好看排在这三关之后。
拿不准就问你，宁可用纯文字提产品名，也不用近似 logo 硬凑。

**画面里的品牌 logo 也一样**：口播里提到 GLM、MiniMax、WorkBuddy 这些品牌名，
它会自动找到官方 logo、下载、去白底裁留白、登记来源，然后挂到那句的画面上（品牌角标 / 品牌卡 / 片尾聚合三档）。
**提到才上、每片最多 3 次**；官方源取不到就退成纯文字品牌名，**不会拿长得像的 logo 硬凑**。

---

## 四、环境要求

| 必需 | 说明 |
|---|---|
| Python | 用 `~/.workbuddy/binaries/python/envs/default/bin/python3`（Pillow 12.x + numpy + cv2 5.0） |
| ffmpeg / ffprobe | 必需 |
| 字体 | 视频使用 **Hiragino Sans GB**（macOS 自带）；封面使用 TencentSans W7 / Arial Bold，可用 `MOGRAPH_FONT_BOLD` / `MOGRAPH_FONT_LATIN` 指定路径；换字体须重验静帧 |
| 磁盘 | ~2 MB（本 skill 全部资产）+ 渲染中间产物 |

**真人剪辑不需要**：Node、npm、Chrome、GPU、付费 API、数字人依赖或密钥。

**仅数字人分支**：Python 3.10+、`requirements-digital.txt` 中的 requests，以及所选后端环境。支持 MiniMax / 软件积分 / 自托管 H3 画面 × MiniMax / 本地 Ming 语音；MiniMax 支持官方/推荐平台路由。模型、密钥、个人媒体不随包，不自动安装依赖。

生成前分别确认费用与素材上传；积分只覆盖画面，MiniMax 配音仍另计费。真实人脸、口型和云端效果待用户实跑验收。

---

## 五、怎么用

**装上以后在对话里说人话就行**。开始做整条视频时，它会先单独问：

> 这次的口播怎么来？
> - **A. 我自己提供口播**：用你录好的视频和原声，后续再确认素材与删减。
> - **B. 用数字人生成口播**：根据文稿生成数字人口播；没稿也可以先协助写稿，费用与上传另行确认。

**选完才继续，没回复不会替你选。** 已明确说「用我录好的视频」或「用数字人生成」时不重复问；同一任务的后续修改沿用选择，只改封面、字幕或局部效果不重走菜单。

例如：

```
「这条口播视频按我们自己的风格剪，走晚枫那条路」
「用 mograph-pro 把这条做成有版式的成片」
「用这份文稿做数字人混剪，演示部分用纯 B-roll」
「做完顺便换张封面，把字改成「免费用 XX」」
「这条原片太啰嗦了，帮我剪一下」
```

**或者直接跑脚本**：

```bash
cd <skill 目录>

# ① 口播稿 + 字幕 → 场景骨架（零依赖、秒出）
python3 scripts/make_scene_plan.py --script 口播稿.md --srt 字幕.srt --stdout

# ② 原始口播 → 干净底片（需 ffmpeg，ASR 可选）
python3 scripts/cut_plan.py --video raw.MOV --out plan.json --report plan.md
python3 scripts/cut_plan.py --video raw.MOV --out plan.json --apply base.mov

# ③ 封面换皮（需托管解释器 + cv2）
cp templates/cover_from_base.example.py <选题>/AI剪辑输出/src/cover.py
# 改 CONFIG 里的【每期必改】项 → 跑 → 出图 → 三闸自检

# ④ 本地没有合适的 logo？自己从网上取（官方源，矢量优先）
python3 scripts/get_logo.py \
  --url "https://<官方直链>.svg" \
  --out "<选题>/AI剪辑输出/assets/logo/<brand>.png" \
  --brand "<产品名>" \
  --manifest "<选题>/mograph-task/assets/asset-manifest.json"
# 把输出的路径填进模板 CONFIG 的 LOGO_PATH 即可

# ⑤ 视频里提到的品牌？扫候选 + 自动取官方 logo（Step A2-2）
python3 scripts/brand_scan.py --script 口播稿.md --out 品牌候选.md
python3 scripts/brand_logo.py \
  --brand "GLM" --site "https://glm.cn" \
  --out "<选题>/mograph-task/assets/logos/GLM.png" \
  --manifest "<选题>/mograph-task/assets/asset-manifest.json"
# 取不到官方源会退成纯文字品牌名，不会拿近似 logo 硬凑

# ⑥ 自绘动画占比检查（W29，纯标准库）
python3 scripts/check_visual_ratio.py --ledger "<选题>/mograph-task/assets/visual-ratio.json"
# 占比 ≤50% 退出 0；>50% 退出 3 并给出至少需要替换多少秒（优先从 Pexels 补主题素材）
```

---

## 日常碎片 vlog：已拆到独立技能

碎片视频 / 照片剪 vlog 走姊妹技能 [晚枫自动剪vlog（`mograph-vlog`）](../mograph-vlog/README.md)，`vlog_scan.py`、`vlog_render.py` 与流程契约都在那边，本 Pro 不再内置这条路径，也不用口播的版式和问答去管 vlog。

## 数字人分支快速入口

```bash
# 初始化到选题目录；Skill 安装目录保持只读
python3 scripts/init_digital_workspace.py --target <选题>/mograph-task/digital-human --video-backend credits
# 标记稿另存，每段以 [[A]] 或 [[BROLL:画面提示]] 开始
python3 scripts/digital_human.py --root <工作区> --script 标记稿.txt --job demo-v1 --stage plan
python3 scripts/digital_human.py --root <工作区> --script 标记稿.txt --job demo-v1 --stage digital --dry-run
```

以上均零生成调用。配音、试听、样段、补齐和回填必须按阶段授权，详见 [数字人混剪流程](references/digital-human.md) 与 [环境及排障](references/digital-setup.md)。

不要用跳过 B 时长的 `talking.mp4` 作底片：`assemble_digital_base.py` 按完整 `a_roll.json` 合成 A/B 与连续旁白。B 背景只是占位，正式 Pillow 渲染必须填好全屏素材或真实自绘 layers；缺素材禁止交付。数字人默认不额外提速，封面仍保留固定人像。

分发包将深目录引擎压为 `engine.tar.gz`，初始化时校验哈希、安全展开到工作区；只补缺失，不覆盖已有稿件、配置与结果。

## 六、九条可以单独跑的能力

不必做整条片，只要其中一件事：

| 单独跑 | 入口 | 依赖 |
|---|---|---|
| **说什么出什么（给任意文稿配效果）** | `references/semantic-to-effect.md` | 只需文稿 / SRT；逐句标锚点 → 查基元库 → 抽参数 → 出逐句对照表。不用懂代码，大白话提效果也行 |
| **画幅/比例设置（竖横版 / 各平台）** | `references/aspect-ratio.md` | 只需定档位；给出画布、安全区、横版重排版骨架，任何成片都先过这一关。默认竖版通发国内，不用选 |
| **语义删减** | `references/cut-feature.md` | 只需 ffmpeg（ASR 可选），不要 Pillow、不要 Node |
| **封面换皮** | `references/wanfeng-cover.md` | 托管解释器 + cv2，秒级出图；logo 本地没有就 `scripts/get_logo.py` 自己上网取 |
| **视频里的品牌 logo** | `references/brand-logo.md` | 只需文稿 / SRT；扫出提到的品牌 → 自动取官方 logo → 上屏；取不准就退纯文字 |
| **场景骨架** | `scripts/make_scene_plan.py` | 纯标准库，秒出，离线可跑 |
| **自绘动画占比检查（W29）** | `scripts/check_visual_ratio.py` + `references/visual-assets.md` §10 | 纯标准库；读 `assets/visual-ratio.json`，按成片时长算自绘动画占比，>50% 退出码 3 并给出需替换秒数；素材不足就从 Pexels 补主题素材 |
| **开头实拍钩子** | `references/visual-assets.md` §11 | 开头前几秒优先用用户素材，没有则 Pexels 实拍（免密钥下载与验收清单都在 §11），再没有回自绘并记 fallback |
| **动画优先两阶段** | `references/animation-first.md` | 成片 + 现成 SRT 即可，无需重新识别；先纯动画 Demo 确认，再叠真人层出成片 |
| **小绿书 / 小红书贴图** | `references/xiaolvshu.md` | 发布包整理时问一次再决定；3:4 竖版 1080×1440，1 张主封面 + 3–4 张内页，模板 `templates/xiaolvshu.example.py` |

---

## 七、常见问题

| 现象 | 原因 | 怎么办 |
|---|---|---|
| `No module named 'PIL'` / `'cv2'` | 用错解释器 | 换 `~/.workbuddy/binaries/python/envs/default/bin/python3`，不是装包 |
| 文字叠在一起了 | `text()` 默认基线锚点，给的 y 是基线不是字顶 | 字顶 ≈ 基线 − 字号×0.86；或显式传 `anchor="lt"` |
| 全片渲完才发现版式不对 | 跳过了静帧 | 回 Step C，改版式只要几秒，别急着重渲全片 |
| 成片播出来是废的 | 渲染被会话回收打断，ffmpeg 没写 moov | 先 `ffprobe` 验时长（W9），报 moov 缺失就删掉重渲 |
| 改语速后音画错位 | 只改了音频没改画面时间轴 | 底片预处理 + `map_t()` 映射，两边都要改（W3） |
| 胶囊看得见框看不见字 | 前景色与底色同明度 | 见 §5.7 四种合法配对，改 pill 前先看 fg 和 bg 是不是同一亮度带 |
| 配图跟口播对不上 | 图上不是那句在讲的东西 | 查 `asset-manifest.json` 的 `shows` / `proves`，写不出 `proves` 的图换掉 |
| 找不到图 | 小众工具没公开截图 | 先按 W29 去 Pexels（https://www.pexels.com/）找主题相关的免费可商用图片 / 视频补上并登记来源，仍不够才退自动效卡 / 自绘示意图；全片自绘动画占比实测 ≤50%，找不到先问你，**绝不拿「看起来相关」的图硬凑** |
| 封面改完字压到头发 | 没跑三闸自检 | 净空闸 ≥ 30px，投影收在发顶之上 |
| 封面 logo 本地没有 / 不合适 | 本地素材里没有那个产品的标识 | 它会自己从官方源下载（`scripts/get_logo.py`）；拿不准准不准就问你，**宁可用纯文字也不用近似 logo** |
| 提到了品牌但画面上没 logo | 品牌名没加引号、扫描扫不出来 | 用 `scripts/brand_scan.py --add "品牌名"` 手工补；或直接说「把 XX 的 logo 放上去」，它会按官网取件 |
| 封面 logo 贴上去有一块白方块 | 白底 logo 没去透明 | 用 `scripts/get_logo.py` 取（自动去白底 + 裁留白）；确实要保留白底就加 `--keep-bg` |
| 换到别的机器就崩 | 字体 / 解释器不对 | 换 Hiragino Sans GB + 托管解释器，重跑静帧 |
| 想发 YouTube / B站横屏 | 正在确认交付画幅 | 说「只做横版」或「竖版再加一份宽屏」即可；横版独立重排，视频与横版封面进入 `发布包/横版视频/`（`aspect-ratio.md` §4.7） |
| 一个视频能不能通发国内所有平台 | 各平台比例看着不一样 | 能。默认通用竖版 9:16 就是最大公约数，安全区按各平台 UI 遮挡**并集**留白，一个文件发抖音/快手/视频号/小红书/B站竖屏都不被挡 |
| 想发公众号图文 / 小红书 | 只有视频和封面，没有图文贴图 | 发布包整理时我会问一次「要不要做一套小绿书贴图」，要则出 3:4 竖版套装（`xiaolvshu.md`）；不要就不做，不会擅自生成 |
| 这次更新了什么 | 版本变了但不知道多了啥 | 看 [CHANGELOG.md](CHANGELOG.md)，逐版本写了新增能力、修好的问题和还没验的部分 |

---

## 八、授权与许可

本 skill **已开源**，采用 **MIT-0**，见 [`LICENSE.md`](LICENSE.md)。

一句话：代码、文档、引擎与配套资产都可以自由使用、修改、商用与再分发，无需署名；
用它产出的视频归你所有。封面底图中晚枫本人形象仅限「固定底图换字换 logo」用途。

---

**说什么出什么（核心引擎）**：`references/semantic-to-effect.md` ·
**画幅/比例设置**：`references/aspect-ratio.md` ·
**主规范**：`references/wanfeng-path.md` ·
**动画优先支线**：`references/animation-first.md` ·
**封面打法**：`references/wanfeng-cover.md` ·
**配图规范**：`references/visual-assets.md` ·
**品牌 logo 规范**：`references/brand-logo.md` ·
**小绿书贴图**：`references/xiaolvshu.md` ·
**删减规则**：`references/cut-rules.md`
