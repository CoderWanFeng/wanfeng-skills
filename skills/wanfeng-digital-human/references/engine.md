# 引擎与依赖

本技能有两条路线，用的模块不一样。

## 路线一 · 零成本短片

这条线**只做本地媒体处理**，不含任何 API 客户端、不含计价、不含密钥。

画面由软件自带的积分能力生成，声音是模型自己念的，所以这条路里引擎只有 ffmpeg 封装：

| 模块 | 作用 | 是否联网 |
| --- | --- | --- |
| `ai_digital_human/media.py` | 探测、抽帧、归一化比例、拼接、替换音轨、转码 | 本地 |
| `scripts/prep.py` | 对外入口：体检 / 抽参考帧 / 裁比例 / 贴音轨 / 挂字幕 | 本地 |

依赖：`ffmpeg` / `ffprobe` + Python 3.9+，**不需要任何第三方包**。

## 路线二 · 长视频（MiniMax H3 / HappyWan）

这条路才需要网络与密钥，用的是 `engine/` 这份引擎快照：

| 模块 | 作用 | 是否联网 |
| --- | --- | --- |
| `engine/src/ai_digital_human/client/` | MiniMax 开放平台：语音、视频、文件上传 | 联网 |
| `engine/src/ai_digital_human/client/happywan.py` | 千问AI平台 HappyWan：上传换临时 URL、建任务、查任务、轮询、下载 | 联网 |
| `engine/src/ai_digital_human/pipeline/` | 切段、语音合成、口型视频生成 | 视调用而定 |
| `engine/src/ai_digital_human/pipeline/happywan_line.py` | HappyWan 逐段生成产线（与 talking_line 同构） | 联网 |
| `engine/src/ai_digital_human/media/ffmpeg.py` | 静音检测、切音频、拼接、换音轨 | 本地 |
| `engine/src/ai_digital_human/pricing.py` | 费用估算（只报价，不计费）+ 档位元数据（单价、最短请求秒数、模型定位） | 本地 |
| `scripts/build_digital.py` | 对外入口：报价 / 生成长视频（`--video-backend minimax\|happywan`） | 报价本地，生成联网 |

依赖：`ffmpeg` + `requests`（`pip install -r requirements.txt`）。

**顶层符号是惰性导出的**：只做报价与切段测算时不会连带加载网络客户端，所以没装 `requests` 也能跑报价预览——报价这一步本来就是不花钱的动作，不该被依赖卡住。

**两个视频后端共用同一套流程**：切段 → 逐段生成 → 贴回原始音轨 → 拼接，只有生成模型、接口与计费不同。
`client/__init__.py` 里两个平台的函数名不重名（`create_happywan_task` vs `create_video_task`），避免同名互相覆盖。

## 打包分发形态

上架平台的包内路径最多三层（顶层目录 / 一级目录 / 文件），而 `engine/src/ai_digital_human/pipeline/h3_line.py` 有六层，装不进去。

所以打包时 `engine/` 整份压成 `engine.tar.gz` 放在包根（包内两层），入口 `scripts/build_digital.py` 会自己把它解到缓存目录再 import——**源码形态和分发形态用同一份脚本**，调用方式不用变。

| 形态 | 引擎在包里 | 引擎源码根 |
| --- | --- | --- |
| 源码形态（仓库里） | `engine/` 目录 | `engine/src` |
| 分发形态（装好的 zip） | `engine.tar.gz`（包根） | 缓存目录下的 `engine/src` |

缓存目录按可写性依次尝试：技能目录 `.engine-cache/` → `~/.cache/wanfeng-digital-human/` → 系统临时目录。每次解包写一个 sha256 标记，归档没变就直接复用，不重复解。

上面表格里的 `engine/src/...` 路径按源码形态写。分发形态下这些文件落在缓存目录里，**目录结构完全一致**，所以 `client/base.py` 用 `parents[3]` 定位 `.env`、`pipeline/h3_r2v_workflow.json` 靠同级引用拿工作流，两件事都照常工作。

## 改代码

`engine/` 是从上游项目同步下来的快照。改逻辑先改源头，验证后再同步到本目录，不要在技能包里直接改，否则两边会分叉。

分发包里的 `engine.tar.gz` 由打包脚本（`.build/package-wanfeng-digital-human.py`）从这个目录现打，不需要手动维护。

「晚枫数字人-Pro」里有一份同样的副本，改动要同步过去。

「晚枫自动剪视频-Pro」的那份是**带逐文件哈希校验的独立快照**（`engine-source.json` + 打包时生成的 `engine.tar.gz`），改动源文件后必须连带重算清单哈希，否则它的初始化会报「引擎文件损坏」。

## 边界

- **路线一永远是零成本**：不碰付费接口，也不引导用户去开密钥。
- **路线二确实花钱**：必须先报价、拿到用户明确同意再生成。
- **路线二的素材要过体检**：官方硬性限制不达标时接口直接报错，体检能提前拦下。
- 两条路线不要混：路线一不用 `.env`，路线二必须有 Key（MiniMax H3 用 `MINIMAX_API_KEY`，HappyWan 用 `DASHSCOPE_API_KEY`）。