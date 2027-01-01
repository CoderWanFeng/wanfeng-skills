# wanfeng-skills / skills 目录

> 这是一个**可复用的 AI Skill 集合**。每个子目录都是一个独立的 skill，对应一个具体的工作流。
> Skill 之间**正交**：可单独使用，也可按场景串起来。

---

## 📚 开源 Skill 一览（24 个）

| Skill | 用途 | 适用场景 | 触发词举例 | 在线体验 |
|---|---|---|---|---|
| [**aihot-topic-selector**](aihot-topic-selector/)（已归档） | 从 AIHOT 热点数据里每天自动选题 | 自媒体日常选题、内容运营 | 「今天 AI 有什么热点」「按热点选个题」 | — |
| [**hot-topic-radar**](hot-topic-radar/)（已归档） | 7×24h 监控全网热搜，按关键词过滤 + 热度打分 | 自媒体选题雷达、跨平台聚合 | 「监控 XX 话题」「全网热搜」「今天值得跟什么」 | — |
| [**cover-hero**](cover-hero/)（已归档） | 给公众号文章做封面 + 正文配图（HyperFrames 风格） | 公众号配图、长文视觉 | 「做公众号封面」「配张图」「头图」 | [👉 封面侠](https://qclaw.qq.com/as/BQ2Cw50sNfcy) |
| [**wanfeng-writing-partner**](wanfeng-writing-partner/) | 晚枫写作搭子：把 AI 热点 / 产品体验 / 官方资料变成一篇可直接发布的中文长文，9 步走完全流程（选题→起标题→搭结构→配图→素材归档→插引用→发布前检查→本地排版预览一键复制→文章封面写完必问、放文章开头），一篇文章一个子目录、正文配图不需要图床，含 5 风格 × 6 版式代码生图脚本（默认 mograph）、截图脱敏方法、文章自检脚本与 `cover_maker.py` 直绘 2350×1000 文章封面、文末固定署名（本文由晚枫写作搭子写作，标题 / 配图 / 结构 / 排版） | 公众号 / 知乎长文写作、教程评测、配图、本地排版预览与文章封面 | 「写篇文章」「帮我写教程」「这个产品写个评测」「起个标题」「配图怎么做」「新建文章目录」「排版预览」「复制到公众号」「生成文章封面」 | — |
| [**mp-saver**](mp-saver/)（已归档） | 不登录保存公众号文章为单文件 MHTML（HTML + base64 内嵌图片，离线可看）。v2.0 起零依赖（只用 Python 标准库 urllib） | 公众号文章收藏、批量存档、喂 LLM | 「保存公众号文章」「下载公众号文章」「不登录存公众号」 | — |
| [**doc-speedreader**](doc-speedreader/) | 把 PDF、Word、PPT、Excel、图片、音频等文档转成 Markdown，并生成摘要或完整副本 | 文档速读、资料整理、喂 LLM | 「速读这份 PDF」「转成 Markdown」「给我摘要」 | [👉 SkillHub](https://skillhub.cn/skills/user_bf8c5b73/wanfeng-doc-speedreader) |
| [**knowledge-short-video**](knowledge-short-video/)（已归档） | 知识类短视频全流程（口播稿 → 视觉 → 动画 → TTS → 渲染） | 短视频制作、知识科普 | 「做条知识视频」「短视频口播稿」 | — |
| [**personal-website-builder**](personal-website-builder/) | 对话式引导创建个人网站（博客/知识库/作品集/简历） | 个人建站、博客搭建 | 「我想做个博客」「搭个个人网站」「建个简历站」 | [👉 SkillHub](https://skillhub.cn/skills/user_bf8c5b73/wanfeng-personal-website-builder) |
| [**opensource-housekeeper**](opensource-housekeeper/) | 晚枫开源管家：给零基础小白做开源项目陪跑——找到项目 → 讲清它是干嘛的 → 拉下来跑起来 → 读懂它 → 改一处、用出效果；也能反向发布项目、生成项目文档 | 开源小白、学用开源项目、跨平台发布 | 「我想学 XX 怎么用」「这项目干嘛」「帮我推到 GitHub」「拉一下 llama.cpp 跑起来」 | [👉 SkillHub](https://skillhub.cn/skills/user_bf8c5b73/wanfeng-opensource-housekeeper) |
| [**repowiki-generator**](repowiki-generator/) | 为任意项目生成结构化 Wiki，帮助用户和 Agent 快速理解项目 | 项目文档、知识库、代码导览 | 「给这个项目生成 Wiki」「帮我整理项目文档」 | [👉 SkillHub](https://skillhub.cn/skills/user_bf8c5b73/wanfeng-repowiki-generator) |
| [**free-ai-models**](free-ai-models/) | 搜罗全网可以免费使用的大模型（直接用 / 软件内置 / 平台免费额度） | 找免费 GPT/Claude/Gemini、找软件里能白嫖的模型、找永久免费 API | 「免费大模型」「GPT 免费吗」「Cursor 里哪个免费」「API 免费额度」 | — |
| [**workbuddy-daily-credits**](workbuddy-daily-credits/)（已归档） | WorkBuddy 成长中心每日积分领取、猫猫旅行和盲盒操作 | WorkBuddy 日常任务、积分管理 | 「领取每日积分」「帮我签到」「开盲盒」 | — |
| [**wanfeng-digital-human**](wanfeng-digital-human/) | 数字人视频，**两条路线任选**：路线一用软件自带积分生成 4–10 秒零成本短片（不填密钥、不绑支付、素材随手给都能玩）；路线二生成长视频，画面后端可选 MiniMax H3 或千问AI平台 HappyWan（可出 4K/HDR），文稿或你自己的录音都能驱动口型，画质档位任选、按秒计费、**素材先体检再开工** | 数字人口播、不露脸出镜、照片说话、先花零成本试效果、要做长的数字人视频、用我自己的录音、用最好的画质、用千问 / HappyWan 出 4K | 「做个数字人视频」「让我的照片说话」「AI 替我说话」「做一条十秒口播」「用积分做数字人」「生成长一点的数字人视频」「我有录音，用它驱动数字人」「用最好的画质生成数字人」「用千问生成数字人」「用 HappyWan 出数字人」 | — |
| [**wanfeng-digital-human-pro**](wanfeng-digital-human-pro/) | **⚠️ 已停止更新（归档维护，末版 v4.1.0）**，日常做数字人都用 [wanfeng-digital-human](wanfeng-digital-human/)（短片 / 长片 / 4K·HDR 都覆盖）。开源、不单独售卖：一次对接八家平台（可灵 / Vidu / HeyGen / D-ID / 百炼万相 / 火山 / MiniMax / ComfyUI 自托管），本地先体检素材与报价，再调官方 API 直接出片；只有普通版没接的平台才需要它 | 要普通版没接的平台（可灵 / Vidu / HeyGen / D-ID / 百炼万相 / 火山 / ComfyUI）、跨平台比价、历史项目归档维护 | 「用可灵生成数字人」「用 Vidu 出数字人」「数字人平台对比」 | — |
| [**mograph**](mograph/)（已归档） | 晚枫自动剪视频开源基础版：通用路径按内容生成口播包装；现有晚枫专用路径和封面示例继续作为基础体验保留。需要完整维护版、配套资产、持续更新与交付支持时，选择文末的旗舰开源版 mograph-pro | 口播视频包装、出镜科普、lower-third 数据卡、体验晚枫固定调性 | 「自动剪辑」「口播加动画」「给视频贴片」「上下左右弹卡」「加数据卡」「晚枫专用」 | [👉 SkillHub](https://skillhub.cn/skills/user_bf8c5b73/wanfeng-mograph) |
| [**mograph-vlog**](mograph-vlog/) | 晚枫自动剪vlog：**素材先行的日常碎片 vlog 线**。只给一个装随手拍视频 / 照片的目录，AI 真看镜头（扫描时长 / 旋转 / 音轨 + 抽帧接触表）→ 选叙事形式 → 写第一人称旁白 → 排转场与丰富动效 → 先出几秒样片再出成片。**不要求口播视频、稿子、字幕、数字人或固定封面**；旁白不逐条念画面花字；可用本人既有克隆音色（加速只做一次并按实测时长回填）；画幅按发布平台单独排（视频号 9:16） | 出差 / 旅行 / 活动记录、日常随手拍、照片视频混剪、只想发视频号竖版 | 「把这些随手拍剪成vlog」「没有稿子只有视频和照片」「你先选形式，动画丰富一点」「先出5秒看转场」「用我的克隆声音配音」「只要竖版」 | — |
| [**ai-style-video**](ai-style-video/) | **一句话生成 AI 视频，分两类片子**：**分类 1（默认）竖版 MG 短视频**——任意素材（描述/文档/截图/数据）→ 24–25s / 9 场景，**开场四问**：选风格（A–H + I 自定义）→ 选画幅（9:16 / 2:3 / 4:5 / 1:1 / 16:9 / 4:3，与风格互相独立）→ 选配音（S 静音 / V1 系统电子音 / V2 本地模型克隆音色）→ 交素材。**分类 2 横版长视频**——已有的口播/录屏 + 字幕 → 3–15 分钟 16:9 无人出镜长片（画面全自绘、只借原声），**开场三问**：平台与时长 → 声音与字幕 → 封面。自带文字重叠检测、缺素材占位、跨平台字体解析、画幅适配层、节拍闸、ffmpeg 混流 | 不出镜的 MG 短视频、产品/功能/事件/教程解读、要横版（B站/YouTube）也要竖版（抖音/小红书）、想克隆自己音色配音、已有录屏想做成几分钟的长片 | 「做条不出镜的 MG 视频」「选个风格重做这条」「这条改横屏」「用我的声音念这段」「素材要哪些」「证据图发虚」「我这条口播剪成几分钟的长片」「我不出镜，只借声音」 | [👉 SkillHub](https://skillhub.cn/skills/user_bf8c5b73/wanfeng-ai-style-video) |
| [**wanfeng-ai-model**](wanfeng-ai-model/) | 晚枫模特换装：模特图 + 服装图 → 分步确认参数，自动换装、生成卡点音乐、合成 9:16 短片并逐帧质检 | AI 试衣、模特走秀、一套模特 × N 套服装批量生产 | 「晚枫模特换装」「AI 模特」「试衣视频」「换装视频」「服装上身」「模特走秀」 | — |
| [**wanfeng-hit-ops**](wanfeng-hit-ops/) | 晚枫爆款数据分析：多平台账号后台数据的采集→归类→解析→爆款归因→月度报告闭环。**不看播放量看每千播放涨粉与收藏**，自动分派新下载的文件、算出内容转化效率、识别真爆款与伪爆款、产出带数据范围声明与反例的月度运营报告 | 账号后台数据分析、爆款选题规律、运营复盘、涨粉效率排查、选题实验设计 | 「分析账号数据」「什么选题最涨粉」「播放涨了涨粉跌了」「做个月度运营报告」「下期做什么选题」 | — |
| [**wanfeng-ai-sales-video**](wanfeng-ai-sales-video/) | 晚枫 AI 带货视频：给商品链接 / 商品图 / 一段卖点文字 → 9:16 竖屏 24.6 秒、9 场景的**不出镜带货片**（商品图 + MG 动画卡 + 逐句配音），全程本地零付费。自带带货专用渲染器（数据驱动 9 场景）与逐句对齐配音脚本；含商品信息卡（唯一事实源）、带货五段式口播稿公式、广告法合规闸与封面发布包；渲染底层复用 ai-style-video，不重造轮子。不接药品 / 医疗器械 / 保健食品 / 医美 / 金融 / 法律类目，不虚构价格、优惠、销量与评价 | 商品带货短视频、电商种草、新品宣发、不出镜做卖货片 | 「带货视频」「商品视频」「种草视频」「做个卖货的片」「把商品做成视频」 | — |
| [**wanfeng-free-ai-selector**](wanfeng-free-ai-selector/) | 晚枫免费 AI 选择器：**两问正交**——第一问想免费用 AI 做什么（做视频 / 写代码 / 写文档 PPT / 做图片 / 做办公 / 随便看看），第二问打算怎么用（免费 AI 工具 / 免费 Token·API / 本地开源模型 / 不限方式）；答完直接给 2–3 个能上手的推荐，附实测教程、保质期判断与踩坑提醒（过期或复核超 30 天的活动不出卡，未确认资格只列条件备选）。只推实测过或自有导航站收过的，未实测必标注；不打分、不排名、不卖课、不写死会过期的额度 | 找免费 AI 工具、按用途选工具、免费 Token 选型、本地开源模型选型 | 「推荐免费 AI」「有没有免费的 XX」「做视频用哪个 AI」「帮我挑个 AI」 | [👉 SkillHub](https://skillhub.cn/skills/user_bf8c5b73/wanfeng-free-ai-selector) |
| [**wanfeng-ai-image-post**](wanfeng-ai-image-post/) | 晚枫AI贴图：一张官方截图 → 公众号小绿书（图片消息）五件套（期次 README / 1080×1440 深墨绿封面 / 纯文本发布文案 / 原图字节原样归档 / 可重跑 Pillow 脚本）。标题 ≤20 字且 ≠ 封面大字，文案分栏目口径（01/02 固定骨架＋相关阅读块），治理四处登记＋两根 QC 校验；只制作不发布 | 制作小绿书贴图、封面改字、官方截图归档与事实核验 | 「制作小绿书」「晚枫AI贴图」「做公众号图片消息」「封面改字」 | — |
| [**wanfeng-ai-speed**](wanfeng-ai-speed/) | 晚枫AI加速器：排查并解决 AI 客户端变慢、卡顿、吃内存、占磁盘（不限某一家，macOS / Linux / Windows 三平台通用）。自动发现本机已装 AI 客户端，按系统 / 索引 / 数据 / 日志 / 会话五层取证；先只读体检拿硬指标，再按性价比给动作，最后分级清理——默认预演、删除前过白名单，数据库 / 技能 / 项目 / 会话历史 / 密钥一律不碰 | AI 客户端变慢卡顿排查、清理缓存、内存与磁盘占用治理 | 「电脑越来越卡」「AI 工具好慢」「XX 占了我好多空间」「清理缓存」 | — |

---

## 旗舰完整版（已开源）

**mograph-pro**：真人口播 / 文稿生成数字人混剪的完整维护版，提供成片、封面、配套资产、持续更新和交付支持。源码、文档、引擎与配套资产全部开源（MIT-0），可直接从 [`mograph-pro/`](mograph-pro/) 安装或自行打包。

免费 `mograph` 的现有通用路径、晚枫专用路径与封面示例保持不变；Pro 转为 MIT-0 开源不追溯改变这些公开内容原有的授权。

---

## 🗂️ 按场景分类

### 🔍 内容创作 / 自媒体

```
每日选题 → 写长文 → 配图 → 发布
  ↓         ↓        ↓      ↓
hot-topic-radar /  wanfeng-writing-  cover-hero  公众号
aihot-topic-selector  partner
```

```
要保存别人写的公众号文章（不登录）？
  ↓
mp-saver
```

- **[aihot-topic-selector](aihot-topic-selector/)（已归档）** — AI 领域专属：每天从 AIHOT 拉热点，按 2 问选 1 条，建 task 目录
- **[hot-topic-radar](hot-topic-radar/)（已归档）** — 全网通用：自定义关键词 + 多平台 + 记忆去重，适合任何垂直领域
- **[cover-hero](cover-hero/)（已归档）** — 配图：6 套模板 + 严格视觉 DNA + Puppeteer 渲染
- **[wanfeng-writing-partner](wanfeng-writing-partner/)** — 长文写作搭子：从选题到成稿 9 步全流程，一篇文章一个子目录、正文配图不需要图床；含 5 风格 × 6 版式代码生图（默认 mograph）、截图脱敏、格式自检、本地排版预览一键复制到公众号，第 9 步写完必问的文章封面（`cover_maker.py` 直绘 2350×1000，放到文章开头，有图床用直链、没有用本地；不携带任何人的图床信息）；文末固定署名「本文由晚枫写作搭子写作，标题、配图、结构、排版均由它完成。」
- **[mp-saver](mp-saver/)（已归档）** — 公众号文章保存器：v2.0 纯 HTTP 版 → MHTML 单文件，不登录、双击可看；v2.0 起只需 Python 标准库
- **[knowledge-short-video](knowledge-short-video/)（已归档）** — 短视频：覆盖 20+ 步骤，从口播稿到渲染产物
- **[wanfeng-digital-human](wanfeng-digital-human/)** — 数字人，两条路线：零成本短片（4–10 秒，只扣软件积分）或长视频（画面后端可选 MiniMax H3 / 千问AI平台 HappyWan，可出 4K/HDR；文稿 / 自带录音驱动口型，画质档位任选，素材先体检）
- **[wanfeng-digital-human-pro](wanfeng-digital-human-pro/)** — **已停止更新（归档维护，末版 v4.1.0）**：开源数字人 Pro，一次对接八家平台（可灵 / Vidu / HeyGen / D-ID / 百炼万相 / 火山 / MiniMax / ComfyUI 自托管）直接出片，本地先体检素材与报价；不单独售卖，第三方生成费用另计。日常做数字人都用 `wanfeng-digital-human`，只有它没接的平台才用这个
- **[mograph](mograph/)（已归档）** — 晚枫自动剪视频开源基础版：真人已出镜的视频 + 口播稿 → 按讲话内容在四周弹卡，保留现有晚枫路径与封面示例
- **[mograph-vlog](mograph-vlog/)** — 晚枫自动剪vlog：随手拍的视频 / 照片目录 → AI 看素材选形式、写第一人称旁白、排转场与动效，先出几秒样片；不需要口播或稿子
- **[ai-style-video](ai-style-video/)** — 晚枫AI动画，不出镜的两类片子：**分类 1** 竖版 MG 短片（任何选题 → 选风格 8 种 + 自定义 → 选画幅 6 种，竖屏到横屏都行 → 选配音 → 按清单交素材 → 样片）；**分类 2** 横版长视频（已有口播/录屏 + 字幕 → 定平台与时长 → 定声音与字幕 → 选封面套数 → 3–15 分钟 16:9 全自绘长片，过节拍闸验收）
- **[wanfeng-ai-model](wanfeng-ai-model/)** — 晚枫模特换装：分步确认素材与出片参数，自动完成换装、卡点音乐、短片合成和逐帧质检；生成前确认积分
- **[wanfeng-hit-ops](wanfeng-hit-ops/)** — 晚枫爆款数据分析：账号后台数据 → 爆款归因 → 月度报告 → 下期选题实验。**不看播放量看每千播放涨粉**；自动归类新下载的文件、识别真爆款与伪爆款、每节强制写反例
- **[wanfeng-ai-sales-video](wanfeng-ai-sales-video/)** — 晚枫 AI 带货视频：商品链接 / 商品图 / 卖点文字 → 9:16 竖屏 24.6 秒不出镜带货片。自带带货专用渲染器（读商品卡 + 口播稿 + 3 张固定名素材出 9 场景）与逐句对齐配音脚本；商品信息卡是唯一事实源（价格、优惠、销量没有来源就不念），带货五段式口播稿推荐 ≤80 字（硬上限 125）、一句对一场，广告法合规闸不过就停；渲染底层复用 ai-style-video
- **[wanfeng-free-ai-selector](wanfeng-free-ai-selector/)** — 晚枫免费 AI 选择器：先选「想做什么」（做视频 / 写代码 / 写文档 / 做图 / 办公），再选「怎么用」（免费工具 / 免费 Token / 本地开源 / 不限方式），直接给 2–3 个能上手的推荐；过期或复核超 30 天的活动不出卡，未确认资格只列条件备选；不打分、不排名，未实测的会明说。分工上它负责「按用途挑」，查具体额度与时效交给 [free-ai-models](free-ai-models/)
- **[wanfeng-ai-image-post](wanfeng-ai-image-post/)** — 晚枫AI贴图：一张官方截图 → 小绿书五件套（深墨绿终端风封面 1080×1440，整张入画 / 原图不改 / 标题 ≤20 字且 ≠ 封面大字）；文案分栏目口径（01/02 固定骨架＋相关阅读块，05/06/07 各有差异），治理四处登记＋两根 QC 脚本（`--root` 参数化）；只制作不发布，发布交给 baoyu-post-to-wechat

### 🌐 个人项目 / 建站

- **[personal-website-builder](personal-website-builder/)** — 对话式建站：5 种类型（博客/知识库/AI 导航/作品集/简历）

### 🚀 开源协作

- **[opensource-housekeeper](opensource-housekeeper/)** — 晚枫开源管家：主打「学用开源项目」（找到 → 讲清 → 跑通 → 读懂 → 改一处用出效果）；**v2.1.0 起每次打开先问「今天想找哪方面的 AI 项目？」，选完方向自动跑遍国内外所有主流开源平台找项目**，也能反向发布项目、生成项目文档

---

## 🎯 如何选用 skill？

| 你想做的事 | 用这个 skill |
|---|---|
| 我要做自媒体，从哪开始找选题？ | [hot-topic-radar](hot-topic-radar/)（已归档） |
| AI 领域怎么选今天的话题？ | [aihot-topic-selector](aihot-topic-selector/)（已归档） |
| 文章写完了，给它配个封面 | [cover-hero](cover-hero/)（已归档） |
| 我有个 AI 热点 / 产品，想写成一篇公众号长文 | [wanfeng-writing-partner](wanfeng-writing-partner/) |
| 长文要配图 / 截图脱敏 / 素材归档 / 本地排版预览 / 发布前查格式 / 文章封面 | [wanfeng-writing-partner](wanfeng-writing-partner/) |
| 我想做短视频，怎么起步？ | [knowledge-short-video](knowledge-short-video/)（已归档） |
| 我想零成本试一条会说话的数字人短片 | [wanfeng-digital-human](wanfeng-digital-human/) |
| 我要一条长一点的数字人视频，或者用我自己的录音驱动口型 | [wanfeng-digital-human](wanfeng-digital-human/) |
| 我要用最好的画质生成数字人，能接受多花点钱 | [wanfeng-digital-human](wanfeng-digital-human/) |
| 想用千问AI平台 HappyWan 出数字人，要 4K / HDR | [wanfeng-digital-human](wanfeng-digital-human/) |
| 我要在可灵 / Vidu / HeyGen / 百炼 / 火山这些平台上生成数字人 | [wanfeng-digital-human-pro](wanfeng-digital-human-pro/) |
| 我想比较不同数字人平台的价格与限制 | [wanfeng-digital-human-pro](wanfeng-digital-human-pro/) |
| 我想搭个博客 / 个人站 | [personal-website-builder](personal-website-builder/) |
| 我想把代码推到 GitHub | [opensource-housekeeper](opensource-housekeeper/) |
| 我想学一个开源项目、把它真正用起来 | [opensource-housekeeper](opensource-housekeeper/) |
| 今天想找点 AI 项目看看（不知道具体名字） | [opensource-housekeeper](opensource-housekeeper/) |
| 我想把公众号文章存本地（不登录） | [mp-saver](mp-saver/)（已归档） |
| 哪个大模型能白嫖？Cursor 里哪个能白嫖？哪个 API 有免费额度？ | [free-ai-models](free-ai-models/) |
| 我想按用途让人帮我挑一个免费 AI，不想看长名单 | [wanfeng-free-ai-selector](wanfeng-free-ai-selector/) |
| 视频已经拍好了，只想在讲话时旁边弹出数据卡 / 图表 | [mograph](mograph/)（已归档） |
| 要一条自己账号固定调性的成片，还要封面换皮 | [mograph-pro（旗舰开源版）](mograph-pro/) |
| 只有一堆随手拍的视频和照片，没录口播也没写稿，想剪成 vlog | [mograph-vlog（晚枫自动剪vlog）](mograph-vlog/) |
| 手上有一堆资料（官网/公告/数据），想快速出条短视频（竖屏横屏都行），人不出镜 | [ai-style-video](ai-style-video/) 分类 1 |
| 我有录好的口播 / 录屏和字幕，想做成几分钟的横版长片，画面自己画 | [ai-style-video](ai-style-video/) 分类 2 |
| 我想让 AI 模特穿上我的服装走秀，并批量做多套 | [wanfeng-ai-model](wanfeng-ai-model/) |
| 我下载了各平台后台数据，想知道什么选题最涨粉 | [wanfeng-hit-ops](wanfeng-hit-ops/) |
| 我要出一份月度运营复盘，还要下期选题实验方案 | [wanfeng-hit-ops](wanfeng-hit-ops/) |
| 我的内容播放很高但涨粉很少，问题在哪 | [wanfeng-hit-ops](wanfeng-hit-ops/) |
| 新下载的后台文件不知道放哪、怎么整理 | [wanfeng-hit-ops](wanfeng-hit-ops/) |
| 我要把一个商品做成短视频发出去，人不出镜、也不想花钱 | [wanfeng-ai-sales-video](wanfeng-ai-sales-video/) |
| 我只有商品链接 / 几张商品图 / 一段卖点，能不能直接出片 | [wanfeng-ai-sales-video](wanfeng-ai-sales-video/) |
| 我有一张官方截图，想做公众号小绿书贴图 | [wanfeng-ai-image-post](wanfeng-ai-image-post/) |

---

## 🏗️ 通用 skill 结构

每个 skill 目录都遵循相同结构：

```
skills/<skill-name>/
├── SKILL.md              # ⭐ 必读：skill 主定义（对话流程）
├── reference/            # 详细文档（命令速查、模板、配置说明）
├── scripts/              # 可执行脚本（Python/Shell）
├── templates/            # 模板文件（HTML/Markdown 等）
├── assets/               # 静态资源（图片、配置示例）
├── README.md             # 部分 skill 附带需求/设计笔记
└── progress.md / config  # 部分 skill 附带的进度/配置
```

**SKILL.md 是核心**——AI 通过读它的 frontmatter 决定何时触发，读正文决定怎么做。其他目录是参考资料和工具。

---

## 🔗 Skill 之间的衔接（推荐链路）

### 链路 1 · 自媒体内容生产全流程

```
[hot-topic-radar] 选题
    ↓
[人工写作]
    ↓
[cover-hero] 配图
    ↓
[发布]
```

### 链路 2 · 短视频生产全流程

```
[aihot-topic-selector 或 hot-topic-radar] 选题
    ↓
[knowledge-short-video] 写口播稿 + 渲染
    ↓
[发布]
```

不出镜的版本（MG 样片，可选本地配音 / 音色克隆）：

```
[aihot-topic-selector 或 hot-topic-radar] 选题
    ↓
[ai-style-video] 选风格 → 选画幅（6 种） → 选配音（S 静音 / V1 电子音 / V2 克隆音色） → 按清单交素材 → 渲染 MG + 混音
    ↓
[wanfeng-digital-human] 需要真人出镜时再叠数字人
```

已有口播 / 录屏的横版长片（只借原声，画面全自绘）：

```
[已有口播 / 录屏 + SRT]
    ↓
[ai-style-video 分类 2] 定平台与时长 → 定声音与字幕（删减须单独授权） → 选封面套数 → 判素材能不能用 → SRT 当时钟逐句卡点 → 渲染 → 节拍闸（最长静止 ≤1.5s） → 原声搬运 → 封面 → 发布包
```

### 链路 3 · 个人项目上 GitHub

```
[personal-website-builder] 建站
    ↓
[opensource-housekeeper] 推到 GitHub/AtomGit/Gitee
```

### 链路 4 · 学用开源项目（主打）

```
[opensource-housekeeper] 找到项目 → 用人话讲清它是干嘛的
    ↓
拉取 + 装依赖 + 跑起来
    ↓
读懂结构 → 改一处 → 用自己的东西跑出效果
```

### 链路 5 · 公众号文章存档 + 转 Markdown

```
[mp-saver] 把 mp.weixin.qq.com/s/... 保存为 MHTML 单文件
    ↓
[doc-speedreader] 把 .mhtml 转成 .md
    ↓
[喂给 LLM / 笔记软件 / RAG]
```

### 链路 6 · 真人口播视频的动效包装

```
[knowledge-short-video] 出口播稿（或自己写的稿）
    ↓  稿子 + 已拍好的出镜视频（可选 .srt / 词级时间戳）
[mograph] 出 overlay-spec.json → 联网检索动效实现 → 渲染弹卡成片
    ↓
[cover-hero] 同账号视觉令牌出封面
```

### 链路 7 · 数据驱动的选题闭环

```
[wanfeng-hit-ops] 账号后台数据 → 爆款归因 → 月度报告 → 下期选题实验
    ↓ 结论回流
[hot-topic-radar] / [aihot-topic-selector]  按结论去选题
    ↓
[wanfeng-writing-partner]  公众号长文
    ↓
[cover-hero]  配图
```

---

## ⚙️ 共同设计原则

所有 skill 都遵守以下原则（如果用户友好度比「正确」更重要）：

1. **纯对话式**：不弹窗、不做表单，所有选项通过对话询问
2. **一问一答**：每轮只问 1 个关键问题
3. **默认推荐**：对每个问题给出 ⭐ 推荐选项
4. **人话解释**：技术命令先用人话讲一遍再执行
5. **失败兜底**：每个失败处理都按「原文 + 人话 + 根因 + 3 步 + 兜底」5 段式
6. **零假设**：不假设用户已有任何前置条件（账号/凭证/技能）
7. **不强推**：用户放弃就放弃，不逼

---

## 📦 版本与状态

| Skill | 状态 | 最近更新 |
|---|---|---|
| aihot-topic-selector | ✅ 稳定 | 2026-07 |
| hot-topic-radar | ✅ 稳定 | 2026-07 |
| cover-hero | ✅ 稳定 | 2026-07 |
| mp-saver | ✅ v2.0 稳定（纯 HTTP 零依赖） | 2026-08-13 |
| knowledge-short-video | ✅ v2.2 稳定 | 2026-07 |
| personal-website-builder | ✅ v2.3 稳定（对话式建站，6 种类型；**Step 0 文件完整性自检与还原** —— 针对安装平台过滤 `.gitignore` 隐藏文件、`.template` 后缀文件与 `.vue` 组件文件；新增 `scripts/gen-restricted-files.py` 生成器，把 12 个受限文件的生成规律固化成代码，一键重建 + 三项自检；**新增归档分发** —— 平台限制包内最多一层子目录，`templates/` 转成 `templates-<框架>.tar.gz` 进包，归档内保留完整目录结构与隐藏文件（平台扫不到也就过滤不掉），`init-*.sh` 经 `scripts/resolve-template.sh` 自动解包；已实测装包后 5 种类型建站 + `npm run build` 全部通过；frontmatter 已按 WorkBuddy 开放平台标准补齐：display_name / display_name_en / description_zh / description_en / author / examples） | 2026-11-17 |
| opensource-housekeeper | ✅ v2.1.0（**新增：每次打开必问「今天想找哪方面的 AI 项目？」+ 选完方向自动跑遍国内外所有主流开源平台找项目** —— Step 00 开场提问 / 主线 1A / Step A0 全平台检索 / 新增 `references/platform-coverage.md` 全平台清单含实测可达性；发布仍主推三家，「找」与「发」分离；frontmatter 已按 WorkBuddy 开放平台标准补齐：display_name / display_name_en / description_zh / description_en / version / author / examples） | 2026-11-25 |
| doc-speedreader（晚枫速读侠） | ✅ v1.0.0 已上架（frontmatter 已按 WorkBuddy 开放平台标准补齐：display_name / display_name_en / description_zh / description_en / author / examples；reference/ 已改名 references/） | 2026-11-17 |
| repowiki-generator（晚枫知识库） | ✅ v1.0.0 可用（frontmatter 已按 WorkBuddy 开放平台标准补齐：display_name / display_name_en / description_zh / description_en / author / examples） | 2026-11-17 |
| free-ai-models | ✅ v1 稳定 | 2026-07-12 |
| wanfeng-digital-human（晚枫数字人） | ✅ v2.3.0 路线二新增第二个视频后端 HappyWan（千问AI平台）：`--video-backend happywan` 切换，流程与 MiniMax H3 完全一致（切段 → 逐段生成 → 贴回原音轨 → 拼接），声音合成仍走 MiniMax / 本机；两个模型档位——`happywan` 标准档 ★推荐（480P / 720P / 1080P，0.30 / 0.60 / 1.20 元/秒，输入输出同价）与 `happywan-prime` 优速档（多出 4K / 4K-HDR，0.45–3.80 元/秒），价格为华北 2（北京）地域价；Key 用 `DASHSCOPE_API_KEY`（`DH_HAPPYWAN_REGION` 默认 cn-beijing，Key 与地域须同地域）；新增 HappyWan 素材体检（图片 ≤8000 px / ≤30MB、宽高比 ≤8:1、参考视频 2–45 秒 / ≤200MB、参考音频 ≤15MB、格式与编解码白名单）与 2–45 秒单段区间；新增 `client/happywan.py`、`pipeline/happywan_line.py`、`references/happywan.md` 与 `pricing.HAPPYWAN_TIERS` / `HAPPYWAN_MODEL_INFO`；`build_digital.py` 默认仍为 MiniMax H3。此前：v2.2.0 档位与素材双加固、路线二素材先体检、声音后端二选一（minimax / local），并首次打成可上架 zip（`engine/` 走归档分发 `engine.tar.gz`） | 2026-12-20 |
| wanfeng-digital-human-pro（晚枫数字人-Pro） | ⚠️ **v4.1.0 末版归档，不再更新**：八平台多平台适配（可灵 / Vidu / HeyGen / D-ID / 百炼万相 / 火山 / MiniMax / ComfyUI 自托管）直调官方 API 出片，本地先体检素材与报价；能力仍可用，但不迭代代码、文档与平台接口。README / SKILL.md 写明日常做数字人优先用 `wanfeng-digital-human`（短片、长片、4K/HDR 都已覆盖），只有普通版没接的平台才用它。v4.0.0 改为多平台接口直调出片；v3.0.0 曾收窄为施工图生成器 | 2026-12-20 |
| mograph（晚枫自动剪视频） | ✅ v1.3.3 **纯体验版（免费）**：新增**第一步「素材来源与口播稿」**（原 Step 0 的 7 开关顺延为 Step 0.1）——运行时第一件事只问素材来源，A. 我有口播视频 / B. 我没有或不懂什么是口播视频；选 B 或用户没稿时**直接调用内置默认口播稿** `templates/default-script.md`（8 句约 40 秒：「大家好我是程序员晚枫」+ 自我介绍 + 说明这是普通版效果 + 引导去 WorkBuddy 搜「晚枫自动剪视频-Pro」），**不重新生成、不改写、不联网找稿**；该稿同时是演示稿（留「8 张卡 / 26% / 对比 / 首先其次最后 / Python」），实测 `make_spec.py` 自动命中 5–7 张卡，覆盖率不足 40% 时按 Step 3 补卡。前置条件与 frontmatter 三描述同步补默认稿说明；诚实边界写死：体验版不生成视频，无源媒体时先出分镜与动效效果（Step 1–4 离线可跑）再请用户给视频/音频。上游沿用 v1.3.2 的「3 条真片对照」开场与 Python zipfile 打包器 | 2026-11-25 |
| mograph-pro（晚枫自动剪视频-Pro） | ✅ **开源版（MIT-0）**：**v1.10.0 开头前几秒先用主题实拍素材钩住观众** —— 开场讲场景 / 动作 / 概念时，优先用**用户提供的素材**（给了对得上的就用用户的）；用户没有就去 Pexels 找语义匹配的实拍视频（全屏铺底 + 慢推 + 压暗托字 + 图外注「实拍示意 · Pexels」）；Pexels 也没有就回自绘并记 fallback；`visual-assets.md` 新增 §11（来源优先级 / 落片方式 / 免密钥下载路线 / 验收清单），`SKILL.md` §五升为 16 条铁律（⑯，W29 延伸），Step A2 / 阶段检查清单 / 动画优先支线阶段② / 交付四句话 / 描述触发词同步，打包器加开头实拍钩子契约守卫（铁律速查 15→16），已重打 `dist/mograph-pro.zip`（50 条目）并重装 `.workbuddy` 校验逐字节一致。此前：v1.9.0 素材不足或动画将超 50% 时从 Pexels 补主题素材 —— 新增 W29：自绘动画按成片时长统计（按画面主体分 `material` / `animation`），占比须 ≤50%；实在没素材或占比将超限时，从 https://www.pexels.com/ 找主题相关的免费可商用图片 / 视频补进原本要自绘动画的场次，按 Pexels License 登记 URL / 作者 / 下载日期，只做氛围 / 空镜 / B-roll 不冒充界面或数据证据；新增纯标准库脚本 `scripts/check_visual_ratio.py` 读 `assets/visual-ratio.json` 实测（≤50% 退出 0，>50% 退出 3 并给出需替换秒数）；进 Step C 前多一道占比闸，`visual-assets.md` 新增 §10；顺带修正 W 规则数量漂移为 W1–W29 / 15 条铁律，打包器加 W29 契约守卫，已重打 `dist/mograph-pro.zip`（50 条目）。此前：v1.8.1 开场先单选口播来源 + B 站横封面双比例 —— 新建整条视频任务第一条回复只问「我自己提供口播 / 用数字人生成口播」（`AskUserQuestion` 单选，问完停下等选择，未回复不默认，仅附文件不算选择；已明确选择不重问，后续只改封面 / 字幕 / 局部效果不重走菜单）；选 B 才问数字人形象 → 生成方式 → 素材类型，选路线不等于授权付费 / 克隆 / 上传；打包器新增主入口首问契约守卫，`--check-only` 全部通过，已重打 `dist/mograph-pro.zip`（49 条目）。新增 B 站横版封面 §6：一张图同时满足 4:3（左对齐 x0..1440，40 期实测）与 16:9（居中 x240..1680），内容收进安全带 x280..1400、单栏纵向排版、禁止双栏铺满 1920，带外只放可裁装饰，自检四件（落位记账 / 装饰层自查 / 两种裁切模拟读图 / 360×203 缩略图读图），新增第 14 条踩坑与铁律 ⑭。此前：v1.8.0 字幕校订（Step A3 + W28）；v1.7.1 交付前隐私闸；v1.7.0 主线瘦身（SKILL.md 517 → 153 行）+ draft / final 两档渲染；v1.6.0 视频内品牌 logo 自动采集（W26）；v1.5.0 日常碎片 vlog 分支移出、独立为 `mograph-vlog`；v1.3.0 起有 W24「说什么出什么」、W25「宽屏可选」、动画优先两阶段支线、Step I 小绿书贴图。**W1–W29 共 29 条硬规则** | 2026-12-21 |
| mograph-vlog（晚枫自动剪vlog） | ✅ v1.0.0 可用（从 mograph-pro 的 daily-vlog 分支独立：`references/vlog-workflow.md` + `vlog_scan.py` / `vlog_render.py`，**39 条测试全绿**——含修掉的 xfade 恒定帧率缺陷，此前该渲染器端到端跑不通）；已写入本会话实测口径：旁白不逐条念花字、贴纸与旁白语义相关、同一句话不重复烧底部字幕、克隆配音只加速一次并按实测时长回填、画幅按平台单独排（视频号 9:16 1080×1920）。真机手机碎片的批量出片仍需抽帧试听；未打包上架 | 2026-11-27 |
| ai-style-video（晚枫AI动画） | ✅ v2.4 稳定（**分两类片子**）：**分类 1 竖版 MG 短视频**（默认）——8 种内置风格 + I 自定义；6 种画幅 9:16/2:3/4:5/1:1/16:9/4:3，与风格互相独立；三档配音方案 S/V1/V2；全程本地零付费；逐字级字幕对齐、横版自动重排不在范围内。**分类 2 横版长视频**（v2.4 新增）——已有的口播/录屏 + SRT → 3–15 分钟 16:9 无人出镜长片，画面全自绘只借原声；新增 `参考/横版长视频.md` 手册（素材判画面 / SRT 当时钟 / 逐句卡点 / 说什么出什么 / 原声搬运 / 封面 / 发布包）与 `横版长视频/` 可运行骨架（`新建横版长视频工程.sh` + `render_longform.py` 的 plan/stills/preview/full/audit + `scenes.example.json`）；硬性规则加三条：节拍闸（最长静止 ≤1.5s、超 3s 静止段 0）、原声不重编码（发布版 `-c:a copy`）、素材判画面（不可用就整段自绘）。frontmatter 已按 WorkBuddy 开放平台标准补齐：display_name / display_name_en / description_zh / description_en / author / examples | 2026-12-03 |
| wanfeng-writing-partner（晚枫写作搭子） | ✅ v1.9.0 可用（**文末固定署名**：用写作搭子写的文章一律在全文最后一行（相关阅读 / 引导图之后）加 `*本文由晚枫写作搭子写作，标题、配图、结构、排版均由它完成。*`；`check_article.py` 新增文末署名检查（缺失判 FAIL，漏词或不在末尾判 WARN）；`SKILL.md` 流程框图 / 第 7 步清单、`references/writing-guide.md` §八 第 10 项、`templates/article-template.md` 与三处 description 同步；已重打 `dist/wanfeng-writing-partner.zip`。此前：v1.8.0 第 9 步 · 文章封面：写完必问要不要生成公众号封面，同意才动手；新增 `scripts/cover_maker.py` 读 `cover.json` 直绘 2350×1000 深墨绿主封面（2 倍超采样后 LANCZOS 缩回，主文件 quality=94、归档副本 quality=93，Pillow 画字贴图，spec 校验失败输出 JSON errors 并 exit 1），新增 `references/cover-workflow.md` 固化版面 / 配色 / 文案硬规则 / 自检清单；定稿后写文章开头两处（frontmatter `cover:` + 正文第一行 `![文章封面](同一地址)`），本机已有图床则上传校验直链、没有则用本地 `素材/<YYMMDD>-<主题>-cover.jpg`；此前：v1.6.0 起 8 步全流程——一篇文章一个子目录、正文配图免图床、本地排版预览一键复制到公众号；v1.7.0 `illustrate.py` 严格校验 spec、`init_article_dir.py` 复制完整模板、`check_article.py` 加强 cover 校验，统一为 5 风格 × 6 版式（默认 mograph）；已重打 `dist/wanfeng-writing-partner.zip`） | 2026-12-31 |
| wanfeng-ai-model（晚枫模特换装） | ✅ v1.1.0 可用（全自动 A1–A5：素材归位 / 代生成 → 自动换装 → 卡点音乐 → 合成短片 → 质检发布；开源） | 2026-11-23 |
| wanfeng-hit-ops（晚枫爆款数据分析） | ✅ v1.3.0 可用（四步流水线：归类 → 解析 → 爆款归因 → 月度报告；**核心口径是每千播放涨粉/收藏而非播放量**；v1.3.0 起计算层落地，自动产出结论摘要/分析判断/结构拆解/反例/效率榜，带小基数陷阱与过度表现检验两道防误判机制；references 三份：数据流水线 / 爆款方法论 / 报告规范） | 2026-11-28 |
| wanfeng-ai-sales-video（晚枫 AI 带货视频） | ✅ v1.1.0 可用（**修复 v1.0.0 买家卡死问题**：新增带货专用数据驱动渲染器 `templates/build_sales_bright.py`——替换 ai-style-video 写死的知识类示例渲染器，自动读商品信息卡 + 口播稿 + 3 张固定名素材（主图/细节图/场景图）排 9 场景，场景时长按字数占比分配到 24.6s；新增 `scripts/tts_voice.py` 逐句对齐配音（按场景起点拼接 24.60s 音轨，超窗自动提速并警告）；修正混流命令（`../../口播全轨.m4a` → 工程根、`MG-样片*.mp4` 通配冲突 → 精确文件名、产物名 `MG-样片-无声.mp4`/`检查图-带货.png`）；字数口径按实测改为推荐 ≤80 字 / 单句 ≤12 字（硬上限 125 / 16）；`scripts/check_sales.py` 对齐 24.6s 并新增自然语速 WARN；不接药品 / 医疗器械 / 保健食品 / 医美 / 金融 / 法律类目；已打成可上架 zip：`dist/wanfeng-ai-sales-video.zip`） | 2026-12-16 |
| wanfeng-free-ai-selector（晚枫免费 AI 选择器） | ✅ v1.3.0 可用（**近期免费 AI 更新**：客户端与 API 分流、资格条件备选（Qoder 开源申请 / 付费订阅限免 / 美国绑卡试用未确认前只列条件备选，须用户明确符合才加 `--eligible 开源资格` / `--eligible Qoder付费` / `--eligible 美国试用`）、当天截止过滤与 30 天复核闸（已过截止或复核缺失 / 超 30 天不出卡）、保留 1 个近 30 天更新推荐位；更新 Qoder / OpenCode / WorkBuddy Code / Grok Bot / 七牛，排除旧限免；新增回归测试 `scripts/check_picker.py`（11 条用例：日期 / 资格 / 24 组合 / 近期占位 / 元数据校验）；数据基准日 2026-12-20；v1.2.0 新增返佣工具池 D（31 条，推荐位至少露 1 个并逐条披露）与 8 条免费 AI 平台，推荐池 139 条；v1.1.0 两问正交：第一问用途、第二问怎么用；未实测必标注、不打分不排名、不写死会过期的额度；与 `free-ai-models` 分工明确——查额度时效交给查找器，按用途挑交给本 Skill；已上架 SkillHub v1.3.0） | 2026-12-20 |
| wanfeng-ai-image-post（晚枫AI贴图） | ✅ v1.0.0 可用（小绿书五件套主流程 8 步＋14 条铁律；references 三份：封面版式骨架 / 分栏目文案口径 / 治理与 QC；scripts 三份：`cover_template.py` 通用封面模板（横竖版截图自动分流、字体回退、`--source` 原图字节原样归档）、`check_titles.py` 与 `verify_related_links.py`（工作室版的 `--root` 参数化，校验逻辑一致，生成器缺失时跳过并提示）；`templates/issue-readme.md` 期次 README 骨架；frontmatter 按 WorkBuddy 标准八字段；只制作不发布，四份工作室活文档永远是唯一事实源） | 2027-01-01 |

---

## 📝 添加新 skill

在仓库根的 `todo/` 目录建一个待办文件夹，放设计笔记 + 需求起点。
然后用 `skill-creator` 创建 skill 目录到 `skills/` 下。

详见：[personal-website-builder/SKILL.md](personal-website-builder/SKILL.md) 内的成熟范式。
