# 多平台数字人 API 规格参考

> 调研日期：2026-11-29
> 信息来源：各平台**官方开发者文档站**（app.klingai.com / platform.vidu.com / docs.heygen.com / docs.d-id.com / help.aliyun.com / volcengine.com / cloud.tencent.com / docs.comfy.org）。
> 约定：未标注来源的字段一律视为**未确认**，不要写进适配器。带「未确认」标记的字段请在实现前二次核实。

---

## 各平台速查表

| 平台 | 公开 API | 鉴权方式 | 素材传参 | 异步? | 计费口径 | 官方文档 |
|---|---|---|---|---|---|---|
| **可灵 Kling** | ✅ 有 | `Authorization: Bearer <API_KEY>`（旧版 AK/SK 走 JWT HS256） | 图片：URL 或纯 base64（**不带** data: 前缀）<br>音频：URL 或 base64 | ✅ 异步 task_id | 按秒（Avatar 720p $0.056/s、1080p $0.112/s）；Lip Sync 按每 5 秒 | https://kling.ai/document-api/llms.txt |
| **Vidu** | ✅ 有 | `Authorization: Token <API_KEY>` | 图片/音频：URL 或带 MIME 前缀的 base64 | ✅ 异步 task_id | 积分制（1 积分 = ¥0.03125）；S2 数字人 1 积分/秒 | https://platform.vidu.com/docs/llms.txt |
| **HeyGen** | ✅ 有（v3） | `X-Api-Key: <KEY>`（也支持 Bearer） | 图片/音频：URL、`asset_id`、或 base64 | ✅ 异步 video_id | 按 credit 计费（Fast 档 2× 单价）；单价需登录 platform.heygen.com/pricing | https://developers.heygen.com/llms.txt |
| **D-ID** | ✅ 有 | `Authorization: Basic <API_USERNAME:API_PASSWORD>` | 图片/音频：URL（source_url / audio_url） | ✅ 异步 id（talks/expressives/scenes） | 订阅制按 credit 折算分钟数（Build $14.4/月 ≈ 16 分钟） | https://docs.d-id.com/reference/get-started |
| **阿里云百炼 万相数字人** | ✅ 有 | `Authorization: Bearer sk-xxx` | 图片/音频：**仅公网 URL**（本地文件需先上传取临时 URL） | ✅ 异步 task_id | 按秒：480P ¥0.5/s、720P ¥0.9/s | https://help.aliyun.com/zh/model-studio/wan-s2v-api |
| **火山引擎 数字人** | ✅ 有 | **AWS SigV4**（Region 固定 cn-north-1，Service 固定 cv） | 图片：`image_urls`（URL）或 `binary_data_base64`；音频：`audio_url` | ✅ 异步 task_id | 按次/按秒（官方定价页需登录） | https://www.volcengine.com/docs/85128/1580770 |
| **腾讯智影 / 智能数智人** | ✅ 有（aPaas） | URL Query 签名（appkey + timestamp + nonce + signature），Header 走 AccessToken | 图片：`RefPhotoUrl`（URL）；音频：`InputAudioUrl`（URL）；文本：SSML | ✅ 异步 TaskId | 按制作时长计费（资源保留 7 天） | https://cloud.tencent.com/document/product/1240/81264 |
| **ComfyUI（自托管）** | ✅ 本地 HTTP | 无（默认无鉴权） | `POST /upload/image`（multipart）→ 返回 filename/subfolder/type | ✅ 异步 prompt_id | 无（自建 GPU 成本） | https://docs.comfy.org/development/comfyui-server/comms_routes.md |

> ⚠️ **HeyGen v1/v2 已于 2026-10-31 sunset**，新适配器只写 v3 端点。
> 来源：https://developers.heygen.com/docs/quick-start.md

---

## 1. 可灵 AI（Kling）

**文档索引（LLM 优化版，可直接抓）**：https://kling.ai/document-api/llms.txt
**主站**：https://app.klingai.com/global/dev/document-api/

### 1.1 鉴权

- **新标准（推荐）**：`Authorization: Bearer <API_KEY>`，API Key 从 Kling 控制台创建（只显示一次）。
- **旧标准（legacy）**：`AccessKey` + `SecretKey`，用 **JWT（HS256）** 自签 token：
  - header：`{"alg":"HS256","typ":"JWT"}`
  - payload：`{"iss": <ak>, "exp": now+1800, "nbf": now-5}`
  - 签名：`HMAC256(payload, sk)`
  - 最终仍是 `Authorization: Bearer <JWT>`
- **域名**：`https://api-singapore.klingai.com`（海外，新加坡）。旧 `https://api.klingai.com` 已切换。**中国站域名未确认**。
- 来源：https://kling.ai/document-api/api/get-started/authentication.md

### 1.2 端点一览

| 功能 | 方法 | 路径 |
|---|---|---|
| 数字人（Avatar）创建 | POST | `/v1/videos/avatar/image2video` |
| 数字人查询 | GET | `/v1/videos/avatar/image2video/{task_id}` |
| 数字人列表 | GET | `/v1/videos/avatar/image2video?pageNum=1&pageSize=30` |
| TTS 语音合成 | POST | `/v1/audio/tts` |
| 人脸识别（对口型前置） | POST | `/v1/videos/identify-face` |
| 对口型（Lip Sync）创建 | POST | `/v1/videos/advanced-lip-sync` |
| 对口型查询 | GET | `/v1/videos/advanced-lip-sync/{task_id}` |
| 自定义音色创建 | POST | `/v1/general/custom-voices` |

完整 URL = `https://api-singapore.klingai.com` + 上述路径。
来源：https://kling.ai/document-api/api/video/avatar.md

### 1.3 数字人专属参数（Avatar）

`POST /v1/videos/avatar/image2video`，`Content-Type: application/json`

| 字段 | 类型 | 必填 | 默认 | 枚举/范围 | 说明 |
|---|---|---|---|---|---|
| `image` | string | 是 | - | - | 形象参考图 |
| `audio_id` | string | 否 | - | - | TTS API 生成的音频 ID（**30 天内**有效，时长 2–300s） |
| `sound_file` | string | 否 | - | - | 音频文件（URL 或 base64） |
| `prompt` | string | 否 | - | ≤ 2500 字符 | 动作、情绪、镜头描述 |
| `mode` | string | 否 | `std` | `std` / `pro` | 生成模式 |
| `watermark_info` | object | 否 | - | `{"enabled": boolean}` | 是否同时产出带水印版本（不支持自定义水印） |
| `callback_url` | string | 否 | - | - | 任务状态变更回调 |
| `external_task_id` | string | 否 | - | - | 自定义任务 ID（同一账号下唯一，不覆盖系统 task_id，可用于查询） |

**`audio_id` 与 `sound_file` 二选一，互斥**（都传或都不传会报错）。

**素材规格（Avatar `image`）**：
- 支持 base64 或图片 URL（需可访问）
- **base64 必须是无前缀纯 base64**，不能带 `data:image/png;base64,` 前缀（与 Vidu/阿里云相反，务必注意）
- 格式：`.jpg` / `.jpeg` / `.png`
- 体积 ≤ 10MB
- 尺寸 ≥ 300px
- 宽高比 1:2.5 ~ 2.5:1

**素材规格（`sound_file`）**：
- 格式：`.mp3` / `.wav` / `.m4a` / `.aac`
- 体积 ≤ 5MB
- 时长 2–300 秒

来源：https://kling.ai/document-api/api/video/avatar.md

### 1.4 TTS

`POST /v1/audio/tts`

| 字段 | 类型 | 必填 | 默认 | 枚举/范围 |
|---|---|---|---|---|
| `text` | string | 是 | - | ≤ 1000 字符（超长报错） |
| `voice_id` | string | 是 | - | 见官方音色指南 |
| `voice_language` | string | 是 | `zh` | `zh` / `en` |
| `voice_speed` | float | 否 | `1.0` | [0.8, 2.0]，一位小数，超范围自动取整 |

响应 `data.task_result.audios[].id` 即后续 Avatar 的 `audio_id`；`audios[].url` 是 mp3 链接（**30 天后清理**）。
来源：https://kling.ai/document-api/api/video/avatar/text-to-speech.md

### 1.5 对口型（Lip Sync）

流程：先 `POST /v1/videos/identify-face` 拿 `session_id` + `face_data[].face_id`，再 `POST /v1/videos/advanced-lip-sync`。

**Step 1 — 人脸识别** `POST /v1/videos/identify-face`

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `video_id` | string | 二选一 | Kling 生成的视频 ID（**近 30 天内、时长 ≤ 60s**） |
| `video_url` | string | 二选一 | 外部视频 URL |

> `video_id` 与 `video_url` 互斥，必须恰好填一个。

**`video_url` 硬性规格**：`.mp4` / `.mov`；≤ 100MB；时长 2s–60s；分辨率 720p 或 1080p；宽高均在 512px–2160px。

响应：`data.session_id`、`data.face_data[].{face_id, face_image, start_time, end_time}`（时间单位 ms）。

**Step 2 — 对口型** `POST /v1/videos/advanced-lip-sync`

| 字段 | 类型 | 必填 | 范围/说明 |
|---|---|---|---|
| `session_id` | string | 是 | 来自 identify-face |
| `face_choose` | array | 是 | 指定要对口型的脸 |
| `face_choose[].face_id` | string | 是 | 来自 identify-face |
| `face_choose[].audio_id` | string | 二选一 | 30 天内生成，**时长 2–60 秒** |
| `face_choose[].sound_file` | string | 二选一 | `.mp3/.wav/.m4a/.aac`，≤ 5MB，时长 2–60s |
| `face_choose[].sound_start_time` | long | 是 | 音频裁剪起点（ms，相对音频起点 0'0"）；裁剪后不得短于 2s |
| `face_choose[].sound_end_time` | long | 是 | 音频裁剪终点（ms）；不得晚于音频总长；裁剪后不得短于 2s |
| `face_choose[].sound_insert_time` | long | 是 | 插入点（ms，相对视频起点）；需与该脸口型区间**重叠至少 2 秒** |
| `face_choose[].sound_volume` | float | 否 | [0, 2]，默认 1 |
| `face_choose[].original_audio_volume` | float | 否 | [0, 2]，默认 1（原视频静音时无效） |
| `watermark_info` | object | 否 | `{"enabled": boolean}` |
| `external_task_id` | string | 否 | 账号内唯一 |
| `callback_url` | string | 否 | - |

来源：https://kling.ai/document-api/api/video/lip-sync.md、https://kling.ai/document-api/api/video/lip-sync/face-detection.md

### 1.6 任务模式

- **异步**：创建返回 `data.task_id` + `data.task_status`。
- **状态枚举**：`submitted` / `processing` / `succeed` / `failed`；失败原因在 `task_status_msg`。
- **轮询**：`GET /v1/videos/avatar/image2video/{id}` 或 `GET /v1/videos/advanced-lip-sync/{id}`，`{id}` 可填 `task_id` 或 `external_task_id`（二选一）。
- **轮询间隔**：官方未给具体数值，**未确认**。建议 3–5 秒起步退避（经验值，非官方）。
- **拿结果**：Avatar 响应 `data.task_result.videos[].{id, url, watermark_url, duration}`；Lip Sync 同结构。生成物 **30 天后清理**，需立即转存。
- **扣费信息**：响应含 `final_unit_deduction`、`final_balance_deduction.{quota, list_price}`，可用于实际对账。

### 1.7 计费（Avatar / Lip Sync 相关）

来源：https://kling.ai/document-api/pricing/base/video

| 能力 | 计费类型 | 720P | 1080P |
|---|---|---|---|
| Avatar 数字人 | 按秒 | 0.4 Units（$0.056）/s | 0.8 Units（$0.112）/s |
| Avatar - TTS | 按次 | 0.05 Units（$0.007）/call | - |
| Lip Sync 对口型 | 按每 5 秒 | 0.5 Units（$0.07）/5s | - |
| Lip Sync - 人脸识别 | 按次 | 0.05 Units（$0.007）/call | - |
| Audio - Text to Audio | 按次 | 0.25 Units（$0.035）/call | - |
| Custom Voice 自定义音色 | 按次 | 0.05 Units（$0.007）/call | - |

> ⚠️ 该表为**国际站美元价**。中国站人民币价 **未确认**。
> **自定义音色**：来源 https://kling.ai/document-api/api/video/4-0/voice-customization.md
> - `POST /v1/general/custom-voices`，字段 `voice_name`（≤ 20 字符）、`voice_url`（.mp3/.wav/.mp4/.mov）、`video_id`
> - `voice_url` 与 `video_id` **必须恰好提供一个**

### 1.8 错误码

来源：https://kling.ai/document-api/api/get-started/error-codes.md

| HTTP | 服务码 | 含义 | 处理 |
|---|---|---|---|
| 401 | 1000 / 1001 / 1002 | 鉴权失败 / Authorization 为空 / 无效 | 检查 Bearer token |
| 401 | 1003 / 1004 | token 未生效 / 已过期 | JWT 场景检查 exp/nbf |
| 429 | 1101 | 账户欠费（后付费） | 充值 |
| 429 | 1102 | 资源包用尽或过期（预付费） | 购买资源包 |
| 403 | 1103 | 无权访问该 API/模型 | 核对权限 |
| 400 | 1200 / 1201 | 参数非法 | 看 message |
| 404 | 1202 / 1203 | 方法不存在 / 资源（如模型）不存在 | - |
| 400 | 1300 / 1301 | 平台策略拦截 / 内容安全审核不通过 | 改素材或文案 |
| 429 | 1302 | 请求过频（限流） | 退避重试 |
| 429 | 1303 | 并发或 QPS 超过资源包上限 | 降并发 |
| 429 | 1304 | 触发 IP 白名单策略 | 联系客服 |
| 500/503/504 | 5000 / 5001 / 5002 | 内部错误 / 服务不可用 / 超时 | 重试 |

### 1.9 并发限制

- 按账号 + 模型版本 + 资源包类型分别计算，所有 API Key 共享。
- 只在**任务创建**接口占用并发；查询接口不占用。
- 任务从 `submitted` 到结束（含失败）一直占位，结束后立即释放。
- 超限返回 `code: 1303` + `"parallel task over resource pack limit"`。
- 官方建议：指数退避（初始延迟 ≥ 1 秒）+ 任务队列。
- **系统不设 QPS 限制**。
- 来源：https://kling.ai/document-api/api/get-started/concurrency-rules.md

### 1.10 模型能力速览（数字人相关）

| 模型 | Model ID | 时长 | 分辨率 | 宽高比 |
|---|---|---|---|---|
| Kling 4.0 | `kling-4.0` | 3~30s | 720p, 1080p, 4K | 21:9, 16:9, 1:1, 9:16, 4:3, 3:4, adaptive |
| Kling 4.0 Flash | `kling-4.0-flash` | 3~20s | 720p | 同上 |
| Kling 3.0 Turbo | `kling-3.0-turbo` | 3~15s | 720p, 1080p | 16:9, 1:1, 9:16 |
| Kling 3.0 | `kling-v3` | 3~15s | 720p, 1080p, 4K | 16:9, 1:1, 9:16 |
| Kling 3.0 Omni | `kling-v3-omni` | 3~15s | 720p, 1080p, 4K | 16:9, 1:1, 9:16 |
| Kling O1 | `kling-video-o1` | 3~10s | 720p, 1080p | 16:9, 1:1, 9:16 |
| Kling 2.6 | `kling-v2-6` | 5s / 10s | 720p, 1080p | 16:9, 1:1, 9:16 |
| Kling 2.5 Turbo | `kling-v2-5-turbo` | 5s / 10s | 720p, 1080p | 16:9, 1:1, 9:16 |

Avatar / Lip Sync / Motion Control / Video-to-Audio / Text-to-Audio 支持**全部模型版本**。
来源：https://kling.ai/document-api/guides/capability-map/video.md

---

## 2. Vidu（生数科技）

**文档索引**：https://platform.vidu.com/docs/llms.txt （国际站）/ https://platform.vidu.cn/docs/llms.txt （中国站）
> 文档站是 Mintlify，**任意页面加 `.md` 后缀即可拿到纯 markdown 正文**，抓取时优先用这个方式。

### 2.1 域名与鉴权

| 环境 | 域名 |
|---|---|
| 国内 | `https://api.vidu.cn` |
| 海外 | `https://api.vidu.com` |

- **鉴权**：`Authorization: Token <API_KEY>`（注意是 `Token` 前缀，不是 `Bearer`）
- ⚠️ 文档中**个别页面误写为 `Bearer`**（如 Q4 reference2video 的查询接口说明），但请求示例统一是 `Token`。**以 `Token` 为准**。
- API Key 格式：`vda_xxx`（S2 流式接口文档中出现）。
- 来源：https://platform.vidu.cn/vidu-stream/doc/s2-avatar/async/introduction

### 2.2 端点一览

| 功能 | 方法 | 路径 |
|---|---|---|
| 参考生视频（Q4） | POST | `/ent/v2/reference2video` |
| 图生视频 | POST | `/ent/v2/img2video` |
| 文生视频 | POST | `/ent/v2/txt2video` |
| 首尾帧生视频 | POST | `/ent/v2/startend2video` |
| **对口型 Lip Sync** | POST | `/ent/v2/lip-sync` |
| **数字人视频（Vidu S2 非实时版）** | POST | `/ent/s_avatar/offline` |
| 数字人设资产（创建/查询/删除/列表） | POST/GET/DELETE | `/live/v1/avatars` |
| **TTS 语音合成** | POST | `/ent/v2/audio-tts` |
| 声音克隆 | POST | `/ent/v2/audio-clone` |
| 图片生成（文生图/参考生图/图片编辑） | POST | `/ent/v2/reference2image` |
| **查询任务状态与生成物** | GET | `/ent/v2/tasks/{id}/creations` |
| 查询任务列表 | GET | `/ent/v2/tasks` |
| 取消任务 | POST | `/ent/v2/tasks/{id}/cancel` |
| **查询账户余额** | GET | `/ent/v2/credits` |
| 主体库管理 | — | 见 `/ent/v2/subjects` |

来源：https://platform.vidu.cn/docs/llms.txt

### 2.3 参考生视频（Q4 Preview）完整字段

`POST https://api.vidu.com/ent/v2/reference2video`

| 字段 | 类型 | 必填 | 默认 | 取值/范围 | 说明 |
|---|---|---|---|---|---|
| `model` | string | 是 | - | `viduq4-preview` | 模型名 |
| `prompt` | string | 是 | - | ≤ 20000 字符 | 用 `[@subjects_name]` 引用主体（Q4 暂不支持主体调用方式） |
| `images` | array | 是 | - | 1–15 张（Q4） | 参考图；支持 base64 或 URL |
| `sounds` | array | 否 | - | 0–3 个 | 参考音频 |
| `audio` | boolean | 否 | `true` | `true`/`false` | 是否开启音视频同出 |
| `duration` | integer | 否 | `5` | **3–16** | 视频时长（秒） |
| `aspect_ratio` | string | 否 | `16:9` | `1:1` / `9:16` / `16:9` / `3:4` / `4:3` | - |
| `resolution` | string | 否 | `720p` | `540p` / `720p` / `1080p` / `2K` / `4K` | - |
| `seed` | integer | 否 | `0` | 0 = 随机 | - |
| `payload` | string | 否 | - | ≤ 1048576 字符 | 透传 |
| `callback_url` | string | 否 | - | - | 回调（POST），带签名校验 |

**素材传参**：
- `images`：支持 **base64 或 URL**。格式 png / jpeg / jpg / webp。**HTTP 请求体不得超过 20MB**。base64 必须带 Content-Type 前缀，如 `data:image/png;base64,{base64_encode}`。
- `sounds`：格式 **mp3**；单个音频时长 **3–12s**；单个文件 ≤ 50MB；请求体同样 ≤ 20MB；base64 前缀如 `data:video/mp3;base64,{base64_encode}`（文档原文即如此，注意是 `video/mp3` 不是 `audio/mp3`）。

来源：https://platform.vidu.com/docs/api-reference/video-models/vidu-q4-preview/reference-to-video.md

### 2.4 对口型（Lip Sync）

`POST https://api.vidu.cn/ent/v2/lip-sync`

| 字段 | 类型 | 必填 | 取值/范围 | 说明 |
|---|---|---|---|---|
| `video_url` | string | **是** | 见下 | 原视频 URL |
| `audio_url` | string | 否 | 见下 | 音频 URL；与 `text` 同时传时以本字段为准 |
| `text` | string | 否 | 4–2000 字符（2–1000 汉字或 4–2000 英文） | 播报文本；用 `#x#` 标记停顿（x 秒，[0.01, 99.99]，不可连续用） |
| `speed` | number | 否 | [0.5, 2]，默认 1.0 | 语速，**仅文字生成时生效** |
| `voice_id` | string | 否 | - | 音色 ID，**仅文字生成时生效** |
| `ref_photo_url` | string | 否 | jpg/jpeg/png/bmp/webp，单边 192–4096px，≤ 10MB | 指定视频中哪张脸做口型目标；不传则默认取首个有人脸画面中人脸占比最大者 |
| `volume` | integer | 否 | 0–10，默认 0 | 音量，**仅文字生成时生效** |
| `callback_url` | string | 否 | - | 回调 |

**`video_url` 硬性规格**：格式 mp4 / mov / avi；**时长 1–600 秒（建议 10–120s）**；**≤ 5GB**；**单边像素 360p–4096p**；**编码必须 H.264**（否则需自行转换）；内容免涉肖像权；真人出镜（卡通需五官比例接近真人），人脸说话时正对镜头、水平转 ≤ 45°、俯仰 ≤ 15°。

**`audio_url` 硬性规格**：格式 wav / mp3 / wma / m4a / aac / ogg；**时长 > 1s 且 < 600s**；**≤ 100MB**。

来源：https://platform.vidu.cn/docs/api-reference/solutions/general/lip-sync.md

### 2.5 数字人视频（Vidu S2 非实时版 / offline）

`POST https://{host}/ent/s_avatar/offline`

| 字段 | 类型 | 必填 | 取值/范围 | 说明 |
|---|---|---|---|---|
| `model` | string | 否 | 默认 `vidu-s2` | - |
| `image` | string | **是** | URL 或 base64（**带 MIME 前缀**） | **仅 1 张单人图**，全身/半身均可 |
| `audio` | string | 条件 | URL 或 base64 | 与 `text` **至少传一个**；都传以 `audio` 为准 |
| `text` | string | 条件 | UTF-8，≤ 10000 字符 | 与 `audio` 至少传一个；传 `text` 由系统合成语音 |
| `voice` | string | 否 | 见音色列表 | **仅 text 模式生效** |
| `timeline` | string | 否 | 序列化后的 ActionContent JSON 字符串 | 动作时间轴；不传则系统按音频自动生成 |
| `resolution` | string | 否 | `720P`（默认）/ `1080P` / `2K` | - |
| `callback_url` | string | 否 | - | 回调 |
| `payload` | string | 否 | JSON 字符串 | 透传 |
| `watermark` | bool | 否 | 默认 `true`（加水印）；传 `false` 才不加 | - |
| `wm_position` | enum | 否 | `top_left` / `top_right` / `bottom_left` / `bottom_right`（默认 `bottom_right`） | 仅控制「内容由 AI 生成」标识位置；**Vidu 品牌水印固定右下角不受影响** |
| `wm_url` | string | 否 | - | 自定义水印图 |

**素材三种形式**（`image`/`audio` 通用，任选其一，不能混写在同一字段）：
1. 公网 URL（服务端需可访问，失败返回 `ImageDownloadFailure`）
2. base64（**必须含 MIME 前缀**，如 `data:image/png;base64,{base64_encode}`）；请求体有大小上限，大文件建议用 URL
3. `ssupload:?id=<素材ID>`（先通过图片上传接口拿到素材 ID）

**`image` 人脸/人体检测不通过会导致任务失败**，对应错误码 `ImageCheckBodyJointsFailed` / `ImageCheckFaceFailed` / `ImageObjectsUndetected`。

**`timeline` 结构**：`actions[].time_range` 必须是**含 2 个 uint32 的数组**（开始秒、结束秒），建议动作间隔 ≥ 5 秒。注意 `timeline` 是**序列化后的 JSON 字符串**，不是 JSON 对象。

来源：https://platform.vidu.cn/vidu-stream/doc/s2-avatar/async/parameters

### 2.6 数字人设资产（图片上传）

`POST /live/v1/avatars` → `GET /live/v1/avatars/{id}` / `DELETE` / `GET`（分页）

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `image_uri` | string | 是 | **仅 1 张【单人】图**，支持 URL 和 base64；格式 PNG/JPG/JPEG/WEBP；**≤ 50MB**；base64 decode 后 **< 20M**，需带 Content-Type 前缀 |
| `name` | string | 否 | 展示名 |

响应：`id`（可作为 `avatar.id` 传入）、`image_uri`、`name`、`status`、`created_at`、`updated_at`。

**status 枚举**：`created`(1) 已创建等待生成描述 / `processing`(6) 生成描述中 / `success`(11) 生成成功 / `failed`(12) 生成失败（终态需重建）。

> ⚠️ **图片在 90 天后自动删除。**
> 来源：https://platform.vidu.cn/vidu-stream/doc/image-upload

### 2.7 任务模式

- **异步**：创建返回 `task_id` + `state`。
- **状态枚举（5 个）**：`created` / `queueing` / `processing`（中间态，继续轮询）→ `success` / `failed`（终态）。**必须实现 failed 分支**，读 `err_code` 与 `err_msg`。
- **轮询端点**：`GET /ent/v2/tasks/{task_id}/creations`
- **轮询间隔建议**：**3–5 秒起步并逐步退避，不要低于 2 秒**，否则可能触发 `TooManyRequests`。
- **出片耗时**：S2 非实时版实测 **40 秒 ~ 2 分钟**，建议总超时 **5 分钟**。
- ⚠️ **不要用 `progress` 判断任务是否卡死** —— 它阶梯式上升并长时间停在 **99**，只有进入 `success`/`failed` 才变 100。
- **拿视频**：`state=success` 后读 `creations[].url`；`cover_url` 是封面；`watermarked_url` 是带水印版。**均 24 小时有效期**，需自行转存。提前读可能拿到空数组。
- **余额查询**：`GET /ent/v2/credits`，返回 `remaining_credits[]`（含 `type`/`credit_remain`/`concurrency_limit`/`current_concurrency`/`queue_count`）与 `packages[]`。
- **取消任务**：`POST /ent/v2/tasks/{id}/cancel`

### 2.7b S2 offline 专用计费与扣费时机（重要）

- **按视频时长计费，每秒 1 积分（¥0.03125）**，时长按**输入音频实际时长向上取整**；传 `text` 时按合成语音时长计费（约 **2–3 个字/秒**）。
- ⚠️ **余额低于 45 积分（约 ¥1.4）就无法发起任务** —— 适配器做余额预检时要用这个阈值，不是 0。
- **积分扣除时机**：创建接口只做**余额预检，不扣积分**；任务进入排队时按预估时长**一次性预扣**；任务失败或未产出生成物时，未实际消耗的部分**自动退还**；最终以查询接口返回的 `credits` 为准（`failed` 时为 0）。
- 创建接口的响应**不含积分消耗**，也不代表视频已生成。

### 2.8 回调签名（HMAC）

回调请求头：

| 请求头 | 说明 |
|---|---|
| `Date` | GMT 格式，如 `Tue, 06 May 2025 12:09:42 GMT` |
| `x-request-nonce` | 随机串，防重放 |
| `X-HMAC-SIGNED-HEADERS` | 参与签名的头列表，分号分隔，如 `Date;x-request-nonce` |
| `X-HMAC-SIGNATURE` | 最终签名 |

签名参数：`secret_key`（创建任务用的 token）、`http_method`（大写 POST）、`http_uri`（路径，必以 `/` 开头）、`canonical_query_string`、`access_key`（固定 `vidu`）、`Date`、`signed_headers_string`（按 `X-HMAC-SIGNED-HEADERS` 顺序拼 `Key:Value\n` 多行串，末尾保留换行）。

**算法**：HMAC-SHA256。`success` / `failed` 回调发送失败会重试，**最多投递 4 次**（首次 + 最多 3 次重试，重试间隔 3s / 5s / 10s）。**业务侧必须校验签名后再信任回调内容。**

来源：https://platform.vidu.cn/docs/api-reference/other-documentation/callback-signature.md

### 2.9 计费（积分制）

- **1 积分 = ¥0.03125**
- 充值套餐：¥500 → 16,000 积分；¥1000 → 32,000；¥2000 → 64,000；¥5000 → 160,000；¥20000 → 640,000。有效期 1 年，并发 ≤ 5。
- **生成失败不扣积分**（含内容审核拒绝导致的失败）。

**Vidu S2 实时数字人费率**：

| 能力 | 费率 |
|---|---|
| Avatar 实时版 | 1.5 积分/秒 |
| Avatar 组件版 | 1 积分/秒 |
| **Avatar 非实时版（offline）** | **1 积分/秒** |
| Editing 编辑版 | 1 积分/秒 |
| 声音克隆 | 前 10 个免费，超出 899 积分/个（¥28/个） |
| 语音合成 | 10 积分 / 500 字符 |
| 声音克隆（音频生成模块） | 300 积分/音色 |

**Lip Sync**：按对口型视频时长计费，**每 5 秒扣 20 积分**。

**视频生成（Q4 preview 参考/图生视频）**：3–16s，4K = 78 积分/秒、2K = 38、1080p = 24、720p = 19、540p = 9。

**并发**：免费 5 个并发位；额外并发 416,000 积分/月（¥13,000/月）。超并发返回 `QuotaExceeded`。

来源：https://platform.vidu.com/docs/overview/pricing.md、https://platform.vidu.com/docs/terms-and-policies/usage-and-limits.md

### 2.10 错误码（常见）

来源：https://platform.vidu.com/docs/api-reference/other-documentation/error-codes.md

| 错误码 | 含义 | 建议 |
|---|---|---|
| `Unauthorized` | 未鉴权 | 检查 Token |
| `Forbidden` | 无权限 | - |
| `CreditInsufficient` | 积分不足 | 充值 |
| `QuotaExceeded` | 并发超限 | 降并发 / 提额度 |
| `TooManyRequests` | 请求过频 | 退避（轮询别低于 2s） |
| `TaskPromptPolicyViolation` | prompt 触发风控 | 改文案 |
| `AuditSubmitIllegal` | 输入未过安全审核 | 换素材 |
| `ImageDownloadFailure` | 图片 URL 下载失败 | 检查链接 |
| `ImageFormatInvalid` | 图片格式不符 | 改格式 |
| `ImageSizeInvalid` | 图片过大/过小 | 调整尺寸 |
| `ImageCheckFaceFailed` | 人脸检测失败 | 换正面清晰单人图 |
| `ImageCheckBodyJointsFailed` | 人体检测失败 | 换关键部位可见的图 |
| `ImageObjectsUndetected` | 人体/面部遮挡严重 | 重传 |
| `PageSizeOutOfRange` | 图片规格不符（说明：图片 ≤ 50MB，jpg/jpeg/png/webp，宽高比 < 1:4 或 > 4:1） | 调整 |
| `FieldLacking` / `FieldInvalid` / `FieldUnwanted` | 字段缺失/非法/多余 | 看 message |
| `ModelUnavailable` | 模型不可用 | 换模型重试 |
| `TaskNotFound` | task_id 不存在 | - |
| `InternalServiceFailure` | 内部错误 | 重试 |
| `SystemThrottling` | 资源超限 | 退避 |

### 2.11 TTS 语音合成

`POST /ent/v2/audio-tts`（**注意是 `audio-tts`，不是 `tts`**）

| 字段 | 类型 | 必填 | 取值/范围 | 说明 |
|---|---|---|---|---|
| `text` | string | 是 | **< 10000 字符** | 换行标记段落；停顿用 `<#x#>`（x 秒，[0.01, 99.99]，最多两位小数，不可连续使用），如 `Hello<#2#>I am vidu` |
| `voice_setting_voice_id` | string | 是 | 见音色列表 | 音色 ID |
| `voice_setting_speed` | number | 否 | [0.5, 2]，默认 1.0 | 语速 |
| `voice_setting_volume` | integer | 否 | 0–10，默认 0 | 音量 |
| `voice_setting_pitch` | integer | 否 | **[-12, 12]**，默认 0 | 音调，0 = 原声 |
| `voice_setting_emotion` | string | 否 | `happy` / `sad` / `angry` / `fearful` / `disgusted` / `surprised` / `calm` | 模型会自动按文本匹配情感，一般无需手动指定 |
| `pronunciation_dict_tone` | array | 否 | 多音字注音 | 中文声调用数字：1-4 为四声，5 为轻声。例：`["Yan Shaofei/(yan4)(shao3)(fei1)", "omg/oh my god"]` |
| `payload` | string | 否 | ≤ 1048576 字符 | 透传 |

**响应**：`{ task_id, state, file_url, credits, payload, created_at }`，状态为 `queueing` / `success` / `failed`。
> 文档标注「此端点为**同步端点**，不需要回调」——但仍返回 `task_id`，音频地址在 `file_url`。
> 来源：https://platform.vidu.com/docs/api-reference/audio-generation/text-to-speech.md

### 2.12 图片生成

`POST /ent/v2/reference2image`

| 字段 | 类型 | 必填 | 取值/范围 | 说明 |
|---|---|---|---|---|
| `model` | string | 是 | `viduq2` / `viduq1` | `viduq2` 支持文生图/图片编辑/参考生图；`viduq1` 仅参考生图 |
| `images` | array | 否 | viduq2: 0–7 张；viduq1: 1–7 张 | 参考图；base64 或 URL |
| `prompt` | string | 是 | ≤ 2000 字符 | viduq2 不传图时走文生图 |
| `seed` | integer | 否 | 0 = 随机 | - |
| `aspect_ratio` | string | 否 | viduq1: `16:9`/`9:16`/`1:1`/`3:4`/`4:3`；viduq2 额外支持 `21:9`/`2:3`/`3:2`/`auto` | 默认 `16:9` |
| `resolution` | string | 否 | viduq1: `1080p`；viduq2: `1080p`/`2K`/`4K` | 默认 `1080p` |
| `callback_url` / `payload` | string | 否 | - | 同上 |

**图片规格**：png / jpeg / jpg / webp；**像素不小于 128×128**；**宽高比 < 1:4 或 > 4:1**（即不能太极端）；**单张 ≤ 50MB**；**HTTP 请求体 ≤ 20MB**；base64 需带 Content-Type 前缀。

> 来源：https://platform.vidu.com/docs/api-reference/image-generation.md

### 2.13 声音克隆

`POST /ent/v2/audio-clone`

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `audio_url` | string | 是 | 原始音频 URL；格式 mp3/m4a/wav；**≥ 10 秒且 ≤ 5 分钟**；**≤ 20MB**；内容须无版权问题 |
| `voice_id` | string | 是 | 自定义音色 ID，长度 **[8, 256]**；首字符须为英文字母；允许数字/字母/连字符/下划线；**末字符不能是 `-` `_` `*`**；不可与已有 ID 重复 |
| `prompt_audio_url` | string | 否 | 提升相似度的样本音频；格式同上；**时长 < 8 秒**；≤ 20MB |
| `prompt_text` | string | 否 | 与样本音频完全一致的文本，须以标点结尾 |
| `text` | string | 是 | 试听文本，≤ 1000 字符（**试听也按字符数计费**） |
| `payload` | string | 否 | 透传，≤ 1048576 字符 |

**关键**：快速克隆出的音色是临时的，需在 **168 小时（7 天）内**调用 TTS 端点使用该 voice_id，逾期删除且积分不退。

来源：https://platform.vidu.com/docs/api-reference/audio-generation/voice-clone.md

---

## 3. HeyGen

**文档索引**：https://developers.heygen.com/llms.txt （任意页加 `.md` 得纯正文）
**旧站**：docs.heygen.com 仍可访问，但内容已迁移到 developers.heygen.com。

### 3.1 鉴权与域名

- **Base URL**：`https://api.heygen.com`
- **Header**：`X-Api-Key: <HEYGEN_API_KEY>`（也声明支持 `BearerAuth`）
- 自检：`GET /v3/users/me`
- 来源：https://developers.heygen.com/docs/quick-start.md

### 3.2 端点一览

| 功能 | 方法 | 路径 |
|---|---|---|
| **创建数字人视频（Application API）** | POST | `/v3/videos` |
| **创建数字人视频（Model API，Avatar 6）** | POST | `/v3/models/avatars` |
| 查询视频 | GET | `/v3/videos/{video_id}` |
| 查询 Model API 视频 | GET | `/v3/models/videos/{video_id}` |
| 列出视频 | GET | `/v3/videos` |
| 删除视频 | DELETE | `/v3/videos/{video_id}` |
| 列出形象 look | GET | `/v3/avatars/looks` |
| 查询单个 look | GET | `/v3/avatars/looks/{look_id}` |
| 列出音色 | GET | `/v3/models/audio/voices` |
| **TTS 生成语音** | POST | `/v3/models/audio/tts` |
| 语音转语音 | POST | `/v3/models/audio/sts` |
| 创建/重训声音 | POST | `/v3/models/audio/voices` |
| **上传素材** | POST | `/v3/assets` |
| 创建对口型 | POST | `/v3/lipsyncs` |
| 视频翻译 | POST | `/v3/video-translations` |
| 批量创建视频 | POST | `/v3/videos/batches` |
| 注册 Webhook 端点 | POST | `/v3/webhooks/endpoints` |

来源：https://developers.heygen.com/docs/reference/create-video.md

### 3.3 创建视频（`POST /v3/videos`）必填字段

| 字段 | 类型 | 必填 | 默认 | 取值/范围 | 说明 |
|---|---|---|---|---|---|
| `type` | string | 是 | - | `avatar` / `image` / `cinematic_avatar` / `studio` | 视频类型 |
| `avatar_id` | string | `avatar` 类型必填 | - | - | 形象 look 的 `id` |
| `script` | string | 与 `voice_id` 配对 | - | - | 口播文本；**与 `audio_url`/`audio_asset_id` 互斥** |
| `voice_id` | string | 否 | - | - | 不传则用形象默认音色 |
| `audio_url` | string | 否 | - | - | 音频 URL；与 `script` 互斥 |
| `audio_asset_id` | string | 否 | - | - | 上传素材的 asset_id；与 `script` 互斥 |
| `title` | string | 否 | - | - | 标题 |
| `resolution` | string | 否 | `720p` | `720p` / `1080p` / `2k` / `4k` | `2k` 仅 Avatar 6，`4k` 仅 Avatar III 数字孪生与 studio |
| `aspect_ratio` | string | 否 | `16:9` | `16:9` / `9:16` / `4:5` / `5:4` / `1:1` / `auto` | `auto` 匹配源比例，读不到则回落 `16:9` |
| `output_format` | string | 否 | `mp4` | `mp4` / `webm` | `webm` = 透明背景（需形象支持 matting，且此时不允许传 `background`） |
| `engine` | object | 否 | Avatar IV | `{"type": "avatar_iv"\|"avatar_v"\|"avatar_iii"\|"heygen-avatar-6"\|"heygen-avatar-6-turbo"}` | 渲染引擎 |
| `engine.reference_look_id` | string | 否 | - | - | 换装 look |
| `engine.motion_expressiveness` | string | 否 | - | `default` / `less` | Avatar 6 上生效 |
| `motion_prompt` | string | 否 | - | - | 动作描述；**Avatar IV 拒绝该字段**；数字孪生上仅 Avatar 6 与 Avatar V 支持 |
| `voice_settings` | object | 否 | - | - | `{speed, pitch, volume, locale, engine_settings}`；`engine_settings.engine_type = elevenlabs` 时有 `similarity_boost` / `stability` / `style` / `use_speaker_boost` |
| `background` | object | 否 | - | - | `{value, url, asset_id}` |
| `remove_background` | boolean | 否 | - | - | 需形象开启 matting |
| `caption` | object | 否 | - | - | `{"file_format":"srt"}`；加 `"style":"default"` 额外烧录字幕版 |
| `callback_url` | string | 否 | - | - | 完成/失败时 POST |
| `callback_id` | string | 否 | - | - | 自定义回传标识 |
| `output_upload` | object | 否 | - | - | `{video:{url,headers}, captions:{...}, thumbnail:{...}}` |
| `watermark` | object | 否 | - | - | `{image:{type,url}, scale, opacity, placement:{position,offset_x,offset_y}}` |
| `folder_id` | string | 否 | - | - | - |
| `brand_glossary_id` | string | 否 | - | - | - |
| `service_tier` | string | 否 | `default` | `default` / `fast` | `fast` 最高 2.5× 提速，**按 2× 单价计费**，仅 Avatar 6（1080p/2K） |

⚠️ `caption` 在 v3 是**对象**。写 `caption: true` 或 `enable_caption`（v2 写法）会报 `invalid_parameter`（"Extra inputs are not permitted"）。

### 3.4 渲染引擎对照

| 引擎 | `engine.type` | 说明 |
|---|---|---|
| Avatar 6 | `heygen-avatar-6` / `heygen-avatar-6-turbo` | 最新，默认推荐；支持 `motion_prompt`、`motion_expressiveness` |
| Avatar IV | `avatar_iv` | **不传 `engine` 时的默认引擎**，兼容面最广 |
| Avatar V | `avatar_v` | 质量更高，交叉参考驱动 |
| Avatar III | `avatar_iii` | 专用 photo-to-video 流程，支持 `4k` |

> 请求某个引擎前，先查 look 的 `supported_api_engines` 数组（`GET /v3/avatars/looks/{look_id}`），不在列表里的引擎会被拒。

### 3.5 Avatar 6 Model API（`POST /v3/models/avatars`）

适合「一张照片 + 一段录音」直接出数字人视频，不需要预先在 HeyGen 后台建形象。**提交返回 HTTP 202**。

```json
{
  "model": "heygen-avatar-6",
  "reference_images": [{ "type": "url", "url": "https://example.com/photo.jpg" }],
  "audio": { "type": "url", "url": "https://example.com/speech.wav" }
}
```

| 字段 | 类型 | 必填 | 默认 | 说明 |
|---|---|---|---|---|
| `model` | string | 是 | - | `heygen-avatar-6` 或 `heygen-avatar-6-turbo` |
| `reference_images` | array | 至少一个 | - | 参考图，**一张** |
| `reference_videos` | array | 至少一个 | - | 参考视频，**至少 2 秒**（不足 2 秒返回 400 `invalid_parameter`，`param: reference_videos`） |
| `audio` | asset | 是 | - | 驱动语音，**视频时长 = 音频时长** |
| `resolution` | enum | 否 | `1080p` | `1080p` 或 `2k` |
| `motion_prompt` | string | 否 | - | 手势/表情/姿态/镜头，**≤ 1200 字符**；与 `motion_expressiveness` 冲突时优先 |
| `motion_expressiveness` | enum | 否 | `default` | `default` 或 `less`（更少更小的手势、更平静的表情） |
| `output_width` / `output_height` | integer | 否 | - | 精确尺寸，**必须成对设置、且为偶数**；不设则按 `resolution` + 参考图比例 |
| `service_tier` | enum | 否 | `default` | `fast`（Avatar 6 专属） |
| `callback_url` | string | 否 | - | HTTPS 完成通知 |
| `callback_id` | string | 否 | - | ≤ 256 字符，回调时带回 |

**素材三种传法（明确）**：
```json
{ "type": "url",      "url": "https://example.com/photo.jpg" }
{ "type": "asset_id", "asset_id": "ASSET_ID" }
{ "type": "base64",   "media_type": "image/jpeg", "data": "<base64>" }
```
→ base64 格式**已确认**：用 `{type, media_type, data}` 三字段结构，**不带 `data:` 前缀**。

**输出尺寸（不设 output_width/height 时，跟随参考图宽高比）**：

| `resolution` | 短边 | 16:9 参考 | 9:16 参考 |
|---|---|---|---|
| `1080p` | 1080 px | 1920 × 1080 | 1080 × 1920 |
| `2k` | 1620 px | 2880 × 1620 | 1620 × 2880 |

**参考素材限制**：URL 与 base64 输入 —— 视频 ≤ 50MB，图片 ≤ 32MB。更大的参考视频（≤ 200MB）需用 direct upload 拿 `asset_id`。

**取结果**：`GET /v3/models/videos/{video_id}` → `{data:{video_id, status, video_url, duration, width, height, aspect_ratio}}`。
状态：`pending` / `processing` → `completed` / `failed` / `cancelled`。`video_url` 是签名链接，**再轮询可刷新**。

**`failure_code` 枚举**：

| failure_code | 含义 |
|---|---|
| `generation_failed` | 渲染未完成，重试 |
| `generation_cancelled` | 任务已取消 |
| `moderation_rejected` | 语音或参考素材违反内容政策，换素材 |

**三种真人渲染路径**（数字人适配层的关键决策）：

| 方式 | 可用范围 | 需授权 | 需形象位 |
|---|---|---|---|
| HeyGen avatar（公共形象 / 走 consent flow 建的数字孪生） | 所有工作区 | HeyGen consent 流程处理 | 数字孪生需要 |
| **Photo reference**（照片生成动作） | 所有工作区 | **无需协议** | 不需要 |
| **Video reference**（保留本人手势习惯，最像） | **仅 Enterprise** | 本人需先向 HeyGen 验证同意 | 不需要 |

- 无 video-reference 权限的工作区提交真人参考视频 → **422 `realistic_human_reference_not_allowed`**。
- 动画 / 插画角色的参考视频在所有工作区都可用。

来源：https://developers.heygen.com/docs/models/avatar-6.md

### 3.6 素材传参与规格

**三种传法**：公网 URL、`asset_id`（先上传）、base64（`{type:"base64", media_type, data}`）。

**`POST /v3/assets` 上传**（multipart/form-data，字段名 `file`）：

| 文件类型 | 支持格式 | 最大体积 |
|---|---|---|
| Image | PNG, JPEG | **32 MB** |
| Video | MP4, WebM | 50 MB |
| Audio | MP3, WAV | 50 MB |
| Document | PDF | 50 MB |
| Subtitles | SRT | 50 MB |

超过上限改用直传 S3（响应返回 `max_bytes`）。每个文件上传后会过内容策略，被拦截的文件会被删除。

**直接传给 `/v3/videos` 的资源限制**：

| 资源类型 | 支持格式 | 最大体积 | 最大分辨率 |
|---|---|---|---|
| Video | MP4, WebM | 100 MB | < 2K |
| Image | JPG, PNG | 50 MB | < 2K |
| Audio | WAV, MP3 | 50 MB | — |

- 资源 URL 必须**公网可访问**（不能需要鉴权）
- 扩展名必须与真实格式一致
- 文件不能损坏

**Avatar 输入**：脚本文本 ≤ 5,000 字符；音频 ≤ 10 分钟（600 秒）。

**输出视频规格**：
- 帧率：含形象的视频 **25 fps**
- 分辨率：宽高各在 **128–4096 px** 之间；`avatar`/`image`/`cinematic_avatar` 默认 720p，`studio` 默认 1080p
- 宽高比：`16:9`（默认）/ `9:16` / `4:5` / `5:4` / `1:1` / `auto`；`cinematic_avatar` 只支持 `16:9` / `9:16` / `1:1`
- 每视频最多 **50 个场景**；**每场景最长 30 分钟**（`avatar`/`image` 单场景请求即整片上限 30 分钟）

来源：https://developers.heygen.com/docs/upload-assets.md、https://developers.heygen.com/docs/usage-limits.md

### 3.7 任务模式

- **异步**：创建返回 `data.video_id` + `data.status`。
- **状态枚举**：`pending` → `completed` / `failed` / `cancelled`。
- **轮询端点**：`GET /v3/videos/{video_id}`（Model API 用 `GET /v3/models/videos/{video_id}`）。
- **轮询间隔**：官方示例用 `time.sleep(10)`，**建议 10 秒**。
- **拿结果**：`data.video_url`、`thumbnail_url`、`gif_url`、`duration`；请求字幕时另有 `captioned_video_url` 与 `subtitle_url`。
- ⚠️ 这些是**预签名 URL，有效期有限**，需及时下载或重新获取新链接。
- **失败信息**：`failure_code` + `failure_message`。
- **Webhook**：传 `callback_url`，或注册 `POST /v3/webhooks/endpoints` 并订阅 `avatar_video.success` / `avatar_video.fail`。

来源：https://developers.heygen.com/docs/reference/get-video.md

### 3.8 并发与限流

| 套餐 | 内置并发 | Burst |
|---|---|---|
| Pay-As-You-Go | 10 | - |
| Enterprise | 20 | 每类型最多 +50，超出部分按合同价 **1.5×** 计费 |

- 超出返回 `429 Too Many Requests` + `Retry-After` 头。
- **按端点类型的请求频率**（付费/订阅档）：

| 端点类型 | 付费/订阅 | Enterprise |
|---|---|---|
| Read（列表类） | 300/min | 1,000/min |
| Write（`POST /v3/videos`） | 10/s | 30/s |
| Heavy（`POST /v3/assets`） | 30/min | 120/min |
| 状态轮询 | 500/min，且 600/min/IP | 1,500/min，1,800/min/IP |

- 固定限速（所有套餐相同）：`POST /v3/videos/batches` 30/min；`POST /v3/models/audio/tts` 30/min；`POST /v3/hyperframes/renders` 5/s 等。

来源：https://developers.heygen.com/docs/usage-limits.md

### 3.9 错误码

统一响应体：`{ "error": { "code", "message", "doc_url", "request_id", "param"? } }`。
`X-HeyGen-Request-Id` 响应头每次都有。

| code | HTTP | 含义 |
|---|---|---|
| `unauthorized` | 401 | 鉴权失败，检查 `X-Api-Key` |
| `forbidden` / `api_key_required` / `insufficient_api_key_scope` | 403 | 权限不足 |
| `invalid_parameter` | 400 | 参数非法/缺失/格式错，`param` 指明字段 |
| `download_failed` | 400 | 提供的 URL 无法下载（视频/图片/音频等） |
| `content_policy_violation` | 400 | 违反内容政策 |
| `insufficient_credit` | 402 | 积分不足（message 含已有/需要积分数） |
| `subscription_required` | 402 | 试用额度用尽且不允许充值 |
| `video_not_found` | 404 | 找不到视频/草稿/翻译 |
| `avatar_not_found` | 404 | 找不到形象 |
| `asset_not_found` | 404 | 找不到素材（可能已删或未传完） |
| `rate_limit_exceeded` | 429 | 请求过频，指数退避并读 `Retry-After` |
| `voice_not_usable` | 403 | 音色不可用 |
| `encryption_setup_pending` | 409 | 加密未配置完成 |

来源：https://developers.heygen.com/docs/error-codes.md

### 3.10 计费

- 按 **credit** 计费（credit 包），不是按秒。
- `service_tier: "fast"` 按 **2× 默认单价** 计费。
- 官方自助定价页需登录查看：`https://platform.heygen.com/pricing`（Per-operation API pricing and credit packs）。
- ⚠️ **具体每分钟/每 credit 单价未确认**（需登录）。
- 企业合同价不公开。

---

## 4. D-ID

**文档索引**：https://docs.d-id.com/reference/get-started
**SDK**：https://sdk.d-id.com/

### 4.1 鉴权与域名

- **Base URL**：`https://api.d-id.com`
- **Header**：`Authorization: Basic <API_USERNAME:API_PASSWORD>`
  - Key 在 studio account-settings 页生成，是「用户名:密码」对，**不是** 裸 token。实际请求中通常直接写 `Authorization: Basic <YOUR KEY>`。
- ⚠️ 请求示例里的 `authorization: Basic ••••` 表示已 base64 编码的凭据。适配器请按 `Basic base64(user:pass)` 生成。

来源：https://docs.d-id.com/reference/get-started

### 4.2 端点一览

| 能力 | 方法 | 路径 |
|---|---|---|
| **V2 照片数字人（Talks）** | POST | `/talks` |
| Talks 查询 | GET | `/talks/{id}` |
| **V4 表情数字人（Expressives）** | POST | `/expressives` |
| Expressives 查询 | GET | `/expressives/{id}` |
| 表情形象+情感列表 | GET | `/expressives/avatars` |
| **V3 Instant Avatar（自建形象）** | POST | `/scenes/avatars` |
| Instant Avatar 查询 | GET | `/scenes/avatars/{id}` |
| **V3 场景出片（用 Instant Avatar）** | POST | `/scenes` |
| Scenes 查询 | GET | `/scenes/{id}` |
| V3 Pro Avatar（CLIP） | POST | `/clips` |
| Clips 查询 | GET | `/clips/{id}` |
| 形象列表（Clips） | GET | `/clips/presenters` |
| 视频翻译 | POST | `/translations` |
| 授权同意书（Instant Avatar 必需） | POST | `/consents`、POST `/consents/{id}` | 
| 实时 Agent 会话 | POST | `/agents` |

来源：https://docs.d-id.com/reference/get-started

### 4.3 V2 照片数字人（`POST /talks`）

| 字段 | 类型 | 必填 | 取值/范围 | 说明 |
|---|---|---|---|---|
| `source_url` | string | 是 | 正则 `(https\|s3):.*\.(?:jpg\|jpeg\|png\|JPG\|JPEG\|PNG)` | 源图片 URL，或 studio 提供的演员 ID |
| `script` | object | 是 | `TextScript3 \| AudioScript3` | 口播内容，见下 |
| `config` | object | 否 | - | 高级配置（stitch / logo / result_format / driver_expressions 等） |
| `name` | string | 否 | - | 视频名 |
| `webhook` | string | 否 | 正则 `^(?:https):\/\/[\S]+$` | 空值则不触发 |
| `user_data` | string | 否 | 长度 1–1000，`^(?!\s*$).+$` | 自定义数据，回写到响应与 webhook |
| `result_url` | string | 否 | 正则 `(https\|s3):\/\/.+` | 成品存储位置，不填用默认 |

**script 对象（TextScript3）**：
```json
{ "type": "text", "input": "Hello world!",
  "provider": { "type": "microsoft", "voice_id": "en-US-JennyNeural",
                "voice_config": { "style": "Cheerful" } } }
```
- `type`：`text` 或 `audio`
- `type=text`：`input` 为文本；`provider.type` 可为 `microsoft` / `elevenlabs` 等；`provider.voice_id` 为音色 ID；`provider.voice_config.style` 为情感风格
- `type=audio`：`audio_url` 指向音频文件 URL

**Header 扩展**：`x-api-key-external` —— 传自己的 ElevenLabs API key（仅 IVC 音色），走自己配额，格式如 `{"elevenlabs": "ABCDEFGH123456"}`。

**config 完整字段（TalksConfig，OpenAPI 定义）**：

| 字段 | 类型 | 说明 |
|---|---|---|
| `stitch` | boolean | 把动画结果**贴回原图**（保留完整画面背景，不只裁脸） |
| `result_format` | enum | `mp4` / `mov` |
| `logo` | object | `{url, position:[x,y]}`；url 需为 https/s3 的 ARGB jpg/png；position 是距左上角的像素，负值表示从最后像素往回减 |
| `fluent` | boolean | 默认 `false`；在驱动视频末帧与首帧之间插值 |
| `pad_audio` | number | 默认 0，**范围 0–60 秒**；末尾补静音，会拉长视频并**增加 credit 消耗** |
| `driver_expressions` | object | 定时表情；`expressions[]` 每项 `{start_frame, expression, intensity}`，`intensity` 范围 0–1；`transition_frames` 为表情间过渡帧数 |

**Expression 枚举**：`neutral` / `happy` / `serious` / `surprise`

**音频 URL 格式（AudioUrl schema 正则）**：`^(https|s3):\/\/[\S]+\.(?:m4a|M4A|flac|FLAC|mp3|MP3|mp4|MP4|wav|WAV)([?#][\w.\/=&#%-]+)?$`
→ 支持扩展名：**m4a / flac / mp3 / mp4 / wav**（可带 query string）

**driver_url 可选值**：`natural/driver-1` ~ `natural/driver-8`；`lively/driver-01` ~ `lively/driver-06`；`subtle/driver-01` ~ `subtle/driver-04`（前缀 `bank://`）。

来源：https://docs.d-id.com/reference/talks-standard-avatars.md、https://docs.d-id.com/reference/createtalk.md（OpenAPI 定义）

### 4.4 V4 表情数字人（`POST /expressives`）

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `avatar_id` | string | 是 | 表情形象 ID，形如 `public_amber_casual@avt_PfMblk` |
| `sentiment_id` | string | 否 | 情感 ID，形如 `snt_IIjpTS`；每个情感自带音色配置 |
| `script` | object | 是 | 同上 TextScript3 \| AudioScript3 |
| `config` | object | 否 | 含 `background`（ColorBackground / ExpressiveImageBackground / TransparentBackground） |
| `name` / `user_data` / `result_url` / `webhook` | string | 否 | 同 Talks |

**可用形象+情感列表**：`GET /expressives/avatars`。

来源：https://docs.d-id.com/reference/v4-avatars.md

### 4.5 V3 Instant Avatar（自建形象，3 步）

1. **创建授权同意书**：`POST /consents`，body `{ "language": "english" }` → 返回 `{id: "cst_abc123", text: "I, [user name] confirm that ... This is my dynamic passcode ..."}`。**同意书 30 分钟过期**。
2. **提交同意视频**：`POST /consents/{cst_xxx}`，body `{ "name": "Alex", "source_url": "https://your-storage.com/alex-consent-video.mp4" }`，等状态变 `done`。
3. **创建形象**：`POST /scenes/avatars`，body `{ "name": "Alex", "consent_id": "cst_abc123", "source_url": "https://your-storage.com/alex-training-video.mp4", "persist": true }`
   - 训练素材：**至少 1 分钟**的自然说话视频
   - 响应 `{ "id": "avt_xyz789", "status": "validating" }`
   - 轮询 `GET /scenes/avatars/{id}` → `status: "done"` 时返回 `voice_id`（克隆出的音色 ID）与 `thumbnail_url`
   - **训练耗时 5–10 分钟**

4. **出片**：`POST /scenes`，body `{ "avatar_id": "avt_xyz789", "script": { "type": "text", "input": "...", "provider": { "type": "elevenlabs", "voice_id": "<克隆出的 voice_id>" } } }`

来源：https://docs.d-id.com/docs/v3-instant-avatars.md

### 4.5b V3 Pro Avatars（`POST /clips`）

Full-HD 高质量形象（自带身体动作），非照片驱动。

```json
{
  "presenter_id": "v2_public_Amber@0zSz8kflCN",
  "script": { "type": "text", "input": "Hello! This is my first V3 Pro Avatar video." }
}
```

- `presenter_id`：**必填**。官方示例形象：`v2_public_Amber@0zSz8kflCN`（女）、`v2_public_Adam@0GLJgELXjc`（男）。完整列表用 `GET /clips/presenters`。
- `script`：同 TextScript3 | AudioScript3。
- 响应：`{ id: "clp_abc123", object: "clip", status: "created", created_at }`
- 轮询：`GET /clips/{id}` → `status: "done"` 时取 `result_url`（24 小时有效）
- 来源：https://docs.d-id.com/docs/v3-pro-avatar-quickstart.md

### 4.6 素材硬性规格

| 项 | 限制 | 来源 |
|---|---|---|
| `source_url` 格式 | 必须是 jpg/jpeg/png（含大写），https 或 s3 | Talks API reference |
| 音频（`type=audio`） | `audio_url` 指向音频文件 URL（mp3 等） | Talks API reference |
| Instant Avatar 训练视频 | **≥ 1 分钟**自然说话视频 | V3 Instant Avatars quickstart |
| 错误类型 | `InvalidFileSizeError`（400）、`InvalidFaceError`（400，scenes 专用） | API reference 响应码 |
| 图片人脸 | 需能检出人脸，否则 `InvalidFaceError` | 推断自响应码枚举 |

⚠️ **图片分辨率上下限、音频时长上下限、体积上限在 D-ID 官方文档中未找到明确数值**。文档只给出错误码 `InvalidFileSizeError` / `InvalidFaceError`，未列具体阈值。**未确认**。

### 4.7 任务模式

- **异步**：创建返回 `{ id, object, created_at, created_by, status }`。
- **状态枚举（TalkStatus，OpenAPI 明确定义 5 个值）**：
  - `created`（已创建）→ `started`（处理中）→ `done`（完成，可取 `result_url`）
  - **`error`**（处理出错）
  - **`rejected`**（被拒绝，如内容审核不通过）
- **轮询端点**：`GET /talks/{id}`、`GET /clips/{id}`、`GET /expressives/{id}`、`GET /scenes/{id}`
- **轮询间隔**：官方未给数值，**未确认**。
- **耗时参考（官方给出）**：Talks **10–30 秒**；Clips（V3 Pro）**15–45 秒**；Expressives **1–5 分钟**（随视频长度变化）；Instant Avatar 训练 **5–10 分钟**。
- **拿视频**：`result_url` 字段（`.mp4`）。**有效期 24 小时**，需自行转存或重新 GET 拿新链接。
- **Webhook**：创建时传 `webhook`，就绪后向该 URL POST 与查询接口相同的响应体。

来源：https://docs.d-id.com/docs/v2-photo-avatars.md、https://docs.d-id.com/docs/v4-expressive-avatars.md、https://docs.d-id.com/docs/v3-pro-avatar-quickstart.md

### 4.8 计费

**订阅制 + credit 折算分钟数**（不是按次 API 计费）：

| 套餐 | 月费（年付） | credit | 离线视频时长 | 流式视频时长 | 自定义形象 |
|---|---|---|---|---|---|
| Trial | $0（14 天） | - | ≤ 3 分钟 | ≤ 10 分钟 | - |
| Build | $14.4/月 | 64 | ≤ 16 分钟 | ≤ 32 分钟 | 1 个 |
| Launch | $35/月 | 180 | ≤ 45 分钟 | ≤ 90 分钟 | 3 个 |
| Scale | $138.6/月 | 800 | ≤ 200 分钟 | ≤ 400 分钟 | 5 个 |

- Launch 起含 **1 个声音克隆**，Scale 含 **3 个**。
- 水印：Trial = 全屏水印；Build = D-ID 水印；Launch = AI 水印；Scale = 可自定义 logo（去水印）。
- 来源：https://www.d-id.com/pricing/api/

### 4.9 错误码（HTTP 状态）

| HTTP | 错误类型 | 含义 |
|---|---|---|
| 201 | Created | 成功 |
| 400 | `BadRequestError` | 请求非法 |
| 400 | `InvalidFileSizeError` | 文件体积不合法 |
| 400 | `InvalidFaceError` | 人脸检测失败（scenes） |
| 401 | `AuthorizationError` | 鉴权失败 |
| 402 | `InsufficientCreditsError` | 额度不足 |
| 403 | `PermissionError` | 权限不足 |
| 451 | `ImageModerationError` | 图片审核不通过 |
| 451 | `CelebrityRecognizedError` | 识别到名人 |
| 451 | `TextModerationError` | 文本审核不通过 |
| 451 | `AudioModerationError` | 音频审核不通过 |

失败响应体内含 `Header.Code`（如 `110006 InternalError.DataNotExist: 记录不存在`）与 `Header.Message`。
来源：https://docs.d-id.com/reference/createtalk.md

---

## 5. 阿里云百炼 · 万相数字人（wan2.2-s2v）

### 5.1 地域与鉴权（重要）

- ⚠️ **本文档仅适用于华北 2（北京）地域**，且必须使用该地域的 API Key。
- 端点：`https://{WorkspaceId}.cn-beijing.maas.aliyuncs.com`
  - `{WorkspaceId}` = 业务空间 ID（DashScope 业务空间）
- 早期示例里也出现过 `https://dashscope.aliyuncs.com/api/v1/services/aigc/image2video/video-synthesis`（不带 WorkspaceId），**推荐用带 WorkspaceId 的 maas 域名**。
- **鉴权**：`Authorization: Bearer sk-xxx`（`DASHSCOPE_API_KEY`）
- **异步请求头**：`X-DashScope-Async: enable`
- 新加坡地域：`https://{WorkspaceId}.ap-southeast-1.maas.aliyuncs.com`
- 来源：https://help.aliyun.com/zh/model-studio/wan-s2v-api

### 5.2 流程（两步，必须按序）

1. **图像检测**：`POST .../api/v1/services/aigc/image2video/face-detect`（模型 `wan2.2-s2v-detect`）→ 确认 `output.check_pass == true`
2. **视频生成**：`POST .../api/v1/services/aigc/image2video/video-synthesis`（模型 `wan2.2-s2v`）→ 返回 `task_id` → 轮询

来源：https://help.aliyun.com/zh/model-studio/wan-s2v-overview

### 5.3 图像检测（`wan2.2-s2v-detect`）

`POST https://{WorkspaceId}.cn-beijing.maas.aliyuncs.com/api/v1/services/aigc/image2video/face-detect`

| 字段 | 类型 | 传参方式 | 必选 | 说明 |
|---|---|---|---|---|
| `Content-Type` | String | Header | 是 | `application/json` |
| `Authorization` | String | Header | 是 | `Bearer sk-xxx` |
| `model` | String | Body | 是 | `wan2.2-s2v-detect` |
| `input.image_url` | String | Body | 是 | 待检图像 URL |

**图像规格（检测接口）**：
- 格式：**jpg / jpeg / png / bmp / webp**
- 分辨率：**宽和高范围 [400, 7000] 像素**
- **仅支持公网可访问的 HTTP/HTTPS 链接**；本地文件先通过「上传文件获取临时 URL」接口转换

**响应**：
```json
{
  "output": { "check_pass": true, "humanoid": true },
  "usage": { "image_count": 1 },
  "request_id": "..."
}
```
不通过时 `output.check_pass=false`，`output.code` / `output.message` 给出原因。
**计费**：`usage.image_count` 固定为 1，只要请求成功就计费（**检测不通过也计费**，因为模型已执行完整检测）；请求失败不计费。

来源：https://help.aliyun.com/zh/model-studio/wan-s2v-detect-api

### 5.4 视频生成（`wan2.2-s2v`）

`POST https://{WorkspaceId}.cn-beijing.maas.aliyuncs.com/api/v1/services/aigc/image2video/video-synthesis`
Header 需加 `X-DashScope-Async: enable`

**请求体字段**：

| 字段 | 类型 | 传参方式 | 必选 | 说明 / 取值 |
|---|---|---|---|---|
| `model` | string | Body | 是 | `wan2.2-s2v` |
| `input.image_url` | string | Body | 是 | 人物肖像图片 URL（公网可访问） |
| `input.audio_url` | string | Body | 是 | 人声音频 URL（公网可访问） |
| `parameters.resolution` | string | Body | 否 | `480P` / `720P`，**默认 480P** |
| `parameters.style` | string | Body | 否 | 对口型场景：`speech`（说话）/ `singing`（唱歌）/ `performance`（表演） |
| `parameters.prompt` / `negative_prompt` / `seed` | — | Body | 否 | **未确认**（本页 API 参考未列出） |

> **视频生成接口的图像规格**（与检测接口一致）：
> - 格式：jpg / jpeg / png / bmp / webp
> - 分辨率：宽高均在 **[400, 7000] 像素**
> - 仅支持公网可访问的 HTTP/HTTPS 链接；本地文件先调「上传文件获取临时 URL」

> **视频生成接口的音频规格（硬性）**：
> - 格式：**wav、mp3**
> - **文件 < 15 MB**
> - **时长 < 20 秒**
> - 内容需含清晰响亮人声，且已去除环境噪音、背景音乐
> - 仅支持公网可访问的 HTTP/HTTPS 链接

**素材传参（关键）**：
- **只支持公网 URL**，不支持 base64、也不支持 multipart 直传。
- 本地文件必须先调「上传文件获取临时 URL」接口拿临时链接：https://help.aliyun.com/zh/model-studio/get-temporary-file-url

**响应（提交任务）**：
```json
{
  "output": { "task_id": "a8532587-...", "task_status": "PENDING" },
  "request_id": "7574ee8f-..."
}
```

**分辨率语义**：模型尽量保持输出与输入图像宽高比一致，再把总像素调到所选档位附近。480P ≈ 640×480 / 4:3；720P ≈ 1280×720 / 16:9。

### 5.5 任务模式

- **异步**：`task_id` **24 小时内**可查；过期接口返回任务状态 `UNKNOWN`。
- **轮询端点**：`GET https://{WorkspaceId}.cn-beijing.maas.aliyuncs.com/api/v1/tasks/{task_id}`
- **轮询间隔**：**官方建议 15 秒**。任务耗时约 **5–10 分钟**。
- **查询接口默认 QPS = 20**；需要更高频或事件通知可[配置异步任务回调](https://help.aliyun.com/zh/model-studio/async-task-api)。
- **状态枚举**：`PENDING`（排队中）/ `RUNNING`（处理中）/ `SUCCEEDED`（成功）/ `FAILED`（失败）/ `UNKNOWN`（作业不存在或状态未知）/ `CANCELED`（任务取消成功）
- **拿视频**：`output.results[0].video_url`（**24 小时有效期**）
- **其他输出**：`output.submit_time`、`output.scheduled_time`、`output.end_time`
- **计费回传**：`usage.duration`（秒，按秒计费）、`usage.video_count`、`usage.SR`（分辨率档位数值）、`usage.size`（如 `"640*480"`）、`usage.fps`
- **失败信息**：失败时返回 `output.code` + `output.message`（如 `InvalidParameter` / "The request is missing required parameters or in a wrong format"）

⚠️ **视频时长 = 音频时长**，因此单次生成时长也受音频 < 20s 限制。**超过 20 秒会报错**，需自行把长音频切分成 < 20s 的片段分别生成，再用剪辑工具拼接。

来源：https://help.aliyun.com/zh/model-studio/wan-s2v-api

### 5.6 错误码

统一参考：https://help.aliyun.com/zh/model-studio/error-code
响应含 `request_id`，错误体通常带 `code` + `message`。
**常见错误码数值未确认**（百炼错误码文档未在本次抓取中展开）。

### 5.7 计费

来源：https://docs.bailian.console.aliyun.com/zh/model-studio/wan2-2-s2v

| 计费项 | 价格（元） | 单位 |
|---|---|---|
| 视频生成（480P） | **0.5** | 每秒 |
| 视频生成（720P） | **0.9** | 每秒 |

- **限流（华北2北京）**：RPM = **300**
- 该模型**不支持**模型体验 / Function Calling / 结构化输出 / 联网搜索 / 上下文缓存 / 批量推理 / 模型调优。

---

## 6. 火山引擎 · 数字人（智能视觉服务）

### 6.1 鉴权：AWS SigV4

- **接口地址**：`https://visual.volcengineapi.com`
- **请求方式**：POST，`Content-Type: application/json`
- **鉴权方式**：**AWS Signature V4 风格签名**，参数放 **Header**。
  - **Region 固定 `cn-north-1`**，**Service 固定 `cv`**（本服务固定值）
  - 需在 Header 中带 `X-Date`、`X-Content-Sha256`、`Authorization` 等 SigV4 标准头
  - 凭据：火山引擎 **AK / SK**（AccessKeyId / SecretAccessKey）
- ⚠️ 具体 SigV4 canonical request 细节以官方《公共参数 - 签名参数 - 在 Header 中的场景》为准，**本次未逐字抓取签名规范**，实现时请对照：https://www.volcengine.com/docs/6369/67268
- 通用错误码：https://www.volcengine.com/docs/6444/69728

### 6.2 OmniHuman（视觉智能 · realman）

**提交任务**：`POST https://visual.volcengineapi.com?Action=CVSubmitTask&Version=2022-08-31`

| Body 字段 | 类型 | 必选 | 说明 |
|---|---|---|---|
| `req_key` | string | 是 | **固定值 `realman_avatar_picture_omni_v2`** |
| `image_url` | string | 是 | 人像图片 URL |
| `audio_url` | string | 是 | 音频 URL |

**查询任务**：`POST https://visual.volcengineapi.com?Action=CVGetResult&Version=2022-08-31`

| Body 字段 | 类型 | 必选 | 说明 |
|---|---|---|---|
| `req_key` | string | 是 | 固定值 `realman_avatar_picture_omni_v2` |
| `task_id` | string | 是 | 提交任务返回的 task_id |

**查询响应 `data`**：

| 字段 | 说明 |
|---|---|
| `video_url` | 视频链接，**有效期 1 小时** |
| `status` | 任务状态 |
| `resp_data` | JSON 字符串，含 `video_meta`（Height/Width/Duration/Bitrate/Md5/Format/Size/Codec=h264） |

**状态枚举**：`in_queue`（已提交）/ `generating`（处理中）/ `done`（完成，成功失败看外层 code & message）/ `not_found`（任务不存在或已过期 **12 小时**）/ `expired`（已过期，需重新提交）。

**素材硬性规格（OmniHuman）**：
- 图片格式：JPG(JPEG)、PNG、JFIF 等，**建议 JPG**
- **图片 < 5 MB，尺寸 < 4096×4096**
- 音频：**建议 < 15 秒**（过长可能效果劣化）；格式与体积上限 **未确认**
- 强烈建议先做「主体识别」前置检测（步骤 1），确保图中存在人/类人/拟人主体

来源：https://www.volcengine.com/docs/85128/1580770

### 6.3 OmniHuman 2.0（即梦 AI，智能视觉接口）

**提交任务**：`POST https://visual.volcengineapi.com?Action=CVSync2AsyncSubmitTask&Version=2022-08-31`
**查询任务**：`POST https://visual.volcengineapi.com?Action=CVSync2AsyncGetResult&Version=2022-08-31`

| Body 字段 | 类型 | 必选 | 说明 |
|---|---|---|---|
| `req_key` | string | 是 | **固定值 `realman_avatar_picture_omni20_cvtob`** |
| `binary_data_base64` | array of string | 二选一 | 图片 base64 数组（**需 1 张**）；同时传时优先用它 |
| `image_urls` | array of string | 二选一 | 图片 URL 数组（**需 1 张**，公网可访问） |
| `audio_url` | string | 是 | 音频文件 URL |
| `prompt` | string | 否 | 人设倾向提示词；支持中文/英语/日语/韩语/墨西哥语/印尼语，**不建议超过 2000 字符** |
| `enable_watermark` | bool | 否 | 默认 `true` |
| `req_json` | json string | 否 | 查询时可选，JSON 序列化字符串，支持隐性水印配置（如 `aigc_meta.content_producer` / `producer_id` / `content_propagator` / `propagate_id`） |

**素材硬性规格（OmniHuman 2.0）**：

| 通道 | 格式 | 体积 | 尺寸 | 宽高比 |
|---|---|---|---|---|
| `binary_data_base64` | JPG(JPEG)、PNG、JFIF（建议 JPG） | **< 4.7 MB** | **< 4096×4096** | **0.4 ~ 2.5** |
| `image_urls` | 同上 | **< 16 MB** | **< 4096×4096** | **0.4 ~ 2.5** |

- 音频：**时长必须 < 300 秒**（超过报错生成失败）；**MP3** 格式；**< 100 MB**
- 输出：mp4，**720P**；720P 视频 **RTF 约 20**（服务堆积时更慢）
- 最大时长 **300 秒**（前代 1.5 是 30 秒）

**查询响应 `data`**：`status`（`processing` / `in_queue` / `generating` / `done` / `not_found` / `expired`）、`video_url`、`resp_data`（JSON 字符串，含 `video_meta.Duration`）、`aigc_meta_tagged`。

⚠️ **解析顺序**：先判断外层 `code == 10000`，再读 `data.status`；否则 `data` 为 `null`，直接解析会 panic。

来源：https://docs.volcengine.com/docs/jimeng-ai/omni-human20-video-generation-interface-documentation

### 6.4 其他端点

- **智能视觉「生成数字人视频」（克隆形象）**：`https://www.volcengine.com/docs/85128/1773810`，`req_key = "realman_avatar_creation_task"`，返回 `task_id` 与视频 url。
- **任务查询**：`https://www.volcengine.com/docs/85128/1580770`（同上）
- **火山方舟视频生成**（非数字人）：`POST https://ark.cn-beijing.volces.com/api/v3/contents/generations/tasks`

### 6.5 错误码

| HttpCode | 错误码 | 错误消息 | 描述 | 需重试 |
|---|---|---|---|---|
| 200 | 10000 | 无 | 请求成功 | 否 |
| 400 | 50411 | Pre Img Risk Not Pass | 输入图片前审核未通过 | 否 |
| 400 | 50511 | Post Img Risk Not Pass | 输出图片后审核未通过 | 可重试 |
| 400 | 50412 | Text Risk Not Pass | 输入文本前审核未通过 | 否 |
| 400 | 50512 | Post Text Risk Not Pass | 输出文本后审核未通过 | 否 |
| 400 | 50413 | Post Text Risk Not Pass | 输入文本含敏感词/版权词审核不通过 | 否 |
| 429 | 50429 | Request Has Reached API Limit, Please Try Later | QPS 超限 | 可重试 |
| 429 | 50430 | （接入说明） | SDK 使用说明 | - |

**鉴权/余额相关错误码未在业务码表中列出**，需查通用错误码页。

### 6.6 计费

⚠️ **未确认**。本次未抓到火山引擎智能视觉/即梦数字人的官方单价页。需查：
- 智能视觉定价：https://www.volcengine.com/docs/85128 （产品定价）
- 即梦 AI 定价：https://www.volcengine.com/docs/85621

---

## 7. 腾讯智影 / 腾讯云智能数智人

> 说明：腾讯的「智影」产品线对应到公开 API 的是**腾讯云智能数智人（IVH aPaaS）**。

### 7.1 域名与鉴权

- **正式环境域名**：`https://gw.tvs.qq.com`（WebSocket：`wss://gw.tvs.qq.com`）
- **鉴权：URL QueryString 签名**，所有接口都需携带以下公共参数：

| 参数 | 类型 | 必须 | 说明 |
|---|---|---|---|
| `appkey` | string | 是 | 数智人平台资源管理中心获取 |
| `timestamp` | string | 是 | 请求时间戳，**单位：秒**，需与当前时间一致 |
| `nonce` | string | 是 | 随机串 |
| `signature` | string | 是 | 签名值 |
| （另需） | | | `AccessToken` 放 Header |

- 签名算法细节见：https://cloud.tencent.com/document/product/1240/107197
  - ⚠️ **具体 HMAC 拼接规则本次未逐字抓取**（页面较大，只抓到公共参数表）。实现前请对照该页「四、签名方法」与「五、签名生成 Demo」。
- 权限开通：通过[资产领用](https://xiaowei.cloud.tencent.com/ivh#/asserts_management)页领用，领用后有 **15 天试用权限**。
- 来源：https://cloud.tencent.com/document/product/1240/107197、https://cloud.tencent.com/document/product/1240/81265

### 7.2 端点一览（视频生成服务 API）

| 功能 | 方法 | 路径 |
|---|---|---|
| **照片免训练出片** | POST | `/v2/ivh/videomaker/broadcastservice/phototovideoonotrain` |
| 视频免训练出片 | POST | `/v2/ivh/videomaker/broadcastservice/videotovideoonotrain` |
| 视频制作（基础版） | POST | `/v2/ivh/videomaker/broadcastservice/videomaker` |
| 视频制作（进阶版） | POST | `/v2/ivh/videomaker/broadcastservice/videomakeradv` |
| 音频制作 | POST | `/v2/ivh/videomaker/broadcastservice/audioservice` |
| **音视频制作进度查询** | POST | `/v2/ivh/videomaker/broadcastservice/getprogress` |
| 创建会话（拿流播放地址） | POST | `/v2/ivh/sessionmanager/sessionmanagerservice/createsessionbyasset` |
| 音频驱动（WebSocket 长连接） | — | WSS `wss://gw.tvs.qq.com` |

来源：https://cloud.tencent.com/document/product/1240/81264

### 7.3 照片免训练出片（推荐入口）

`POST /v2/ivh/videomaker/broadcastservice/phototovideoonotrain`
`Content-Type: application/json;charset=utf-8`

请求体统一是 `{"Header": {}, "Payload": {...}}` 结构。

| 字段 | 类型 | 必须 | 取值/范围 | 说明 |
|---|---|---|---|---|
| `RefPhotoUrl` | string | 是 | JPG/PNG/BMP/WEBP，**≤ 6MB**，单边 **192px–4096px**，宽高比建议 **1:2 ~ 2:1** | 形象照片（真人/卡通/动物均可） |
| `DriverType` | string | 是 | `Text` / `OriginalVoice` | `Text` 需 `InputSsml`；`OriginalVoice` 需 `InputAudioUrl` |
| `InputAudioUrl` | string | 条件 | **2–60 秒**；wav/mp3/wma/m4a/aac/ogg；**≤ 10MB** | 音频驱动时必填 |
| `InputSsml` | string | 条件 | **≤ 300 字**，不少于 4 字（Unicode 字符数）；**内容不能换行，符号需转义** | 文本驱动时必填；支持 SSML 标签 |
| `SpeechParam.Speed` | float | 条件 | **[0.5, 1.5]**，1.0 正常 | `DriverType=Text` 时必填；音频驱动时不生效 |
| `SpeechParam.TimbreKey` | string | 条件 | 如 `male_1`~`male_20`、`female_1`~`female_23` | `DriverType=Text` 时必填 |
| `SpeechParam.Volume` | int | 否 | **[0, 10]**，默认 0 | ⚠️ `male_1-20` / `female_1-23` 音色**不支持音量调节** |
| `SpeechParam.EmotionCategory` | string | 否 | 见「分页查询音色列表」 | 仅多情感音色可用 |
| `SpeechParam.EmotionIntensity` | int | 否 | **[50, 200]** | `EmotionCategory` 非空才生效 |
| `SpeechParam.TimbreLanguage` | string | 否 | 见音色列表 | 多语种音色必须选对应语种 |
| `CallbackUrl` | string | 否 | **长度 < 1000** | 结果 POST 回调，**只发一次**，失败不再重发 |
| `VideoStorageS3Url` | string | 否 | 含鉴权的 S3 协议 URL | 成品上传到指定位置 |
| `VideoParam.Resolution` | int | 否 | **0 = 720P（默认）**，**1 = 1080P** | 720P 每秒渲染约需 20 秒；1080P 渲染时间约为 720P 的 2 倍以上 |
| `VideoParam.Prompt` | string | 否 | ≤ 5000 字符 | 人物表现提示词；留空则用默认「画面中的人物正在对着镜头讲话，偶尔做些手势匹配说话的内容。镜头保持固定。」 |

**返回**：`Payload.TaskId`（如 `81883d47c6154edf8e276531f09227b6`）。
响应外层 `Header` 含 `Code`（0 为成功）、`Message`、`RequestID`、`SessionID`。

来源：https://cloud.tencent.com/document/product/1240/118475

### 7.4 任务模式

- **异步**：创建返回 `TaskId`。
- **轮询端点**：`POST /v2/ivh/videomaker/broadcastservice/getprogress`，body `{ "Header": {}, "Payload": { "TaskId": "..." } }`
- **状态枚举**：`Status` = `COMMIT`（已提交待排队）/ `MAKING`（制作中）/ `SUCCESS`（成功）/ `FAIL`（失败）
- `Progress` 字段：-1 ~ 100，**-1 = 生成失败，100 = 生成成功**（官方注明「预留字段，目前不具备参考意义」）
- `ArrayCount`：`Status=COMMIT` 时排在前面等待的任务数
- **拿结果**：`Payload.MediaUrl`（音视频地址）、`Payload.SubtitlesUrl`（视频的 SRT 字幕地址）
- **失败信息**：`Payload.FailCode`（见附录错误码）、`Payload.FailMessage`
- 另有 `Payload.Duration`（毫秒）与 `TextTimestampResult`（逐字时间戳，`StartTimestamp/EndTimestamp ÷ 10000 = ms`）
- ⚠️ **成品默认存数智人内部 COS，只保留 7 天**；要长期留存须传 `VideoStorageS3Url`
- **轮询间隔**：官方未给数值，**未确认**（建议 5–10 秒）。

来源：https://cloud.tencent.com/document/product/1240/81270

### 7.4b 备选路径：腾讯云「模型路由 CMR」视频生成（Bearer 鉴权，更简单）

如果不想接 IVH aPaaS 的签名体系，腾讯云「模型路由（CMR）」提供统一的多厂商视频生成入口（示例模型 `kling-v3`），**用 Bearer 鉴权**，但**它不是数字人专属端点**，是通用视频生成。

| 用途 | 方法 | 路径 |
|---|---|---|
| 创建任务 | POST | `{CMR_BASE_URL}/v1/videos` |
| 查询任务 | GET | `{CMR_BASE_URL}/v1/videos/{video_id}` |
| 查询任务列表 | GET | `{CMR_BASE_URL}/v1/videos` |
| 取消任务 | DELETE | `{CMR_BASE_URL}/v1/videos/{video_id}` |

**请求头**：`Authorization: Bearer <CMR_API_KEY>` + `Content-Type: application/json`

**请求体示例**：
```json
{
  "model": "kling-v3",
  "contents": [{ "type": "text", "text": "一只橙色小猫在窗台上看向镜头..." }],
  "duration": 5,
  "resolution": "1080p",
  "aspect_ratio": "16:9"
}
```

**任务状态枚举**：`queued`（已受理排队中，**此状态可取消**）/ `in_progress`（生成中）/ `completed`（成功，`outputs` 可用）/ `failed`（生成失败，含用户取消、内容审核不通过）/ `expired`（超过保留期，产物不可用）。

- 状态只向前迁移不回退；终态不再变化。
- **官方建议轮询间隔 5 秒以上**。
- ⚠️ **`outputs[].url` 是模型侧临时下载地址，各厂商有效期不同（最短约 12 小时），且 CMR 不提供重新获取地址的能力** —— 任务完成后必须立即下载转存。
- 需要精确过期时间的调用方可自行解析 URL 签名参数（`Expires`、`q-sign-time` 等）。
- **错误格式**：
```json
{ "error": { "message": "duration 7 超出模型支持范围", "type": "invalid_request_error", "param": "duration", "code": "invalid_parameter" } }
```
- 来源：https://cloud.tencent.com/document/product/1829/139685

### 7.5 计费

⚠️ **具体单价未确认**。腾讯云智能数智人按制作时长/形象包计费，官方价格页需查：
- 产品计费：https://cloud.tencent.com/document/product/1240/103172 （**具体文档号未确认**）
- 若通过腾讯云计费直接采购，**appkey 只能在选购的形象包内切换形象，不同形象包不通用**。

### 7.6 错误码

- 业务错误码见附录《音视频制作结果错误码》：https://cloud.tencent.com/document/product/1240/81277
- 已确认的示例：`Code: 110006` → `InternalError.DataNotExist: 记录不存在`；`Code: 100001` → `InvalidParameter:请求参数错误: Speed value invalid，ranges:0.5-1.5`
- 回调请求体格式见附录二：https://cloud.tencent.com/document/product/1240/81279

### 7.7 「腾讯智影」品牌本身

**未确认**：腾讯智影（`zenvideo.qq.com`）是面向个人用户的在线剪辑/数字人播报工具，**本次未找到它自己对外发布的开放 API 文档**。搜索到的第三方页面均为转载/导购性质，不可作为规格依据。

企业侧可用的公开 API 是**腾讯云智能数智人（IVH aPaaS，本节 7.1–7.6）与腾讯云模型路由 CMR（7.4b）**。若你的目标用户是「填一个腾讯智影 Key 就能出片」，**建议适配这两者之一，而不是智影官网的智影账号体系**。

> 「腾讯智影是否有独立开放 API」列入下方未确认事项第 30 条。

---

## 8. ComfyUI（自托管）

### 8.1 启动

```bash
python main.py --disable-auto-launch          # 无浏览器
python main.py --port 8288                     # 自定义端口
python main.py --listen 0.0.0.0                # 允许外部访问
```
默认监听 `http://127.0.0.1:8188`。**默认无鉴权**（自托管场景需自行加反向代理鉴权）。
来源：https://docs.comfy.org/development/comfyui-server.md

### 8.2 工作流 HTTP 调用方式（4 步）

**Step 1 — 提交任务**：`POST /prompt`

```json
{
  "prompt": { "<node_id>": { "class_type": "...", "inputs": {...} }, ... },
  "client_id": "<uuid>",
  "prompt_id": "<uuid>"
}
```
响应：`{ "prompt_id": "...", "number": 0, "node_errors": {} }`；校验失败返回 `error` + `node_errors`。

> ⚠️ 必须提交 **API format**（`File → Export Workflow (API)`），不是 UI 格式（有 `nodes`/`links` 的那种）。API format 用**数字节点 ID** 作 key，丢弃 x/y/颜色/分组等 UI 元数据。

**Step 2 — 监听进度**（可选）：WebSocket `ws://127.0.0.1:8188/ws?clientId=<uuid>`
消息类型：`status` / `execution_start` / `execution_cached` / `executing` / `progress` / `executed`。
`executing` 消息中 `data.node === null` 且 `data.prompt_id` 匹配 → 执行结束。

**Step 3 — 查历史**：`GET /history/{prompt_id}` → `{ "<prompt_id>": { "outputs": { "<node_id>": { "images": [...] } } } }`

**Step 4 — 取文件**：`GET /view?filename=<name>&subfolder=<sub>&type=<output|input|temp>`

### 8.3 上传素材

`POST /upload/image`，`multipart/form-data`：

| 字段 | 说明 |
|---|---|
| `image` | 文件二进制 |
| `type` | `input`（默认）/ `temp` |
| `overwrite` | `true` / `false` |

响应：`{ "name": "...", "subfolder": "", "type": "input" }` —— 把 `name`/`subfolder`/`type` 填进工作流里 `LoadImage` 节点的 `image` 输入。

### 8.4 其他常用路由

| 路径 | 方法 | 用途 |
|---|---|---|
| `/prompt` | GET | 当前队列状态与执行信息 |
| `/prompt` | POST | 提交 prompt 到队列 |
| `/ws` | WS | 实时进度 |
| `/history` | GET | 队列历史 |
| `/history/{prompt_id}` | GET | 单个 prompt 历史 |
| `/queue` | GET / POST | 查看 / 管理队列 |
| `/interrupt` | POST | 中断当前执行 |
| `/object_info` | GET | 所有节点类型详情（**用于自动发现节点输入名**） |
| `/object_info/{node_class}` | GET | 单个节点类型详情 |
| `/models` / `/models/{folder}` | GET | 可用模型列表 |
| `/upload/image` / `/upload/mask` | POST | 上传图片 / 遮罩 |
| `/view` | GET | 查看文件（多参数） |
| `/system_stats` | GET | Python 版本、设备、显存等 |
| `/features` | GET | 服务能力 |
| `/free` | POST | 卸载模型释放显存 |

来源：https://docs.comfy.org/development/comfyui-server/comms_routes.md、https://docs.comfy.org/development/comfyui-server/api-examples.md、https://docs.comfy.org/development/api-development/workflow-api-format.md

### 8.5 适配器实现建议

- 提交前用 `GET /object_info` 校验工作流里用到的节点类是否存在，避免提交后才在历史里看到失败。
- **数字人工作流**的输入通常是：`LoadImage`（形象图）+ `LoadAudio`/`LoadAudioFromVideo`（音频）+ 对应节点 → `SaveImage`/`SaveVideo`。
- 结果文件通过 `/view` 拉取后本地转存，因为 ComfyUI 的 output 目录可能被清理。
- **计费**：无平台计费；成本 = 自己的 GPU + 模型许可。部分节点是 **Partner Node**（付费），可在 payload 里带 API key（见 https://docs.comfy.org/development/comfyui-server/api-key-integration.md）。

---

## 9. 适配器实现要点（跨平台差异对照）

### 9.1 鉴权前缀速查

| 平台 | Header 格式 |
|---|---|
| Kling | `Authorization: Bearer <API_KEY>` |
| Vidu | `Authorization: Token <API_KEY>` |
| HeyGen | `X-Api-Key: <API_KEY>` |
| D-ID | `Authorization: Basic base64(user:pass)` |
| 阿里云百炼 | `Authorization: Bearer sk-xxx` + `X-DashScope-Async: enable`（异步接口） |
| 火山引擎 | AWS SigV4（`X-Date` / `X-Content-Sha256` / `Authorization` 等） |
| 腾讯智影 | URL Query 签名（`appkey`/`timestamp`/`nonce`/`signature`）+ Header `AccessToken` |
| ComfyUI | 无 |

### 9.2 base64 前缀陷阱（最容易踩的坑）

| 平台 | `image`/音频 base64 是否带 `data:...;base64,` 前缀 |
|---|---|
| Kling | **不带**（必须纯 base64） |
| Vidu | **带**（`data:image/png;base64,...`） |
| HeyGen | **不带**（用 `{type:"base64", media_type, data}` 结构） |
| D-ID | 不支持 base64，只用 URL |
| 阿里云百炼 | 不支持 base64，只用公网 URL |
| 火山引擎 | 支持 `binary_data_base64`，**未确认**是否带前缀 |

### 9.3 生成物 URL 有效期（必须及时转存）

| 平台 | 有效期 |
|---|---|
| Kling | 30 天 |
| Vidu | 24 小时 |
| HeyGen | 预签名 URL，有效期有限（具体时长未确认） |
| D-ID | 24 小时 |
| 阿里云百炼 | 24 小时 |
| 火山引擎 | 1 小时 |
| 腾讯智影 | 成品保留 **7 天** |

### 9.4 轮询间隔建议

| 平台 | 建议间隔 | 来源 |
|---|---|---|
| Vidu | 3–5 秒起步逐步退避，**不低于 2 秒** | 官方明确 |
| HeyGen | 10 秒 | 官方示例 |
| 阿里云百炼 | **15 秒** | 官方明确 |
| Kling | 官方未给（建议 3–5 秒起步退避） | 未确认 |
| D-ID | 官方未给 | 未确认 |
| 火山引擎 | 官方未给 | 未确认 |
| 腾讯智影 | 官方未给（建议 5–10 秒） | 未确认 |

### 9.5 音频驱动场景的通用流程

1. **素材体检**（本地）：图片格式/尺寸/体积/宽高比按上表逐平台校验；音频时长/格式/体积同样校验。
2. **上传素材**：
   - 火山引擎 2.0 → `binary_data_base64`（< 4.7MB）或 `image_urls`
   - HeyGen → `POST /v3/assets`（multipart，字段 `file`）
   - Vidu → 可用公网 URL / base64 / `ssupload:?id=`（先 `POST /live/v1/avatars`）
   - 阿里云百炼 / 腾讯智影 → 必须公网 URL（本地文件需先上传到 OSS/COS）
   - Kling → URL 或 base64
   - D-ID → 公网 URL
3. **（可选）TTS 生成驱动音频**：Kling `POST /v1/audio/tts`、Vidu `POST /ent/v2/tts`、HeyGen `POST /v3/models/audio/tts`、D-ID 直接在 `script.provider` 里指定 TTS provider。
4. **提交生成任务** → 拿 task_id。
5. **轮询或回调** → 拿视频 URL。
6. **立即下载转存**（按上表有效期）。

---

## 未确认事项

> 以下条目在本次调研中**未能从官方文档确认**，实现前请勿依赖，或先二次核实。

### A. 通用 / 跨平台

1. **各平台官方轮询间隔**：仅 Vidu（3–5s，≥2s）、HeyGen（10s）、阿里云百炼（15s）有官方数值。Kling、D-ID、火山引擎、腾讯智影**均未给出**。
2. **HeyGen 预签名 URL 的具体有效期时长**：文档只说「limited expiry window」，未给数字。
3. **HeyGen 各操作的具体 credit 单价**：定价需登录 `https://platform.heygen.com/pricing`，公开文档未列数值。
5. **阿里云百炼错误码数值**：只确认了通用错误码文档地址 `https://help.aliyun.com/zh/model-studio/error-code`，未逐条抓取数值。
6. **阿里云百炼 `parameters.style` / `prompt` / `seed` 等可选参数**：`wan-s2v` API 参考页未列出（`style` 在概览页被提及为三种场景，但未在参数表出现）。

### B. 可灵 Kling

7. **中国站域名**：官方文档只给了 `https://api-singapore.klingai.com`（海外）。中国站 endpoint **未确认**。
8. **人民币计价表**：拿到的定价表是国际站美元价（Units / $）。中国站人民币价 **未确认**。
9. **Avatar 模式的分辨率枚举**：Avatar 接口没有 `resolution` 参数文档，只有 `mode`（std/pro），具体输出分辨率（720p/1080p）与 `mode` 的对应关系 **未确认**（定价表里 Avatar 分了 720P/1080p 两档）。
10. **Kling 视频生成主端点**（`/v1/videos/*` 非数字人部分）的完整字段表：本次未逐页抓取，只拿到了 capability map。

### C. Vidu

11. **Vidu 音色 ID 列表**：TTS 与 S2 数字人的 `voice_setting_voice_id` / `voice` 取值表在**飞书外链**（https://shengshu.feishu.cn/sheets/EgFvs6DShhiEBStmjzccr5gonOg），非公开 API，**无法程序化枚举**。
12. **Vidu 主体库（subjects）端点**字段：**未确认**。
13. **Vidu `ssupload:?id=` 素材上传的完整 HTTP 流程**：只确认了这是第三种传参形式，上传接口路径 **未确认**。

### D. HeyGen

15. **v3/videos 的 `type` 枚举完整取值**：确认了 `avatar` / `image` / `cinematic_avatar` / `studio`，但是否有其他值 **未完全确认**。
16. **HeyGen v1/v2 sunset 后旧 endpoint 的行为**：文档只说「may fail intermittently」，未给下线时间表细节。

### E. D-ID

17. **图片分辨率上下限、最小/最大体积**：官方只有错误码 `InvalidFileSizeError`，**未列具体阈值**。
18. **音频时长/体积上限**：**未找到**。
19. **V3 Pro Avatar（`/clips`）的完整字段表**：已确认 `presenter_id` + `script` 主字段，但 `config` 等可选字段 **未确认**。
20. **D-ID 的 API Key 是否可用 Bearer 单值**：文档只写 `Basic API_USERNAME:API_PASSWORD`，未提 Bearer。

### F. 火山引擎

22. **SigV4 签名的完整 canonical request 细节**：文档指向「公共参数 - 签名参数 - 在 Header 中的场景」（https://www.volcengine.com/docs/6369/67268），本次**未逐字抓取**，实现时必须对照该页或用官方 SDK。
23. **OmniHuman（v2，`realman_avatar_picture_omni_v2`）的音频格式/体积/时长硬限制**：官方只写「建议 < 15 秒」，未给硬上限。
24. **智能视觉数字人的官方单价**：**未找到**（需查产品定价页）。
25. **鉴权失败 / 余额不足的火山业务错误码**：业务码表里没有，需查通用错误码页。
26. **「生成数字人视频」（克隆形象，`realman_avatar_creation_task`）的完整请求字段**：**未抓取**。

### G. 腾讯智影

27. **签名算法的完整拼接规则**：只抓到公共参数表（appkey / timestamp / nonce / signature），**签名生成 Demo 未逐字抓取**，实现前须对照 https://cloud.tencent.com/document/product/1240/107197 的「四、签名方法」。
28. **腾讯云智能数智人的官方单价与计费口径**：**未找到**（且不确定具体文档页号）。
29. **视频制作接口（进阶版 / 基础版 / PPT 模式）的完整字段表**：只抓了「照片免训练」这一版的完整字段，其余端点未逐字抓取。
30. **音频驱动 WebSocket 协议的具体消息格式**：只确认了端点存在与参数 `SessionId`，**协议细节未抓取**。
31. **「腾讯智影」（zenvideo.qq.com）是否有独立的对外开放 API**：本次未找到官方 API 文档。企业侧公开 API 是「腾讯云智能数智人 aPaaS」与「腾讯云模型路由 CMR」，与智影官网账号体系的关系 **未确认**。
32. **腾讯云模型路由 CMR 是否有数字人/口型驱动类模型**：示例只出现通用视频生成模型（`kling-v3`），**是否有数字人模型未确认**。
31. **形象动作库查询接口**：`ActionParams` 提到的「查询形象支持的动作列表」端点路径 **未确认**。

### H. ComfyUI

32. **`/upload/image` 的完整字段**：官方 comms_routes 只写「upload an image」，multipart 字段名（`image` / `type` / `overwrite`）来自常见用法，**官方文档未逐字段确认**。
33. **`/view` 的完整 query 参数**：官方只说「Lots of options, see @routes.get("/view") in server.py」，本文件中的 `filename`/`subfolder`/`type` 来自官方 Python 示例脚本（`script_examples/websockets_api_example.py`），**属于实证可用但非参数表**。
34. **ComfyUI v2 API（`POST /api/v2/jobs`）**：官方已有正式 OpenAPI，但它是 **Comfy Cloud / 托管服务**的接口，**不是自托管 ComfyUI 的接口**，自托管适配器不要混用。

### I. 跨平台均未确认

35. **各平台的「余额查询」端点**：只有 Vidu（`GET /ent/v2/credits`）与 HeyGen（`GET /v3/users/me`）确认；Kling、D-ID、阿里云百炼、火山、腾讯智影**未确认**（Kling 可能通过响应里的 `final_balance_deduction` 拿到，但那是任务级扣费明细，不是账户余额）。
36. **数字人形象「训练 / 克隆」类接口**：Kling（`/v1/general/custom-voices` 是音色克隆）、D-ID（`/scenes/avatars`）确认；**HeyGen 的 `/v3/avatars` 创建数字人形象、Vidu 的形象库、Kling 的形象训练**的具体字段 **未逐项确认**。
37. **Webhook 签名校验算法**：Kling、Vidu 有明确文档（Vidu 是 HMAC，已记录）；**HeyGen 的 Webhook 签名（`POST /v3/webhooks/endpoints/rotate-webhook-signing-secret` 暗示存在签名）算法未确认**；D-ID、阿里云、火山、腾讯**未确认是否有签名**。
