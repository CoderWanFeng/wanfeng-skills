"""平台接口的通用 HTTP 工具。

各平台的请求方式差别很大（Bearer / Token / Basic / 签名），
但「发请求 → 解析 JSON → 轮询直到出结果」这套流程是共通的，这里统一实现，
让各适配器只关心自己的字段名。
"""

from __future__ import annotations

import base64
import mimetypes
import time
from pathlib import Path
from typing import Any, Callable, Optional

import requests

from .base import PlatformError

DEFAULT_TIMEOUT = 180


def read_file_base64(path: str | Path, *, with_prefix: bool = False) -> str:
    """读本地文件并转成 base64。

    `with_prefix` 决定是否带 `data:image/png;base64,` 这样的 MIME 前缀——
    这个细节各平台要求相反（Kling 要纯 base64，Vidu 要带前缀），
    所以做成显式参数，不靠默认值猜。
    """
    path = Path(path)
    if not path.is_file():
        raise PlatformError(f"素材不存在：{path}")
    data = base64.b64encode(path.read_bytes()).decode("ascii")
    if not with_prefix:
        return data
    mime = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
    return f"data:{mime};base64,{data}"


def guess_mime(path: str | Path) -> str:
    return mimetypes.guess_type(Path(path).name)[0] or "application/octet-stream"


def request(
    method: str,
    url: str,
    *,
    headers: Optional[dict] = None,
    json_body: Optional[dict] = None,
    params: Optional[dict] = None,
    files: Optional[dict] = None,
    data: Optional[dict] = None,
    timeout: int = DEFAULT_TIMEOUT,
    retries: int = 2,
    platform: str = "",
) -> dict:
    """发一次 JSON 请求，失败按退避重试。

    重试只覆盖网络层异常与 5xx；4xx 是请求本身的问题，重试没有意义，
    直接抛出并把平台返回的错误信息带出来。
    """
    label = platform or "平台接口"
    last_error: Optional[Exception] = None
    for attempt in range(retries + 1):
        try:
            resp = requests.request(
                method, url, headers=headers, json=json_body, params=params,
                files=files, data=data, timeout=timeout,
            )
            if resp.status_code >= 500:
                raise requests.HTTPError(
                    f"server error {resp.status_code}: {resp.text[:300]}"
                )
            if resp.status_code >= 400:
                raise PlatformError(
                    f"{label} 返回 HTTP {resp.status_code}：{_brief(resp.text)}"
                )
            if not resp.content:
                return {}
            try:
                return resp.json()
            except ValueError:
                raise PlatformError(f"{label} 返回的不是 JSON：{_brief(resp.text)}")
        except PlatformError:
            raise
        except requests.RequestException as exc:
            last_error = exc
            if attempt < retries:
                time.sleep(1.5 * (attempt + 1))
    raise PlatformError(f"{label} 请求失败：{last_error}")


def _brief(text: str, limit: int = 300) -> str:
    text = (text or "").strip().replace("\n", " ")
    return text[:limit] if len(text) > limit else text


def poll(
    fetch: Callable[[], dict],
    *,
    is_done: Callable[[dict], bool],
    is_failed: Callable[[dict], Optional[str]],
    interval: float = 5.0,
    timeout: int = 1800,
    platform: str = "",
) -> dict:
    """轮询任务直到成功或失败。

    `interval` 是官方给的建议间隔下限，不要调得更小，否则会触发限流。
    """
    label = platform or "平台任务"
    deadline = time.time() + timeout
    while time.time() < deadline:
        payload = fetch()
        if is_done(payload):
            return payload
        reason = is_failed(payload)
        if reason:
            raise PlatformError(f"{label}失败：{reason}")
        time.sleep(interval)
    raise PlatformError(f"{label}等待超时（{timeout} 秒）")


def download(url: str, dest: str | Path, *, timeout: int = DEFAULT_TIMEOUT) -> Path:
    """下载成片。

    平台给的链接有效期都很短（最短 1 小时），生成完必须立刻转存。
    """
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    resp = requests.get(url, timeout=timeout)
    resp.raise_for_status()
    dest.write_bytes(resp.content)
    return dest

def upload_multipart(
    url: str,
    path: str | Path,
    *,
    field: str = "file",
    headers: Optional[dict] = None,
    data: Optional[dict] = None,
    platform: str = "",
) -> dict:
    """multipart 上传单个文件，返回解析后的 JSON。"""
    path = Path(path)
    if not path.is_file():
        raise PlatformError(f"素材不存在：{path}")
    with path.open("rb") as handle:
        return request(
            "POST", url, headers=headers,
            files={field: (path.name, handle, guess_mime(path))},
            data=data, platform=platform,
        )


def first_creations(payload: dict, *keys: str) -> Optional[dict]:
    """从形如 `{"data": {"creations": [...]}}` 的响应里取出第一条生成物。"""
    data = payload.get("data") if isinstance(payload.get("data"), dict) else payload
    for key in keys:
        items = data.get(key)
        if isinstance(items, list) and items:
            return items[0]
        if isinstance(items, dict):
            return items
    return None
