# 引擎

数字人生成的核心代码。技能包是只读的：代码在这里，用户的素材、`.env` 和全部产物都放在工作目录。

## 各模块职责

| 文件 | 作用 | 是否联网 |
| --- | --- | --- |
| `src/ai_digital_human/platforms/base.py` | 适配器基类：体检、报价、生成的统一契约 | 无 |
| `src/ai_digital_human/platforms/registry.py` | 平台注册表与中文别名 | 无 |
| `src/ai_digital_human/platforms/http.py` | 通用 HTTP：请求、轮询、下载、base64 | 联网 |
| `src/ai_digital_human/platforms/minimax.py` | MiniMax H3（音频驱动口型） | 联网计费 |
| `src/ai_digital_human/platforms/kling.py` | 可灵 Avatar | 联网计费 |
| `src/ai_digital_human/platforms/vidu.py` | Vidu S2 数字人 | 联网计费 |
| `src/ai_digital_human/platforms/heygen.py` | HeyGen Avatar 6 | 联网计费 |
| `src/ai_digital_human/platforms/did.py` | D-ID 照片数字人 | 联网计费 |
| `src/ai_digital_human/platforms/wanxiang.py` | 阿里云百炼万相数字人 | 联网计费 |
| `src/ai_digital_human/platforms/volcengine.py` | 火山引擎 OmniHuman 2.0 | 联网计费 |
| `src/ai_digital_human/platforms/comfyui.py` | 自托管 ComfyUI 工作流 | 本地/实例 |
| `src/ai_digital_human/client/` | MiniMax 接口封装：视频任务、文件上传 | 联网计费 |
| `src/ai_digital_human/media/` | ffmpeg 封装：探测、归一化、拼接、替换音轨 | 本地 |
| `src/ai_digital_human/pricing.py` | MiniMax 计价与预估 | 本地 |
| `scripts/check_env.py` | 鉴权自检 | 联网 |

## 加一家平台要改哪些

1. 在 `platforms/` 下写一个适配器类，继承 `PlatformAdapter`，实现 `inspect` / `quote` / `generate` 三个方法；
2. 在 `platforms/registry.py` 的 `PLATFORMS` 里登记一行；
3. 想让用户能用中文名指定它，就在 `registry.py` 的 `ALIASES` 里加一条；
4. 在 `references/platform-apis.md` 里补上该平台的规格与来源。

## 改代码的正确姿势

不要在技能包里直接改。改原项目的 `src/` 与 `scripts/`，跑通测试后再同步过来，否则两边会分叉。
