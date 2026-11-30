"""可灵 AI（Kling）适配器。

走 Avatar 端点：一张形象图 + 一段音频 → 说话数字人视频。
官方文档：https://kling.ai/document-api/api/video/avatar.md
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional

from ..media.ffmpeg import concat_videos, probe
from .base import DigitalRequest, PlatformAdapter, PlatformError, Quote
from .http import download, poll, read_file_base64, request

# 官方定价（国际站美元价）：Avatar 数字人 720p 0.056 美元/秒、1080p 0.112 美元/秒。
# 这里换算成人民币报价会随汇率漂移，所以按美元报，标注币种。
AVATAR_PRICE_PER_SECOND = {"720p": 0.056, "1080p": 0.112}
DEFAULT_RESOLUTION = "720p"


class KlingAdapter(PlatformAdapter):
    """可灵 AI 开放平台。"""

    name = "kling"
    label = "可灵 Kling"
    docs_url = "https://kling.ai/document-api/api/video/avatar.md"

    key_env = "KLING_API_KEY"
    base_env = "KLING_BASE_URL"
    default_base = "https://api-singapore.klingai.com"

    accepts_text = False       # 文本要经 TTS 转音频，不在本适配器范围
    accepts_audio = True
    accepts_video_persona = False  # Avatar 只接受图片形象
    persona_requires_audio = True

    max_seconds = 300.0
    min_seconds = 2.0

    IMAGE_SUFFIXES = {".jpg", ".jpeg", ".png"}
    MAX_IMAGE_MB = 10
    MIN_EDGE_PX = 300
    MIN_ASPECT = 0.4   # 1:2.5
    MAX_ASPECT = 2.5   # 2.5:1

    AUDIO_SUFFIXES = {".mp3", ".wav", ".m4a", ".aac"}
    MAX_AUDIO_MB = 5
    MIN_AUDIO_SECONDS = 2.0
    MAX_AUDIO_SECONDS = 300.0

    def _headers(self) -> dict:
        return {"Authorization": f"Bearer {self.api_key()}", "Content-Type": "application/json"}

    def inspect(self, req: DigitalRequest) -> tuple[list[str], list[str]]:
        errors: list[str] = []
        warnings: list[str] = []

        # 形象：只接受图片
        persona = req.persona.path
        if req.persona.kind != "image":
            errors.append("可灵 Avatar 只接受图片形象，请从视频抽一帧正脸照")
        else:
            if persona.suffix.lower() not in self.IMAGE_SUFFIXES:
                errors.append(
                    f"图片格式 {persona.suffix or '未知'} 不支持，要转成 jpg / jpeg / png"
                )
            size_mb = self.size_mb(persona)
            if size_mb > self.MAX_IMAGE_MB:
                errors.append(f"图片 {size_mb:.1f} MB 超过 {self.MAX_IMAGE_MB} MB 上限")
            info = probe(persona)
            width, height = info["width"], info["height"]
            if not width or not height:
                errors.append("读不到图片尺寸，文件可能损坏")
            else:
                if width < self.MIN_EDGE_PX or height < self.MIN_EDGE_PX:
                    errors.append(
                        f"宽高 {width}×{height} 小于 {self.MIN_EDGE_PX} px 下限"
                    )
                aspect = width / height
                if aspect < self.MIN_ASPECT or aspect > self.MAX_ASPECT:
                    errors.append(
                        f"宽高比 {aspect:.2f} 超出 {self.MIN_ASPECT}–{self.MAX_ASPECT}"
                        "（官方要求 1:2.5 ~ 2.5:1）"
                    )

        # 音频
        audio = req.content.audio
        if audio is None:
            if not req.content.audio_url:
                errors.append("可灵 Avatar 需要音频（sound_file 或 TTS 生成的 audio_id）")
        else:
            if not audio.is_file():
                errors.append(f"音频文件不存在：{audio}")
            else:
                if audio.suffix.lower() not in self.AUDIO_SUFFIXES:
                    errors.append(
                        f"音频格式 {audio.suffix or '未知'} 不支持，要转成 mp3 / wav / m4a / aac"
                    )
                size_mb = self.size_mb(audio)
                if size_mb > self.MAX_AUDIO_MB:
                    errors.append(f"音频 {size_mb:.1f} MB 超过 {self.MAX_AUDIO_MB} MB 上限")
                duration = probe(audio)["duration"]
                if duration < self.MIN_AUDIO_SECONDS:
                    errors.append(
                        f"音频只有 {duration:.1f} 秒，不足 {self.MIN_AUDIO_SECONDS:g} 秒下限"
                    )
                elif duration > self.MAX_AUDIO_SECONDS:
                    errors.append(
                        f"音频 {duration:.1f} 秒超过 {self.MAX_AUDIO_SECONDS:g} 秒上限"
                    )
        return errors, warnings

    def quote(self, req: DigitalRequest) -> Quote:
        if not req.content.has_audio:
            raise PlatformError("可灵 Avatar 需要音频")
        duration = self.audio_duration(req)
        price = AVATAR_PRICE_PER_SECOND[DEFAULT_RESOLUTION]
        return Quote(
            platform=self.name,
            label=self.label,
            amount=round(duration * price, 2),
            currency="USD",
            seconds=duration,
            unit="秒",
            exact=True,
            notes=[
                f"Avatar {DEFAULT_RESOLUTION}，{price} 美元/秒（国际站价，中国站价格不同）",
                f"音频 {duration:.1f} 秒，单次请求上限 {self.max_seconds:g} 秒",
            ],
        )

    def generate(self, req: DigitalRequest, out_dir: str | Path) -> list[Path]:
        if req.content.audio is None:
            raise PlatformError("可灵 Avatar 需要音频文件")
        out_dir = Path(out_dir)
        out_dir.mkdir(parents=True, exist_ok=True)

        # 可灵的 base64 必须是无前缀纯 base64
        image_b64 = self.persona_ref(req, with_prefix=False)
        audio_b64 = self.audio_ref(req, with_prefix=False)

        body: dict = {
            "image": image_b64,
            "sound_file": audio_b64,
            "mode": "std",
        }
        if req.prompt:
            body["prompt"] = req.prompt[:2500]
        body["watermark_info"] = {"enabled": False}

        payload = request(
            "POST", f"{self.base_url()}/v1/videos/avatar/image2video",
            headers=self._headers(), json_body=body, platform=self.label,
        )
        data = payload.get("data") or {}
        task_id = str(data.get("task_id") or "")
        if not task_id:
            raise PlatformError(f"可灵没有返回 task_id：{payload}")

        def fetch() -> dict:
            return request(
                "GET", f"{self.base_url()}/v1/videos/avatar/image2video/{task_id}",
                headers=self._headers(), platform=self.label,
            ).get("data") or {}

        result = poll(
            fetch,
            is_done=lambda d: d.get("task_status") == "succeed",
            is_failed=lambda d: (
                d.get("task_status_msg") if d.get("task_status") == "failed" else None
            ),
            interval=5.0,
            timeout=3600,
            platform=f"{self.label} 任务",
        )
        videos = (result.get("task_result") or {}).get("videos") or []
        if not videos:
            raise PlatformError(f"可灵任务完成但没有返回视频：{result}")
        url = videos[0].get("url") or ""
        if not url:
            raise PlatformError(f"可灵任务没有返回视频链接：{result}")

        dest = out_dir / "digital.mp4"
        download(url, dest, platform=self.label)
        return [dest]
