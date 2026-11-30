"""HeyGen 适配器。

走 Avatar 6 Model API：一张参考图 + 一段音频 → 数字人视频。
不需要预先在 HeyGen 后台建形象。
官方文档：https://developers.heygen.com/docs/models/avatar-6.md
"""

from __future__ import annotations

from pathlib import Path

from ..media.ffmpeg import probe
from .base import DigitalRequest, PlatformAdapter, PlatformError, Quote
from .http import download, poll, request


class HeyGenAdapter(PlatformAdapter):
    """HeyGen v3 API。"""

    name = "heygen"
    label = "HeyGen"
    docs_url = "https://developers.heygen.com/docs/models/avatar-6.md"

    key_env = "HEYGEN_API_KEY"
    base_env = "HEYGEN_BASE_URL"
    default_base = "https://api.heygen.com"

    accepts_text = False       # 文本需经 TTS 转音频
    accepts_audio = True
    accepts_video_persona = False  # 真人参考视频仅 Enterprise 权限可用
    persona_requires_audio = True

    max_seconds = 600.0
    min_seconds = 1.0

    IMAGE_SUFFIXES = {".jpg", ".jpeg", ".png"}
    MAX_IMAGE_MB = 32
    MAX_AUDIO_MB = 50
    AUDIO_SUFFIXES = {".wav", ".mp3"}

    def _headers(self) -> dict:
        return {"X-Api-Key": self.api_key(), "Content-Type": "application/json"}

    def inspect(self, req: DigitalRequest) -> tuple[list[str], list[str]]:
        errors: list[str] = []
        warnings: list[str] = []

        persona = req.persona.path
        if req.persona.kind != "image":
            errors.append("HeyGen Avatar 6 只接受图片参考，请从视频抽一帧正脸照")
        else:
            if persona.suffix.lower() not in self.IMAGE_SUFFIXES:
                errors.append(
                    f"图片格式 {persona.suffix or '未知'} 不支持，要转成 jpg / jpeg / png"
                )
            size_mb = self.size_mb(persona)
            if size_mb > self.MAX_IMAGE_MB:
                errors.append(f"图片 {size_mb:.1f} MB 超过 {self.MAX_IMAGE_MB} MB 上限")

        audio = req.content.audio
        if audio is None:
            errors.append("HeyGen Avatar 6 需要音频文件驱动")
        else:
            if not audio.is_file():
                errors.append(f"音频文件不存在：{audio}")
            else:
                if audio.suffix.lower() not in self.AUDIO_SUFFIXES:
                    errors.append(
                        f"音频格式 {audio.suffix or '未知'} 不支持，要转成 wav / mp3"
                    )
                size_mb = self.size_mb(audio)
                if size_mb > self.MAX_AUDIO_MB:
                    errors.append(f"音频 {size_mb:.1f} MB 超过 {self.MAX_AUDIO_MB} MB 上限")
                duration = probe(audio)["duration"]
                if duration > self.max_seconds:
                    errors.append(
                        f"音频 {duration:.1f} 秒超过 {self.max_seconds:g} 秒上限"
                    )
        return errors, warnings

    def quote(self, req: DigitalRequest) -> Quote:
        if req.content.audio is None:
            raise PlatformError("HeyGen Avatar 6 需要音频驱动")
        duration = self.audio_duration(req)
        return Quote(
            platform=self.name,
            label=self.label,
            amount=0.0,
            currency="USD",
            seconds=duration,
            unit="秒",
            exact=False,
            notes=[
                "HeyGen 按 credit 计费，不是按秒",
                "具体单价需登录 platform.heygen.com/pricing 查看，本次不猜价格",
                "service_tier=fast 按 2 倍单价计费",
                f"音频 {duration:.1f} 秒，成片时长与音频一致",
            ],
        )

    def generate(self, req: DigitalRequest, out_dir: str | Path) -> list[Path]:
        if req.content.audio is None:
            raise PlatformError("HeyGen Avatar 6 需要音频驱动")
        out_dir = Path(out_dir)
        out_dir.mkdir(parents=True, exist_ok=True)

        from .http import read_file_base64

        body: dict = {
            "model": "heygen-avatar-6",
            "reference_images": [
                {
                    "type": "base64",
                    "media_type": "image/png" if req.persona.path.suffix.lower() == ".png"
                    else "image/jpeg",
                    "data": read_file_base64(req.persona.path, with_prefix=False),
                }
            ],
            "audio": {
                "type": "base64",
                "media_type": "audio/wav" if req.content.audio.suffix.lower() == ".wav"
                else "audio/mpeg",
                "data": read_file_base64(req.content.audio, with_prefix=False),
            },
        }
        if req.resolution:
            body["resolution"] = req.resolution
        if req.prompt:
            body["motion_prompt"] = req.prompt[:1200]

        payload = request(
            "POST", f"{self.base_url()}/v3/models/avatars",
            headers=self._headers(), json_body=body, platform=self.label,
        )
        data = payload.get("data") or {}
        video_id = str(data.get("video_id") or "")
        if not video_id:
            raise PlatformError(f"HeyGen 没有返回 video_id：{payload}")

        def fetch() -> dict:
            return request(
                "GET", f"{self.base_url()}/v3/models/videos/{video_id}",
                headers=self._headers(), platform=self.label,
            ).get("data") or {}

        result = poll(
            fetch,
            is_done=lambda d: d.get("status") == "completed",
            is_failed=lambda d: (
                f"{d.get('failure_code', '')} {d.get('failure_message', '')}".strip()
                if d.get("status") in ("failed", "cancelled") else None
            ),
            interval=10.0,
            timeout=3600,
            platform=f"{self.label} 任务",
        )
        url = result.get("video_url") or ""
        if not url:
            raise PlatformError(f"HeyGen 任务完成但没有返回视频链接：{result}")

        dest = out_dir / "digital.mp4"
        download(url, dest, platform=self.label)
        return [dest]
