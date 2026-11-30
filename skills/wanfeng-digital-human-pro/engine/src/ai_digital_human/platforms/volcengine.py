"""火山引擎 · 数字人（OmniHuman 2.0）适配器。

走智能视觉接口 `CVSync2AsyncSubmitTask`，AWS SigV4 风格签名。
图片可以用 base64 传，音频必须是公网 URL。
官方文档：https://docs.volcengine.com/docs/jimeng-ai/omni-human20-video-generation-interface-documentation
"""

from __future__ import annotations

import datetime as dt
import hashlib
import hmac
from pathlib import Path
from typing import Optional

from ..media.ffmpeg import probe
from .base import DigitalRequest, PlatformAdapter, PlatformError, Quote
from .http import download, poll, request

REGION = "cn-north-1"
SERVICE = "cv"


def _sign(key: bytes, msg: str) -> bytes:
    return hmac.new(key, msg.encode("utf-8"), hashlib.sha256).digest()


class VolcengineAdapter(PlatformAdapter):
    """火山引擎智能视觉数字人。"""

    name = "volcengine"
    label = "火山引擎 数字人"
    docs_url = "https://docs.volcengine.com/docs/jimeng-ai/omni-human20-video-generation-interface-documentation"

    key_env = "VOLCENGINE_ACCESS_KEY"
    secret_env = "VOLCENGINE_SECRET_KEY"
    base_env = "VOLCENGINE_BASE_URL"
    default_base = "https://visual.volcengineapi.com"

    accepts_text = False       # 只接受音频驱动
    accepts_audio = True
    accepts_video_persona = False
    persona_requires_audio = True

    max_seconds = 300.0
    min_seconds = 1.0

    IMAGE_SUFFIXES = {".jpg", ".jpeg", ".png", ".jfif"}
    MAX_IMAGE_MB = 16
    MAX_EDGE_PX = 4096
    MIN_ASPECT = 0.4
    MAX_ASPECT = 2.5
    AUDIO_SUFFIXES = {".mp3"}
    MAX_AUDIO_MB = 100

    def api_key(self) -> str:
        """火山用的是 AK / SK 一对，不是单一 token。"""
        self.load_env()
        import os

        ak = os.getenv(self.key_env, "").strip()
        sk = os.getenv(self.secret_env, "").strip()
        if not ak or not sk:
            raise PlatformError(
                f"火山引擎需要 {self.key_env} 与 {self.secret_env} 两个值（AccessKeyId / SecretAccessKey），"
                "写在技能目录的 .env 里。"
            )
        return f"{ak}:{sk}"

    def _sigv4_headers(self, body: str, query: str = "") -> dict:
        """生成 AWS SigV4 签名头。

        Region 固定 cn-north-1、Service 固定 cv，是火山智能视觉的固定值。
        """
        import os

        credential = self.api_key()
        ak, sk = credential.split(":", 1)
        now = dt.datetime.now(dt.timezone.utc)
        amz_date = now.strftime("%Y%m%dT%H%M%SZ")
        date_stamp = now.strftime("%Y%m%d")
        payload_hash = hashlib.sha256(body.encode("utf-8")).hexdigest()

        headers = {
            "Content-Type": "application/json",
            "Host": self.base_url().replace("https://", "").rstrip("/"),
            "X-Date": amz_date,
            "X-Content-Sha256": payload_hash,
        }
        signed_headers = ";".join(sorted(headers))
        canonical_headers = "".join(
            f"{k.lower()}:{headers[k]}\n" for k in sorted(headers)
        )
        canonical_request = "\n".join([
            "POST",
            "/",
            query,
            canonical_headers,
            signed_headers,
            payload_hash,
        ])
        scope = f"{date_stamp}/{REGION}/{SERVICE}/request"
        string_to_sign = "\n".join([
            "AWS4-HMAC-SHA256",
            amz_date,
            scope,
            hashlib.sha256(canonical_request.encode("utf-8")).hexdigest(),
        ])
        signing_key = _sign(
            _sign(_sign(_sign(f"AWS4{sk}".encode("utf-8"), date_stamp), REGION), SERVICE),
            "request",
        )
        signature = hmac.new(
            signing_key, string_to_sign.encode("utf-8"), hashlib.sha256
        ).hexdigest()
        headers["Authorization"] = (
            f"AWS4-HMAC-SHA256 Credential={ak}/{scope}, "
            f"SignedHeaders={signed_headers}, Signature={signature}"
        )
        return headers

    def inspect(self, req: DigitalRequest) -> tuple[list[str], list[str]]:
        errors: list[str] = []
        warnings: list[str] = []

        persona = req.persona.path
        if req.persona.kind != "image":
            errors.append("火山数字人只接受图片形象，请从视频抽一帧正脸照")
        elif persona is not None:
            if persona.suffix.lower() not in self.IMAGE_SUFFIXES:
                errors.append(
                    f"图片格式 {persona.suffix or '未知'} 不支持，要转成 jpg / jpeg / png"
                )
            size_mb = self.size_mb(persona)
            if size_mb > self.MAX_IMAGE_MB:
                errors.append(f"图片 {size_mb:.1f} MB 超过 {self.MAX_IMAGE_MB} MB 上限")
            info = probe(persona)
            width, height = info["width"], info["height"]
            if width and height:
                if width > self.MAX_EDGE_PX or height > self.MAX_EDGE_PX:
                    errors.append(
                        f"宽高 {width}×{height} 超过 {self.MAX_EDGE_PX} px 上限"
                    )
                aspect = width / height
                if aspect < self.MIN_ASPECT or aspect > self.MAX_ASPECT:
                    errors.append(
                        f"宽高比 {aspect:.2f} 超出 {self.MIN_ASPECT}–{self.MAX_ASPECT}"
                    )

        audio = req.content.audio
        if audio is None:
            if not req.content.audio_url:
                errors.append("火山数字人需要音频驱动")
        else:
            if not audio.is_file():
                errors.append(f"音频文件不存在：{audio}")
            else:
                if audio.suffix.lower() not in self.AUDIO_SUFFIXES:
                    errors.append(f"音频格式 {audio.suffix or '未知'} 不支持，要转成 mp3")
                size_mb = self.size_mb(audio)
                if size_mb > self.MAX_AUDIO_MB:
                    errors.append(f"音频 {size_mb:.1f} MB 超过 {self.MAX_AUDIO_MB} MB 上限")
                duration = probe(audio)["duration"]
                if duration >= self.max_seconds:
                    errors.append(
                        f"音频 {duration:.1f} 秒超过 {self.max_seconds:g} 秒上限"
                    )
            if not req.content.audio_url:
                errors.append(
                    "火山数字人的音频必须是公网链接，请把音频上传到对象存储后把直链给我"
                )

        return errors, warnings

    def quote(self, req: DigitalRequest) -> Quote:
        if not req.content.has_audio:
            raise PlatformError("火山数字人需要音频驱动")
        duration = self.audio_duration(req)
        notes = [
            "火山智能视觉数字人的官方单价页需登录，本次不猜价格",
            "输出固定 720P，最长 300 秒",
        ]
        if duration <= 0:
            notes.append("只给了音频链接，量不到时长，费用以平台账单为准")
        else:
            notes.append(f"音频 {duration:.1f} 秒")
        return Quote(
            platform=self.name,
            label=self.label,
            amount=0.0,
            currency="CNY",
            seconds=duration,
            unit="秒",
            exact=False,
            notes=notes,
        )

    def generate(self, req: DigitalRequest, out_dir: str | Path) -> list[Path]:
        if not req.content.audio_url:
            raise PlatformError("火山数字人需要公网音频链接")
        out_dir = Path(out_dir)
        out_dir.mkdir(parents=True, exist_ok=True)

        from .http import read_file_base64

        body: dict = {
            "req_key": "realman_avatar_picture_omni20_cvtob",
            "binary_data_base64": [read_file_base64(req.persona.path, with_prefix=False)],
            "audio_url": req.content.audio_url,
            "enable_watermark": False,
        }
        if req.prompt:
            body["prompt"] = req.prompt[:2000]

        payload = request(
            "POST",
            f"{self.base_url()}?Action=CVSync2AsyncSubmitTask&Version=2022-08-31",
            headers=self._sigv4_headers(
                __import__("json").dumps(body, ensure_ascii=False)
            ),
            json_body=body,
            platform=self.label,
        )
        if payload.get("code") != 10000:
            raise PlatformError(
                f"火山提交失败：{payload.get('code')} {payload.get('message')}"
            )
        task_id = str((payload.get("data") or {}).get("task_id") or "")
        if not task_id:
            raise PlatformError(f"火山没有返回 task_id：{payload}")

        def fetch() -> dict:
            query_body = {
                "req_key": "realman_avatar_picture_omni20_cvtob",
                "task_id": task_id,
            }
            resp = request(
                "POST",
                f"{self.base_url()}?Action=CVSync2AsyncGetResult&Version=2022-08-31",
                headers=self._sigv4_headers(
                    __import__("json").dumps(query_body, ensure_ascii=False)
                ),
                json_body=query_body,
                platform=self.label,
            )
            # 先判外层 code，再读 data，否则 data 为 null 会炸
            if resp.get("code") != 10000:
                raise PlatformError(
                    f"火山查询失败：{resp.get('code')} {resp.get('message')}"
                )
            return resp.get("data") or {}

        result = poll(
            fetch,
            is_done=lambda d: d.get("status") == "done",
            is_failed=lambda d: (
                "任务已过期或不存在" if d.get("status") in ("expired", "not_found") else None
            ),
            interval=10.0,
            timeout=3600,
            platform=f"{self.label} 任务",
        )
        url = result.get("video_url") or ""
        if not url:
            raise PlatformError(f"火山任务完成但没有返回视频链接：{result}")

        dest = out_dir / "digital.mp4"
        download(url, dest, platform=self.label)
        return [dest]
