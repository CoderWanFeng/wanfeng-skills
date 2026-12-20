---
name: wanfeng-digital-human-pro
display_name: 晚枫数字人-Pro
display_name_en: WanFeng Digital Human Pro
description: AI 数字人视频生成，**一次对接多家平台直接出片**。内置可灵 Kling、Vidu、HeyGen、D-ID、阿里云百炼万相、火山引擎、MiniMax H3、ComfyUI 自托管八家平台适配器——用户选平台、填该平台的 Key，本地先做素材体检与费用报价，确认后才调官方 API 生成并拼成一条 mp4。当用户说「做个数字人视频」「用可灵生成数字人」「Vidu 出数字人」「HeyGen 数字人」「百炼万相数字人」「火山数字人」「照片生成会说话的视频」「用我的录音驱动数字人」「数字人平台对比」「数字人多少钱」时使用。素材不达标会在花钱之前拦下来；只做「让一个人物形象把你给的内容说出来」这一件事，写稿、配音、剪辑包装交给别的 skill。要 4–10 秒零成本短片用「晚枫数字人」；成片要加动效卡做包装，交给「晚枫自动剪视频 Pro」。
description_zh: "AI 数字人视频生成，一次对接多家平台直接出片。可灵、Vidu、HeyGen、D-ID、阿里云百炼、火山引擎、MiniMax、ComfyUI 八家平台适配器，先本地体检素材与报价，确认后才调官方 API 生成成片。"
description_en: "Generate digital human videos across eight platforms — Kling, Vidu, HeyGen, D-ID, Alibaba Wanxiang, Volcengine, MiniMax and self-hosted ComfyUI. Materials are checked and priced locally first; the official API is called only after you approve the cost."
version: 4.1.0
author: 晚枫工作室
license: MIT-0
allowed-tools: Bash, Read, Write, Edit, Glob, Grep, AskUserQuestion
---

用户输入：$ARGUMENTS

# 晚枫数字人-Pro

> **⚠️ 本 Skill 已停止更新（归档维护，末版 v4.1.0）。**
> 以后做数字人优先用「**晚枫数字人**」（`wanfeng-digital-human`）：它现在覆盖两条路——软件积分 4–10 秒零成本短片，以及 MiniMax H3 / 千问AI平台 HappyWan 的长视频（支持切段、最高 4K/HDR）。
> 本 skill 的八平台适配能力**仍然可用**，只是不再迭代代码、文档与平台接口。只有普通版没接的平台（可灵 / Vidu / HeyGen / D-ID / 百炼万相 / 火山 / ComfyUI 自托管）需要用这个已归档的 skill。

多平台数字人生成。**选平台 → 本地体检 → 报价 → 调官方 API → 出片**。

**本 Skill 开源、不单独售卖。**「Pro」表示多平台适配能力，不代表付费。

## 与兄弟 skill 的分工

| Skill | 干什么 | 何时用 |
| --- | --- | --- |
| **晚枫数字人（首选）** | 软件积分 4–10 秒零成本短片；或 MiniMax H3 / HappyWan 生成 30 秒以上长视频 | 默认走这个：短片、长片、4K/HDR 都能做 |
| **晚枫数字人-Pro（本 skill，已归档）** | 八平台接入，直接调官方 API 出片 | 只有要普通版没接的平台（可灵 / Vidu / HeyGen / D-ID / 百炼万相 / 火山 / ComfyUI）时才用 |
| 晚枫自动剪视频 Pro | 数字人画面 + 动效卡 → 成片 + 封面 | 数字人画面已生成好，接下来加包装 |

**本 skill 不做的事**：写稿、切段、配音克隆音色、剪辑包装。口播那套由别的 skill 实现。

## 支持的平台

| 平台 | 接受什么 | 单段上限 | 大致计费 |
| --- | --- | --- | --- |
| MiniMax H3 | 音频驱动口型 | ≤ 15 秒 | 0.16–0.80 元/秒 |
| 可灵 Kling | 音频驱动口型 | ≤ 300 秒 | 0.056 / 0.112 美元/秒 |
| Vidu | 音频或文本 | ≤ 300 秒 | 0.03125 元/秒（1 积分） |
| HeyGen | 音频驱动口型 | ≤ 600 秒 | 按 credit，单价需登录控制台 |
| D-ID | 音频或文本 | ≤ 600 秒 | 订阅制折算分钟数 |
| 阿里云百炼 万相 | 音频驱动口型 | < 20 秒 | 0.5 / 0.9 元/秒 |
| 火山引擎 | 音频驱动口型 | ≤ 300 秒 | 官方价需登录 |
| ComfyUI 自托管 | 由工作流决定 | 由工作流决定 | 无平台费 |

选型建议见 `references/platform-notes.md`，完整接口规格见 `references/platform-apis.md`。

## 铁律（违反任何一条立刻停下并解释）

1. **不替用户选平台**：用户没说清就用括号里的推荐值，并说明为什么推荐它。
2. **报价没被明确同意，不调接口**。`--run` 之前必须让用户知道要花多少。
3. **素材体检不达标就停下来改素材**，不硬跑。带着超限素材去生成，钱花了大概率直接报错。
4. 不打印 `.env` 内容；不把用户素材发给任务无关的第三方。
5. 生成物链接**必须下载到本地**，不能只把链接交给用户（最短 1 小时就过期）。
6. 交付时说清：花了多少钱、用了哪个平台、声音是谁的、有没有去不掉的水印。

## S0 起手（每次必做，先于一切）

一轮一层，问完确认再问下一层。

1. **用哪个平台**：拿不准就按 `references/platform-notes.md` §2 的决策顺序推荐一个，并说清理由。
2. **素材**：形象（正脸照片）+ 驱动音频（或文本稿，看平台支持）。
   没给素材时按 `references/material-prep.md` 讲清怎么拍。

工作目录：默认 `./digital-human-work/`。只 `mkdir`，不写 `.env`、不装依赖、不发网络请求。

## S1 平台与配置确认

```bash
python3 scripts/init_workspace.py --target ./digital-human-work \
  --platform <平台> --persona <形象> --audio <音频>
```

然后让用户把该平台的密钥填进工作目录的 `.env`（变量名见 `templates/env.example`）。

**只收公网 URL 的平台**（阿里云百炼、D-ID、火山音频）要提前告诉用户：
素材得先传到对象存储拿直链，否则接口直接拒。

## S2 本地体检（零调用、零费用）

```bash
python3 scripts/preflight.py --root ./digital-human-work --platform <平台>
```

体检内容：Python / requests / ffmpeg、密钥是否配好、素材是否满足该平台硬性规格、费用预估。

**有阻断项就停在这里**，把缺口说清楚（缺什么、为什么、改成什么样）。

## S3 报价预览（零调用、零费用）

```bash
python3 scripts/make_digital.py --platform <平台> \
  --persona <形象> --audio <音频> [--text <文本稿>] [--prompt <画面描述>]
```

不加 `--run` 只出体检与报价。把费用、段数、平台限制讲给用户听，等明确同意。

## S4 生成

```bash
python3 scripts/make_digital.py --platform <平台> \
  --persona <形象> --audio <音频> [--text <文本稿>] [--prompt <画面描述>] \
  --resolution <档位> --out ./digital-human-work/output/digital --run
```

产出：`<输出目录>/digital.mp4`。

**第一次建议先只跑一段试水**（`--limit-segments 1`），确认口型与画质没问题再跑全片。

## S5 交付

按 `references/delivery-spec.md` 的验收清单逐项核对，然后给用户：

1. 成片路径；
2. 实际花费（视频费与语音费分开说）；
3. 声音是谁的；
4. 平台的水印与限制。

## 常见分支

| 用户说 | 怎么做 |
| --- | --- |
| 不知道选哪家平台 | 走 `references/platform-notes.md` §2 的决策顺序，推荐一个并说明理由 |
| 只有照片没有录音 | 问平台是否支持文本（Vidu / D-ID 支持）；其余平台提示需要一段自己的录音 |
| 素材是视频 | 抽一帧正脸当参考图：`ffmpeg -i in.mov -ss 1 -vframes 1 -q:v 2 face.jpg` |
| 平台报参数错 | 看 `references/troubleshooting.md` 的接口调用表，逐条对照改 |
| 报余额不足 | 充值；Vidu 要 ≥ 45 积分（约 1.4 元）才能发任务 |
| 生成的链接下载不到 | 链接过期了，重新生成一次并立刻下载 |
| 想要中文的提示词 | `--prompt` 直接写中文，各平台都吃中文提示词 |
| 生成的时长不对 | 部分平台单段有上限，长音频要分段生成再本地拼接 |

## 参考文档（按需读）

- `references/platform-notes.md` — 平台选型决策与硬性限制速查
- `references/platform-apis.md` — 各平台完整接口规格（端点、字段、计费、错误码）
- `references/material-prep.md` — 素材要求与本地体检方法
- `references/delivery-spec.md` — 交付规格与验收清单
- `references/troubleshooting.md` — 踩坑速查
- `templates/env.example` — 全部平台的密钥变量名
