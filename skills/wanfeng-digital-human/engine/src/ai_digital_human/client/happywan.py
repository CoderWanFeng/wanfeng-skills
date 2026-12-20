"""千问AI平台（DashScope）HappyWan 视频生成客户端。

与 MiniMax 那套接口不是一个平台，接法也不一样：

- 接入地址形如 ``https://cn-beijing.maas.qianwenaiapi.com/api/v1``，密钥读 ``DASHSCOPE_API_KEY``；
- 建任务 ``POST /services/aigc/video-generation/video-synthesis``，必须带 ``X-DashScope-Async: enable``
  （缺这个头接口只回「不支持同步调用」）；
- 查任务 ``GET /tasks/{task_id}``，结果里的 ``video_url`` 只活 24 小时，拿到就要转存。

素材有两种给法：

- **上传换临时 URL**（官方推荐）：先取上传凭证，再直传临时存储空间，换来 ``oss://`` URL，48 小时有效；
  调用模型时要带 ``X-DashScope-OssResourceResolve: enable``，否则服务端认不出 OSS 内部协议。
- **Base64 直传**（兜底）：图片与音频可以接受 ``data:{MIME};base64,...``，视频不支持。
"""

from __future__ import annotations

import base64
import os
import time
from pathlib import Path
from typing import Any, Optional

import requests

from .base import load_env_file

TIMEOUT = 300

# 各地域接入地址。Key 与地址必须同地域，跨地域拿不到彼此的文件与任务。
REGIONS: dict[str, str] = {
    "cn-beijing": "https://cn-beijing.maas.qianwenaiapi.com/api/v1",
    "ap-southeast-1": "https://ap-southeast-1.maas.qianwenaiapi.com/api/v1",
    "us-east-1": "https://us-east-1.maas.qianwenaiapi.com/api/v1",
    "cn-hongkong": "https://cn-hongkong.maas.qianwenaiapi.com/api/v1",
    "ap-northeast-1": "https://ap-northeast-1.maas.qianwenaiapi.com/api/v1",
    "eu-central-1": "https://eu-central-1.maas.qianwenaiapi.com/api/v1",
}
DEFAULT_REGION = "cn-beijing"

# 模型 → 支持的输出分辨率。只有优速版能出 4K（4K 走 10bit + H.265）。
MODEL_RESOLUTIONS: dict[str, tuple[str, ...]] = {
    "happywan": ("480P", "720P", "1080P"),
    "happywan-prime": ("480P", "720P", "1080P", "4K"),
    "happywan-prime-us": ("480P", "720P", "1080P"),
}

# 单次请求的时长区间，秒。-1 表示交给模型自己定。
MIN_DURATION = 2
MAX_DURATION = 45

# 参考素材类型。first_frame / last_frame 与 reference_* 互斥，不能混在一次请求里。
MEDIA_TYPES = (
    "first_frame",
    "last_frame",
    "reference_image",
    "reference_video",
    "reference_audio",
)

# 可以用 Base64 直传的素材类型；视频必须走上传。
BASE64_TYPES = {"first_frame", "last_frame", "reference_image", "reference_audio"}

# Base64 data URL 用的 MIME。mimetypes 对 .wav 给的是 audio/x-wav，接口不认，手写映射。
IMAGE_MIME = {
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".png": "image/png",
    ".bmp": "image/bmp",
    ".webp": "image/webp",
    ".heic": "image/heic",
    ".heif": "image/heif",
    ".tiff": "image/tiff",
    ".gif": "image/gif",
}
AUDIO_MIME = {
    ".wav": "audio/wav",
    ".mp3": "audio/mpeg",
}


class HappyWanError(RuntimeError):
    """平台返回错误码时抛出。"""

    def __init__(self, code: str, message: str, request_id: str = "") -> None:
        super().__init__(
            f"[{code}] {message}" + (f" (request_id={request_id})" if request_id else "")
        )
        self.code = code
        self.message = message
        self.request_id = request_id


def api_base() -> str:
    """按配置返回接口根地址。"""
    explicit = os.getenv("DASHSCOPE_BASE_URL", "").strip()
    if explicit:
        return explicit.rstrip("/")
    region = (os.getenv("DH_HAPPYWAN_REGION", "") or "").strip().lower()
    if not region:
        region = DEFAULT_REGION
    if region not in REGIONS:
        raise RuntimeError(
            f"未知的千问AI平台地域 {region!r}，只能是 {' / '.join(REGIONS)}"
        )
    return REGIONS[region]


def api_key() -> str:
    load_env_file()
    key = os.getenv("DASHSCOPE_API_KEY", "").strip()
    if not key:
        raise RuntimeError(
            "环境变量 DASHSCOPE_API_KEY 未设置。HappyWan 走千问AI平台，"
            "需要该平台的 API Key（与上传素材用同一个账号下的 Key）。"
        )
    return key


def headers(extra: Optional[dict] = None) -> dict:
    base = {"Authorization": f"Bearer {api_key()}"}
    base.update(extra or {})
    return base


def _raise_for_payload(payload: dict) -> dict:
    """DashScope 把错误放在响应顶层的 code / message 里。"""
    code = payload.get("code")
    if code:
        raise HappyWanError(
            str(code),
            str(payload.get("message") or "unknown error"),
            str(payload.get("request_id") or ""),
        )
    return payload


def request_json(
    method: str,
    url: str,
    *,
    json_body: Optional[dict] = None,
    params: Optional[dict] = None,
    headers_extra: Optional[dict] = None,
    retries: int = 2,
    timeout: int = TIMEOUT,
) -> dict:
    """发起 JSON 请求，服务端错误时按退避重试。"""
    last_error: Optional[Exception] = None
    for attempt in range(retries + 1):
        try:
            resp = requests.request(
                method,
                url,
                headers=headers({"Content-Type": "application/json", **(headers_extra or {})}),
                params=params,
                json=json_body,
                timeout=timeout,
            )
            if resp.status_code >= 500:
                raise requests.HTTPError(
                    f"server error {resp.status_code}: {resp.text[:200]}"
                )
            resp.raise_for_status()
            return _raise_for_payload(resp.json())
        except (requests.RequestException, HappyWanError) as exc:
            last_error = exc
            if attempt < retries:
                time.sleep(1.5 * (attempt + 1))
    raise last_error  # type: ignore[misc]


def upload_file(path: str | Path, *, model: str = "happywan") -> str:
    """把本地文件传上临时存储空间，返回 ``oss://`` 临时 URL（48 小时有效）。

    三步：取上传凭证 → 直传 OSS → 拼 URL。凭证只有 5 分钟有效期，
    过期了重新取一次即可。
    """
    path = Path(path)
    if not path.is_file():
        raise FileNotFoundError(f"文件不存在：{path}")

    policy = request_json(
        "GET",
        f"{api_base()}/uploads",
        params={"action": "getPolicy", "model": model},
        headers_extra={"Content-Type": "application/json"},
        retries=1,
    )
    data = policy.get("data") or {}
    for field in ("policy", "signature", "upload_dir", "upload_host", "oss_access_key_id"):
        if not data.get(field):
            raise HappyWanError("bad_policy", f"上传凭证缺少 {field} 字段")

    key = f"{data['upload_dir']}/{path.name}"
    with path.open("rb") as fh:
        resp = requests.post(
            data["upload_host"],
            # 缺这个头，服务端认不出 OSS 内部协议，会报「URL 无效」
            headers={"X-DashScope-OssResourceResolve": "enable"},
            data={
                "OSSAccessKeyId": data["oss_access_key_id"],
                "policy": data["policy"],
                "Signature": data["signature"],
                "key": key,
                "x-oss-object-acl": data.get("x_oss_object_acl") or "private",
                "x-oss-forbid-overwrite": data.get("x_oss_forbid_overwrite") or "true",
                "success_action_status": "200",
            },
            files={"file": (path.name, fh)},
            timeout=TIMEOUT,
        )
    resp.raise_for_status()
    return f"oss://{key}"


def data_url(path: str | Path) -> str:
    """把本地图片或音频编码成 Base64 data URL。"""
    path = Path(path)
    suffix = path.suffix.lower()
    mime = IMAGE_MIME.get(suffix) or AUDIO_MIME.get(suffix)
    if not mime:
        raise ValueError(f"不支持用 Base64 直传 {suffix or path.name}")
    payload = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"data:{mime};base64,{payload}"


def media_ref(
    path: str | Path,
    media_type: str,
    *,
    model: str = "happywan",
    allow_base64: bool = True,
) -> str:
    """把本地素材变成接口能吃的 URL。

    优先上传换临时 URL；上传不通时，图片与音频可以退回 Base64
    （大文件别这么干，请求体会被撑大）。视频没有 Base64 这条退路。
    """
    try:
        return upload_file(path, model=model)
    except Exception as exc:
        if not allow_base64 or media_type not in BASE64_TYPES:
            raise
        print(f"  提示：上传 {Path(path).name} 失败（{exc}），改用 Base64 直传")
        return data_url(path)


def media_item(media_type: str, url: str) -> dict:
    """构造 input.media 的一项。"""
    if media_type not in MEDIA_TYPES:
        raise ValueError(f"未知的素材类型：{media_type}")
    return {"type": media_type, "url": url}


def create_happywan_task(
    *,
    prompt: str = "",
    media: Optional[list] = None,
    model: str = "happywan",
    resolution: str = "1080P",
    ratio: str = "adaptive",
    duration: int = -1,
    audio: bool = True,
    reference_task_type: str = "auto",
    dynamic_range: str = "sdr",
    output_format: str = "mp4",
    watermark: bool = False,
) -> str:
    """创建视频生成任务，返回 task_id。

    reference_task_type 决定任务形态：auto 文生/图生、reference 参考生、
    edit 视频编辑、extend 视频延长。参考生视频用 reference。
    """
    # 定价表里 4K HDR 是单独一档，接口侧是 4K + dynamic_range=hdr 两个参数，
    # 先拆开再做校验。
    if resolution.endswith("-HDR"):
        resolution = resolution[: -len("-HDR")]
        dynamic_range = "hdr"
    if model not in MODEL_RESOLUTIONS:
        raise ValueError(f"未知模型：{model}")
    if resolution not in MODEL_RESOLUTIONS[model]:
        raise ValueError(
            f"{model} 不支持分辨率 {resolution}，可选：{' / '.join(MODEL_RESOLUTIONS[model])}"
        )
    if not (-1 <= duration <= MAX_DURATION):
        raise ValueError(f"duration 超出范围：{duration}（允许 -1 或 2–45）")
    if not prompt.strip() and not media:
        raise ValueError("prompt 与 media 至少要有一个")
    if reference_task_type not in ("auto", "reference", "edit", "extend"):
        raise ValueError(f"未知的 reference_task_type：{reference_task_type}")

    body: dict[str, Any] = {
        "model": model,
        "input": {},
        "parameters": {
            "reference_task_type": reference_task_type,
            "resolution": resolution,
            "ratio": ratio,
            "duration": duration,
            "audio": audio,
            "output_format": output_format,
            "watermark": watermark,
        },
    }
    if prompt.strip():
        body["input"]["prompt"] = prompt
    if media:
        body["input"]["media"] = media
    if dynamic_range != "sdr":
        # 只有优速版 + 4K 才允许 hdr，其余组合传了会被拒
        body["parameters"]["dynamic_range"] = dynamic_range

    payload = request_json(
        "POST",
        f"{api_base()}/services/aigc/video-generation/video-synthesis",
        json_body=body,
        headers_extra={"X-DashScope-Async": "enable"},
    )
    task_id = (payload.get("output") or {}).get("task_id")
    if not task_id:
        raise HappyWanError(
            "no_task_id",
            "接口没有返回 task_id",
            str(payload.get("request_id") or ""),
        )
    return str(task_id)


def get_happywan_task(task_id: str) -> dict:
    """查询任务状态与结果，返回 output 段。"""
    payload = request_json("GET", f"{api_base()}/tasks/{task_id}", retries=1)
    return payload.get("output") or {}


def wait_happywan_task(task_id: str, *, timeout: int = 1800, interval: int = 15) -> dict:
    """轮询直到任务成功或失败。

    官方建议每隔 15 秒查一次；排队中（PENDING）不是失败，别重复提交同一个任务。
    """
    deadline = time.time() + timeout
    while time.time() < deadline:
        output = get_happywan_task(task_id)
        status = output.get("task_status")
        if status == "SUCCEEDED":
            return output
        if status in ("FAILED", "CANCELED"):
            raise HappyWanError(
                str(output.get("code") or status),
                str(output.get("message") or "未知原因"),
                str(output.get("task_id") or ""),
            )
        time.sleep(interval)
    raise TimeoutError(f"等待视频任务超时（{timeout}s）：{task_id}")


def download_video(url: str, dest: str | Path) -> Path:
    """下载生成的视频（下载链接 24 小时后失效，生成后应立即转存）。"""
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    resp = requests.get(url, timeout=TIMEOUT)
    resp.raise_for_status()
    dest.write_bytes(resp.content)
    return dest
