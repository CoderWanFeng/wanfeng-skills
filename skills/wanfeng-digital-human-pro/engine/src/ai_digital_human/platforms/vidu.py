"""Vidu 适配器。

走 S2 非实时数字人端点 `/ent/s_avatar/offline`：一张形象图 + 音频或文本 → 数字人视频。
官方文档：https://platform.vidu.com/docs/api-reference/
"""

from __future__ import annotations

from pathlib import Path

from ..media.ffmpeg import concat_videos, probe, split_audio
from .base import DigitalRequest, PlatformAdapter, PlatformError, Quote
from .http import download, poll, read_file_base64, request

# 积分制：1 积分 = 0.03125 元，S2 非实时版 1 积分/秒。
CREDIT_PRICE = 0.03125
# 官方提示：余额低于 45 积分（约 1.4 元）就无法发起任务。
MIN_BALANCE_CREDITS = 45


class ViduAdapter(PlatformAdapter):
    """Vidu 开放平台。"""

    name = "vidu"
    label = "Vidu"
    docs_url = "https://platform.vidu.com/docs/api-reference/"

    key_env = "VIDU_API_KEY"
    base_env = "VIDU_BASE_URL"
    default_base = "https://api.vidu.cn"

    accepts_text = True
    accepts_audio = True
    accepts_video_persona = False
    persona_requires_audio = False

    max_seconds = 300.0
    min_seconds = 1.0

    IMAGE_SUFFIXES = {".png", ".jpeg", ".jpg", ".webp"}
    MAX_IMAGE_MB = 50
    MIN_EDGE_PX = 128
    MAX_EDGE_PX = 4096
    MIN_ASPECT = 0.25
    MAX_ASPECT = 4.0

    AUDIO_SUFFIXES = {".mp3", ".wav", ".m4a", ".aac", ".ogg", ".wma"}
    MAX_AUDIO_MB = 100

    def _headers(self) -> dict:
        # Vidu 用 Token 前缀，不是 Bearer
        return {"Authorization": f"Token {self.api_key()}", "Content-Type": "application/json"}

    def inspect(self, req: DigitalRequest) -> tuple[list[str], list[str]]:
        errors: list[str] = []
        warnings: list[str] = []

        persona = req.persona.path
        if req.persona.kind != "image":
            errors.append("Vidu 数字人只接受图片形象，请从视频抽一帧正脸照")
        else:
            if persona.suffix.lower() not in self.IMAGE_SUFFIXES:
                errors.append(
                    f"图片格式 {persona.suffix or '未知'} 不支持，要转成 png / jpg / jpeg / webp"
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
                    errors.append(f"宽高 {width}×{height} 小于 {self.MIN_EDGE_PX} px 下限")
                aspect = width / height
                if aspect < self.MIN_ASPECT or aspect > self.MAX_ASPECT:
                    errors.append(
                        f"宽高比 {aspect:.2f} 超出 {self.MIN_ASPECT}–{self.MAX_ASPECT}"
                    )

        audio = req.content.audio
        if audio is not None:
            if not audio.is_file():
                errors.append(f"音频文件不存在：{audio}")
            else:
                if audio.suffix.lower() not in self.AUDIO_SUFFIXES:
                    errors.append(
                        f"音频格式 {audio.suffix or '未知'} 不支持，要转成 mp3 / wav / m4a"
                    )
                size_mb = self.size_mb(audio)
                if size_mb > self.MAX_AUDIO_MB:
                    errors.append(f"音频 {size_mb:.1f} MB 超过 {self.MAX_AUDIO_MB} MB 上限")
        elif req.content.text is None:
            errors.append("Vidu 需要音频或文本，二选一")

        return errors, warnings

    def quote(self, req: DigitalRequest) -> Quote:
        if req.content.audio is not None:
            seconds = self.audio_duration(req)
            note = f"音频 {seconds:.1f} 秒，按秒计费"
        elif req.content.text:
            # 文本模式按合成语音时长计费，约 2-3 字/秒
            seconds = len(req.content.text) / 2.5
            note = f"文本 {len(req.content.text)} 字，按合成语音时长估算（约 2.5 字/秒）"
        else:
            raise PlatformError("Vidu 需要音频或文本")

        credits = max(1, int(seconds) + 1)
        return Quote(
            platform=self.name,
            label=self.label,
            amount=round(credits * CREDIT_PRICE, 2),
            currency="CNY",
            seconds=round(seconds, 1),
            unit="秒",
            exact=req.content.audio is not None,
            notes=[
                f"1 积分 = {CREDIT_PRICE} 元，非实时版 1 积分/秒，本次约 {credits} 积分",
                note,
                f"余额需不低于 {MIN_BALANCE_CREDITS} 积分（约 {MIN_BALANCE_CREDITS * CREDIT_PRICE:.2f} 元）才能发起任务",
            ],
        )

    def generate(self, req: DigitalRequest, out_dir: str | Path) -> list[Path]:
        out_dir = Path(out_dir)
        out_dir.mkdir(parents=True, exist_ok=True)

        # Vidu 的 base64 必须带 MIME 前缀
        image_ref = self.persona_ref(req, with_prefix=True)

        body: dict = {"model": "vidu-s2", "image": image_ref}
        if req.content.audio is not None:
            body["audio"] = self.audio_ref(req, with_prefix=True)
        elif req.content.text:
            body["text"] = req.content.text
            if req.content.voice_id:
                body["voice"] = req.content.voice_id
        if req.resolution:
            body["resolution"] = req.resolution.upper()
        body["watermark"] = False

        payload = request(
            "POST", f"{self.base_url()}/ent/s_avatar/offline",
            headers=self._headers(), json_body=body, platform=self.label,
        )
        task_id = str(payload.get("task_id") or "")
        if not task_id:
            raise PlatformError(f"Vidu 没有返回 task_id：{payload}")

        def fetch() -> dict:
            return request(
                "GET", f"{self.base_url()}/ent/v2/tasks/{task_id}/creations",
                headers=self._headers(), platform=self.label,
            )

        result = poll(
            fetch,
            is_done=lambda p: p.get("state") == "success",
            is_failed=lambda p: (
                f"{p.get('err_code', '')} {p.get('err_msg', '')}".strip()
                if p.get("state") == "failed" else None
            ),
            interval=3.0,
            timeout=600,
            platform=f"{self.label} 任务",
        )
        creations = result.get("creations") or []
        if not creations:
            raise PlatformError(f"Vidu 任务完成但没有返回生成物：{result}")
        url = creations[0].get("url") or ""
        if not url:
            raise PlatformError(f"Vidu 任务没有返回视频链接：{result}")

        dest = out_dir / "digital.mp4"
        download(url, dest, platform=self.label)
        return [dest]
