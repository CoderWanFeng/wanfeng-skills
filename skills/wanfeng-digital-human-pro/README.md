# 晚枫数字人-Pro

> **⚠️ 已停止更新（归档维护，末版 v4.1.0）。**
> 以后做数字人优先用「[晚枫数字人](../wanfeng-digital-human/)」：软件积分 4–10 秒零成本短片，或 MiniMax H3 / 千问AI平台 HappyWan 的长视频（支持切段、最高 4K/HDR），一条链路就够。
> 本 skill 的八平台适配能力仍在，只是不再迭代码与平台接口；只有普通版没接的平台（可灵 / Vidu / HeyGen / D-ID / 百炼万相 / 火山 / ComfyUI）才需要它。

多平台数字人生成。**选平台 → 本地体检 → 报价 → 调官方 API → 出片**。

**开源、不单独售卖。**「Pro」表示多平台适配能力，不代表付费。

默认场景都走「晚枫数字人」：短片、长片、4K/HDR 它都能做。
数字人画面生成好之后，接下来加动效做包装，接「晚枫自动剪视频 Pro」。

## 它交付什么

| 交付 | 说明 |
| --- | --- |
| `digital.mp4` | 真实生成的数字人成片，已下载到本地 |
| 体检与报价记录 | 素材是否达标、要花多少钱、平台限制提醒 |

**不交付**：分段脚本、提示词文件、剪辑包装——写稿与配音那套由别的 skill 实现，剪辑包装交给「晚枫自动剪视频 Pro」。

## 支持的平台

| 平台 | 接受什么 | 素材怎么传 | 单段上限 | 大致计费 |
| --- | --- | --- | --- | --- |
| MiniMax H3 | 音频驱动口型 | 图片/视频 + 音频 | ≤ 15 秒 | 0.16–0.80 元/秒 |
| 可灵 Kling | 音频驱动口型 | 图片 + 音频，base64 | ≤ 300 秒 | 0.056 / 0.112 美元/秒 |
| Vidu | 音频或文本 | 图片 base64 或 URL | ≤ 300 秒 | 0.03125 元/秒 |
| HeyGen | 音频驱动口型 | 图片 + 音频 | ≤ 600 秒 | 按 credit，单价需登录控制台 |
| D-ID | 音频或文本 | **仅公网 URL** | ≤ 600 秒 | 订阅制折算分钟数 |
| 阿里云百炼 万相 | 音频驱动口型 | **仅公网 URL** | < 20 秒 | 0.5 / 0.9 元/秒 |
| 火山引擎 | 音频驱动口型 | 图片 base64 + 音频 URL | ≤ 300 秒 | 官方价需登录 |
| ComfyUI 自托管 | 由工作流决定 | multipart 上传 | 由工作流决定 | 无平台费 |

字段名、素材规格、单段上限都会随各家平台版本迭代变化。**上表是方向性参考**，最终以平台官方文档为准。

**通用视频大模型（Sora / Veo / Runway / PixVerse 通用档）不做数字人**：它们不接受参考音频，做不了口型。生成的素材只能当 B-roll 用。

## 目录结构

```
wanfeng-digital-human-pro/
├── SKILL.md                    主流程：S0 起手 → S5 交付 + 铁律
├── references/
│   ├── platform-notes.md       平台选型决策与硬性限制速查
│   ├── platform-apis.md        各平台完整接口规格（端点、字段、计费、错误码）
│   ├── material-prep.md        素材要求与本地体检方法
│   ├── delivery-spec.md        交付规格与验收清单
│   └── troubleshooting.md      踩坑速查
├── scripts/
│   ├── make_digital.py         主入口：体检 → 报价 → 生成
│   ├── preflight.py            开工前体检（零调用、零费用）
│   └── init_workspace.py       初始化工作区
├── templates/
│   ├── env.example             全部平台的密钥变量名
│   ├── job-record.md           任务卡模板
│   └── market-frontmatter.yaml 上市场时用的完整 frontmatter
├── engine/                     平台适配层与本地媒体处理
└── requirements.txt            Python 依赖
```

## 5 分钟上手

```bash
# 1. 建工作区（不装依赖、不写 Key、不发网络请求）
python3 scripts/init_workspace.py --target ./digital-human-work \
  --platform vidu --persona 你的正脸照.jpg --audio 你的录音.mp3

# 2. 编辑 digital-human-work/.env，填入该平台的密钥
#    chmod 600 digital-human-work/.env

# 3. 体检（零调用、零费用）
python3 scripts/preflight.py --root ./digital-human-work --platform vidu

# 4. 报价预览（零调用、零费用）
python3 scripts/make_digital.py --platform vidu \
  --persona digital-human-work/input/persona/你的正脸照.jpg \
  --audio digital-human-work/input/audio/你的录音.mp3

# 5. 确认费用后再真正生成
python3 scripts/make_digital.py --platform vidu \
  --persona ... --audio ... --run
```

## 典型用法

| 场景 | 怎么走 | 花费 |
| --- | --- | --- |
| 先看看素材齐不齐、平台合不合适 | S0 + S2 | 0 |
| 只想知道要花多少钱 | S0 + S3 | 0 |
| 确认成本后出一条片 | S0 → S5 | 按平台计费 |
| 先试一段再决定跑全片 | 加 `--limit-segments 1` | 只付一段 |

## 安全边界

- **报价与体检阶段零 API 调用**：不发起任何网络请求，不装依赖。
- 用户素材留在本地。体检只读文件属性（`ffprobe`），不上传。
- 包内不携带任何 API Key、本人视频、录音、历史产物、绝对路径。
- 生成后立即把成片下载到本地——平台链接最短 1 小时就过期。

## 已知限制

- **不写稿、不配音、不做剪辑包装**。口播那套由别的 skill 实现。
- 部分平台只收公网 URL，素材要先传到对象存储。
- 部分平台的官方单价需登录控制台查看，报价里会明确标注「估算，以平台账单为准」，不猜价格。

## 版本

4.1.0 · 晚枫工作室 · **末版归档，不再更新**（新项目请用 [晚枫数字人](../wanfeng-digital-human/)）
