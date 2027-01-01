---
name: "wanfeng-ai-image-post"
display_name: 晚枫AI贴图
display_name_en: WanFeng AI Image Post
description: "晚枫AI贴图：晚枫工作室公众号小绿书（图片消息）的官方单图制作线。给一张官方截图 / 海报加一句选题，产出完整五件套：原图字节原样归档 → Pillow 深墨绿终端风 1080×1440 封面（两行 96px 大字必带品牌名、截图整张入画、文字安全区断言、超宽自动降字号）→ 首行即标题的纯文本文案（去空格 ≤20 字、不与封面大字重复、带强烈情绪、两段短话 + 一个讨论问题）→ 同期 README → 治理四处登记 + 两根 QC 校验。事实核验去搜截图背后的新闻、不解读截图；不写外网平台名、不写期数、不写会变的数字；机翻不称官方原话；封面署名跟主发号。全程本地 Pillow 出图，不调付费生图、不联网发布。触发词：制作小绿书、小绿书、贴图、晚枫AI贴图、公众号图片消息、做一条小绿书、封面改字。Invoke when the user wants a WeChat xiaolvshu (image-message) post produced from an official screenshot in WanFeng Studio style."
description_zh: "一张官方截图 → 一条可发布的公众号小绿书：归档原图、深墨绿 1080×1440 封面（截图整张入画）、≤20 字情绪标题 + 两段短话 + 讨论问题的纯文本文案、同期 README、治理登记与 QC 校验，全程本地出图不花钱。"
description_en: "Turn one official screenshot into a publish-ready WeChat xiaolvshu image post: byte-exact source archiving, a 1080x1440 dark-green terminal-style Pillow cover with the full screenshot in frame, a plain-text copy whose first line is an emotional title (<=20 chars excluding spaces) plus two short paragraphs and a discussion question, a per-issue README, governance registration and two QC scripts. Fully local rendering, no paid image generation, no publishing APIs."
version: 1.0.0
author: 晚枫工作室
user-invocable: true
metadata:
  version: "1.0.0"
  last_modified: "2027-01-01"
examples_zh:
  - "制作小绿书（附一张官方帖截图）"
  - "把这条官宣做成小绿书"
  - "把封面第一行大字改成 XX"
examples_en:
  - "Make a WeChat xiaolvshu post from this official screenshot"
  - "Turn this announcement into an image-message post"
  - "Change the first cover headline to XX"
---

# 晚枫AI贴图（wanfeng-ai-image-post）

> **它替你解决的事**：晚枫丢来一张官方截图（或海报）＋一句「制作小绿书」，你按工作室现役口径产出**五件套**——`README.md`、`封面.jpg`（1080×1440）、`发布文案-纯文本.txt`、`素材/`（原图字节原样）、`src/cover_xiaolvshu.py`（可重跑）——并完成治理登记与 QC 校验。**只制作、不发布**；发出去之后把线上链接记回文案末行是另一条规则（见治理参考）。
>
> 口径来自工作室 `内容更新/公众号小绿书/` 的 README、命名规范、文案创作指南、发布账号分配四份活文档与 30+ 期实测先例。**四份活文档永远是唯一事实源**，本 skill 是它们的固化快照；冲突时以活文档为准，并提醒维护者更新本 skill。

**和已有 skill 的分工**：

| 场景 | 用谁 |
|---|---|
| 公众号小绿书官方单图（本 skill 的主场） | **wanfeng-ai-image-post** |
| 视频发布包附带的米墙风格多图贴图（3–10 张 AI 模特换装实证那种） | mograph-pro Step I（`references/xiaolvshu.md`），问用户后才做 |
| ≥1500 汉字公众号长文 | wanfeng-writing-partner |
| 把做好的图文真正发出去 | baoyu-post-to-wechat 等发布工具（本 skill 不碰发布接口） |

> 下文 `<Skill>` 指本 skill 根目录，`<小绿书根>` 指工作室 `内容更新/公众号小绿书/` 目录（从当前工作区定位；工作区里没有就问用户，**不猜路径**）。SKILL.md 只放路由和铁律：版式全参数在 [references/cover-layout.md](references/cover-layout.md)，文案口径在 [references/copy-rules.md](references/copy-rules.md)，治理与 QC 在 [references/governance-qc.md](references/governance-qc.md)，走到哪步读哪份。

---

## 铁律速查（任何一步都不许破）

1. **截图整张入画，不裁不切**：含边栏、空白、工具条一块不裁；超长图按可用高度等比缩小居中。只有实测全白（非白像素 0）或不重要的地方才许加批注便签 / 标签 / 引线，坐标按原图像素网格量，不靠目测。
2. **`素材/` 原图一个字节不改**：批注、模糊、裁白边都只发生在封面渲染里；归档用 `--source`，已有不同原图时断言报错、不覆盖。
3. **两行大字必带品牌名**：96px 两行里必须出现这条新闻的品牌 / 产品名，优先挑流量更大的那个；写不下删修饰词，品牌名与新闻点一个不删。大字自带主语（人物 + 产品一起写），不把主体沉到副标灰字里。
4. **文案标题 ≠ 封面大字**：两套话，标题另起角度、把强烈情绪推到前面；去空格 ≤20 字（平台硬限制，超了发不出去）。
5. **不解读截图，去搜背后的新闻**：逐句复述截图一律不写；搜到写什么、搜不到写「官方没说」，不猜。
6. **不写外网任何平台名**：YouTube / X / Twitter / Reddit / `x.com/…` 都不进标题与正文；信源用「官方账号 @xxx」「官网公告」「官方博客」。
7. **不写期数、不写会变的数字**（额度 / 价格 / 下载量 / 查看数 / 时分），不写绝对化用语；「全球第一」这类只允许出现在反夸否定句里。
8. **机翻不称官方原话**：页面是机器翻译时，正文交代一句、封面图注带「（页面为机翻中文）」，限定词按英文原文写。
9. **亮短板放在读者决策之前**；要有一句自己的态度（羡慕 / 眼馋 / 无语 / 想笑），不贬低厂商、不煽动焦虑。
10. **署名跟主发号**：封面右上 `ACCOUNT` 按 `发布账号分配.md` 查表写；正文「大家好，我是程序员晚枫。」是人名署名，不跟改。
11. **末尾换行按栏目**：01 / 02 / 06 无结尾换行；05 / 07 带一个 `\n`。Write 工具会自动补换行，写完必须复核并按栏目处理。
12. **第三方隐私局部模糊**（投稿人昵称、真实姓名、账号 ID），晚枫本人账号截图不打码；文案不搬工作区隐私区内容、不出现本地绝对路径。
13. **数字以脚本打印为准**：字号 / 实宽 / 下沿、KB / 字节 / md5、文案行数与字数，全部实测后写回本期 README，不凭目测。
14. **用户给定措辞照写**（含蓄原则让位），但强断言钩子必须三件兜底：正文限定句 + README 记录 + 主动向用户指出封面与文案的不一致。

---

## 工作流（8 步）

```
Task Progress:
- [ ] Step 0 定位小绿书根 + ls 确认栏目与最大号
- [ ] Step 1 判栏目归属 + 取期号
- [ ] Step 2 事实核验（搜截图背后的新闻）
- [ ] Step 3 归档原图 + 建期次目录
- [ ] Step 4 封面：复制模板 → 改常量 → 跑 → 目检 → 记数字
- [ ] Step 5 文案：标题 + 两段短话 + 讨论问题 + 标签（分栏目骨架）
- [ ] Step 6 同期 README（用模板）
- [ ] Step 7 治理登记（栏目 README / 命名规范 / 发布账号分配）
- [ ] Step 8 QC：check_titles + verify_related_links + 文案自检
```

### Step 0 · 定位与盘点

1. 找到 `<小绿书根>`，读四份活文档的**当前版**：`README.md`（总口径）、`命名规范.md`、`文案创作指南.md`、`发布账号分配.md`。
2. **先 ls 再动手**：栏目名与期数都是活数字（历史上 06/07/08 栏改过名），不照抄本 skill 或旧记忆里的编号；读期次目录前先 `ls` 确认存在。

### Step 1 · 判栏目 + 取号

- 归属判定看**权益对象**：现在就能白拿的免费额度 → `01-免费用AI`；只给付费订阅用户 / 席位的限时体验、工具动态 / 官宣 / 入口 → `06-AI工具`；返佣产品 → `02`；自研 Skill → `03`；线下活动 → `04`；个人经历 → `05`；观点 / 梗图 → `07`；海外岗位 → `08`。边界细则见 [references/copy-rules.md](references/copy-rules.md) §1。
- 期号 = 该栏目磁盘最大号 +1；**作废号不复用、不回填空号**。同一产品出两期以上建系列目录（`NN-产品名/第一期/`），见治理参考。

### Step 2 · 事实核验（不可跳过）

- 拿截图里的产品名 / 关键句去搜**背后的新闻**：官方公告页、官方博客、权威媒体；官方权益口径以**抓到的正文**为准，搜索摘要只指路。
- curl 带浏览器 UA 防 403；抓不到就写「官方没说」，缺口记进本期 README「待核实」。
- 机翻页逐句对英文原文，限定词按原文；UTC 时间换算北京时间（+8）进封面时间卡 / 正文，原帖 UTC 留小字。
- 与已有期次的关系写清（同产品旧期讲什么、本期别混写什么）。

### Step 3 · 归档原图

- 建 `<栏目>/NN-主题/`，把模板脚本复制为该期 `src/cover_xiaolvshu.py`，改 `SHOT` 文件名常量后首跑带 `--source <截图路径>`：字节原样拷进 `素材/`，已有不同原图会断言拒绝。
- 记录原图尺寸 / 字节 / md5 进本期 README。

### Step 4 · 封面

1. 读 [references/cover-layout.md](references/cover-layout.md)：深墨绿令牌、版式坐标、横竖版两套截图算法、批注与模糊做法、四种变体版式。
2. 只改脚本顶部常量区（TITLE1 / TITLE2 / SUB_LINE / CAPTION / FOOTER / ACCOUNT / SHOT_H），不改骨架函数。
3. 跑 `/usr/bin/python3 <期次>/src/cover_xiaolvshu.py`，**Read 打开封面目检**：四角无白边 / 黑边、关键小字可读、两行大字平衡、最低文字下沿 ≤1410。
4. 把脚本打印的字号 / 实宽 / 下沿与成品 KB 写回本期 README「视觉」节。
5. **改字改版**（用户只要求换大字）：改常量 → 重跑 → 目检 → 同步本期 README、栏目 README 清单行、命名规范 §六表顶追加改版行（旧行保留）。

### Step 5 · 文案

- 读 [references/copy-rules.md](references/copy-rules.md)：标题 7 条口径、2026-12-30 起的「两段短话 + 讨论问题」总骨架、分栏目差异（01/02 强制【相关阅读】三链接块与 9 物理行骨架；06/07/08 讲解式不挂阅读块）、禁词与自检代码。
- 首行即标题；正文不解读截图；末尾按栏目处理换行；5 个话题标签。
- 写完跑自检 python（禁词 / 行数 / 字数 / 末尾换行），数字写回 README。

### Step 6 · 同期 README

用 [templates/issue-readme.md](templates/issue-readme.md) 骨架：建档日期与状态、定位与来源（晚枫原话）、截图事实表、核验记录、与已有期的关系、发布口径、待核实 / 缺口、可用素材、文件与重跑、视觉（实测数字）、备选标题（`**加粗**`，第 1 条 = 已用标题）、发布前必查。

### Step 7 · 治理登记

四处，缺一不可（详见 [references/governance-qc.md](references/governance-qc.md)）：

1. 栏目 `README.md`：状态行 / 来源行 / 目录树 / 期次清单 / 发布顺序（通常五处）。
2. `命名规范.md`：§2.3 编号表补子目录与主题串；§六迁移记录**表顶**加一行（旧行只增不改）。
3. `发布账号分配.md`：对应栏目存量计数 +1、主题串补新期。
4. 本期 README 自身（Step 6 已建）。

### Step 8 · QC 收尾

```bash
/usr/bin/python3 <Skill>/scripts/check_titles.py --root <小绿书根>
/usr/bin/python3 <Skill>/scripts/verify_related_links.py --root <小绿书根>
```

- 两根都是**全库口径**：任一别处旧账不合格会整体报错，先看失败项属于哪个目录，旧账（历史超限标题）不顺手改、如实汇报。
- 工作室自己的 `src/` 下也有同名脚本，以工作室版为准跑亦可；本 skill 版加了 `--root` 参数便于外部调用。
- 核实治理改动落盘用系统 `grep -c`（表格超长单行会让部分搜索工具静默 0 命中），不凭一次 0 命中断言没写。
- 向用户汇报：五件套路径、封面实测数字、文案字数行数、QC 结果、待核实缺口；**不主动发布**。

---

## 参考文件路由

| 文件 | 什么时候读 |
|---|---|
| [references/cover-layout.md](references/cover-layout.md) | Step 4 做封面 / 改版前：令牌、坐标、两套截图算法、批注测量、变体版式 |
| [references/copy-rules.md](references/copy-rules.md) | Step 1 判栏目、Step 5 写文案前：标题口径、分栏目骨架、禁词、自检 |
| [references/governance-qc.md](references/governance-qc.md) | Step 3 编号、Step 7 登记、Step 8 QC 前：目录结构、治理四处、发布后链接行 |
| [templates/issue-readme.md](templates/issue-readme.md) | Step 6 建本期 README |
| [scripts/cover_template.py](scripts/cover_template.py) | Step 3 复制为该期 `src/cover_xiaolvshu.py` 再改常量 |
| [scripts/check_titles.py](scripts/check_titles.py) | Step 8 全库标题字数校验（`--root`） |
| [scripts/verify_related_links.py](scripts/verify_related_links.py) | Step 8 相关阅读块结构与生成器模板一致性校验（`--root`） |