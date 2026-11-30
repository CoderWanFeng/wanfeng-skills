"""D-ID 适配器。

走 V2 照片数字人 `/talks`：形象图 URL + 文本或音频 → 说话头像视频。
D-ID 只接受公网 URL，不支持 base64。
官方文档：https://docs.d-id.com/reference/talks-standard-avatars.md
"""

from __future__ import annotations

import base64
from pathlib import Path

from ..media.ffmpeg import probe
from .base import DigitalRequest, PlatformAdapter, PlatformError, Quote
from .http import download, poll, request


class DidAdapter(PlatformAdapter):
    """D-ID API。"""

    name = "did"
    label = "D-ID"
    docs_url = "https://docs.d-id.com/reference/talks-standard-avatars.md"

    key_env = "DID_API_KEY"
    base_env = "DID_BASE_URL"
    default_base = "https://api.d-id.com"

    accepts_text = True
    accepts_audio = True
    accepts_video_persona = False
    persona_requires_audio = False

    max_seconds = 600.0
    min_seconds = 1.0

    IMAGE_SUFFIXES = {".jpg", ".jpeg", ".png"}
    AUDIO_SUFFIXES = {".m4a", ".flac", ".mp3", ".mp4", ".wav"}

    def _headers(self) -> dict:
        # D-ID 用 Basic 认证，Key 是「用户名:密码」对
        key = self.api_key()
        encoded = base64.b64encode(key.encode("utf-8")).decode("ascii")
        return {"Authorization": f"Basic {encoded}", "Content-Type": "application/json"}

    def inspect(self, req: DigitalRequest) -> tuple[list[str], list[str]]:
        errors: list[str] = []
        warnings: list[str] = []

        # D-ID 强制要公网 URL
        if not req.persona.url:
            errors.append(
                "D-ID 只接受公网图片链接，请把形象照传到对象存储后把直链给我"
            )
        elif req.persona.kind == "video":
            errors.append("D-ID 照片数字人只接受图片，请从视频抽一帧正脸照")

        if req.content.has_audio:
            if not req.content.audio_url:
                errors.append(
                    "D-ID 只接受公网音频链接，请把音频传到对象存储后把直链给我"
                )
        elif req.content.text is None:
            errors.append("D-ID 需要音频或文本，二选一")

        return errors, warnings

    def quote(self, req: DigitalRequest) -> Quote:
        if req.content.has_audio:
            duration = self.audio_duration(req)
        elif req.content.text:
            duration = len(req.content.text) / 2.5
        else:
            raise PlatformError("D-ID 需要音频或文本")

        notes = [
            "D-ID 是订阅制，按 credit 折算可用分钟数，不是按次扣费",
            "Build 套餐 $14.4/月 ≈ 16 分钟离线视频，Launch $35/月 ≈ 45 分钟",
        ]
        if duration <= 0:
            notes.append("只给了音频链接，量不到时长，消耗以平台账单为准")
        else:
            notes.append(f"成片约 {duration:.1f} 秒")
        return Quote(
            platform=self.name,
            label=self.label,
            amount=0.0,
            currency="USD",
            seconds=duration,
            unit="秒",
            exact=False,
            notes=notes,
        )

    def generate(self, req: DigitalRequest, out_dir: str | Path) -> list[Path]:
        if not req.persona.url:
            raise PlatformError("D-ID 需要公网图片链接")
        out_dir = Path(out_dir)
        out_dir.mkdir(parents=True, exist_ok=True)

        if req.content.has_audio:
            if not req.content.audio_url:
                raise PlatformError("D-ID 需要公网音频链接")
            script = {"type": "audio", "audio_url": req.content.audio_url}
        else:
            script = {"type": "text", "input": req.content.text}
            if req.content.voice_id:
                script["provider"] = {
                    "type": "microsoft",
                    "voice_id": req.content.voice_id,
                }

        body = {
            "source_url": req.persona.url,
            "script": script,
            "config": {"stitch": True, "result_format": "mp4"},
        }

        payload = request(
            "POST", f"{self.base_url()}/talks",
            headers=self._headers(), json_body=body, platform=self.label,
        )
        talk_id = str(payload.get("id") or "")
        if not talk_id:
            raise PlatformError(f"D-ID 没有返回 id：{payload}")

        def fetch() -> dict:
            return request(
                "GET", f"{self.base_url()}/talks/{talk_id}",
                headers=self._headers(), platform=self.label,
            )

        result = poll(
            fetch,
            is_done=lambda p: p.get("status") == "done",
            is_failed=lambda p: (
                str((p.get("result_url") or "") or p.get("status"))
                if p.get("status") in ("error", "rejected") else None
            ),
            interval=5.0,
            timeout=1800,
            platform=f"{self.label} 任务",
        )
        url = result.get("result_url") or ""
        if not url:
            raise PlatformError(f"D-ID 任务完成但没有返回视频链接：{result}")

        dest = out_dir / "digital.mp4"
        download(url, dest, platform=self.label)
        return [dest]
