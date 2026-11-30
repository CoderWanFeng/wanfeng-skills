"""阿里云百炼 · 万相数字人（wan2.2-s2v）适配器。

两步流程：先图像检测确认能过，再提交视频生成任务。
只接受公网 URL，本地文件要先换成临时链接。
官方文档：https://help.aliyun.com/zh/model-studio/wan-s2v-api
"""

from __future__ import annotations

from pathlib import Path

from ..media.ffmpeg import probe, split_audio
from .base import DigitalRequest, PlatformAdapter, PlatformError, Quote
from .http import download, poll, request

# 官方定价（元/秒）
PRICE_PER_SECOND = {"480P": 0.5, "720P": 0.9}
DEFAULT_RESOLUTION = "480P"


class WanxiangAdapter(PlatformAdapter):
    """阿里云百炼万相数字人。"""

    name = "wanxiang"
    label = "阿里云百炼 万相数字人"
    docs_url = "https://help.aliyun.com/zh/model-studio/wan-s2v-api"

    key_env = "DASHSCOPE_API_KEY"
    base_env = "DASHSCOPE_BASE_URL"
    default_base = ""  # 必须显式填 https://{WorkspaceId}.cn-beijing.maas.aliyuncs.com

    accepts_text = False       # 只接受音频驱动
    accepts_audio = True
    accepts_video_persona = False
    persona_requires_audio = True

    max_seconds = 20.0        # 音频硬限制：< 20 秒
    min_seconds = 1.0

    IMAGE_SUFFIXES = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}
    MIN_EDGE_PX = 400
    MAX_EDGE_PX = 7000
    AUDIO_SUFFIXES = {".wav", ".mp3"}
    MAX_AUDIO_MB = 15

    def _headers(self) -> dict:
        return {"Authorization": f"Bearer {self.api_key()}", "Content-Type": "application/json"}

    def inspect(self, req: DigitalRequest) -> tuple[list[str], list[str]]:
        errors: list[str] = []
        warnings: list[str] = []

        if not req.persona.url:
            errors.append(
                "万相数字人只接受公网图片链接，请把形象照上传到 OSS 后把直链给我"
            )
        else:
            persona = req.persona.path
            if persona is not None and persona.suffix.lower() not in self.IMAGE_SUFFIXES:
                errors.append(
                    f"图片格式 {persona.suffix or '未知'} 不支持，要转成 jpg / jpeg / png / bmp / webp"
                )
            elif persona is not None:
                info = probe(persona)
                width, height = info["width"], info["height"]
                if width and height:
                    if width < self.MIN_EDGE_PX or height < self.MIN_EDGE_PX:
                        errors.append(
                            f"宽高 {width}×{height} 小于 {self.MIN_EDGE_PX} px 下限"
                        )
                    if width > self.MAX_EDGE_PX or height > self.MAX_EDGE_PX:
                        errors.append(
                            f"宽高 {width}×{height} 超过 {self.MAX_EDGE_PX} px 上限"
                        )

        audio = req.content.audio
        if audio is None:
            if not req.content.audio_url:
                errors.append("万相数字人需要音频驱动")
            else:
                warnings.append(
                    "只给了音频链接，量不到时长，费用只能等平台账单为准"
                )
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
                if duration >= self.max_seconds:
                    errors.append(
                        f"音频 {duration:.1f} 秒超过 {self.max_seconds:g} 秒硬上限，"
                        "需要先切短（可切多段分别生成再拼接）"
                    )
            if not req.content.audio_url:
                errors.append(
                    "万相数字人只接受公网音频链接，请把音频上传到 OSS 后把直链给我"
                )

        return errors, warnings

    def quote(self, req: DigitalRequest) -> Quote:
        if not req.content.has_audio:
            raise PlatformError("万相数字人需要音频驱动")
        duration = self.audio_duration(req)
        price = PRICE_PER_SECOND[DEFAULT_RESOLUTION]
        notes = [
            f"{DEFAULT_RESOLUTION}，{price} 元/秒",
            "另：图像检测接口每次请求固定计 1 张图（0.025 元），检测不通过也计费",
        ]
        if duration <= 0:
            notes.append("只给了音频链接，量不到时长，费用以平台账单为准")
            return Quote(
                platform=self.name,
                label=self.label,
                amount=0.0,
                currency="CNY",
                seconds=0.0,
                unit="秒",
                exact=False,
                notes=notes,
            )
        notes.append(f"音频 {duration:.1f} 秒，单次上限 {self.max_seconds:g} 秒")
        return Quote(
            platform=self.name,
            label=self.label,
            amount=round(duration * price, 2),
            currency="CNY",
            seconds=duration,
            unit="秒",
            exact=True,
            notes=notes,
        )

    def generate(self, req: DigitalRequest, out_dir: str | Path) -> list[Path]:
        if not req.persona.url:
            raise PlatformError("万相数字人需要公网图片链接")
        if not req.content.audio_url:
            raise PlatformError("万相数字人需要公网音频链接")
        out_dir = Path(out_dir)
        out_dir.mkdir(parents=True, exist_ok=True)
        base = self.base_url()

        # 第 1 步：图像检测
        detect = request(
            "POST",
            f"{base}/api/v1/services/aigc/image2video/face-detect",
            headers=self._headers(),
            json_body={
                "model": "wan2.2-s2v-detect",
                "input": {"image_url": req.persona.url},
            },
            platform=self.label,
        )
        output = detect.get("output") or {}
        if not output.get("check_pass"):
            raise PlatformError(
                f"万相图像检测未通过：{output.get('code', '')} {output.get('message', '')}".strip()
            )

        # 第 2 步：提交生成
        resolution = (req.resolution or DEFAULT_RESOLUTION).upper()
        body: dict = {
            "model": "wan2.2-s2v",
            "input": {
                "image_url": req.persona.url,
                "audio_url": req.content.audio_url,
            },
            "parameters": {"resolution": resolution},
        }
        if req.prompt:
            body["parameters"]["prompt"] = req.prompt

        payload = request(
            "POST",
            f"{base}/api/v1/services/aigc/image2video/video-synthesis",
            headers={**self._headers(), "X-DashScope-Async": "enable"},
            json_body=body,
            platform=self.label,
        )
        task_id = str((payload.get("output") or {}).get("task_id") or "")
        if not task_id:
            raise PlatformError(f"万相没有返回 task_id：{payload}")

        def fetch() -> dict:
            return request(
                "GET", f"{base}/api/v1/tasks/{task_id}",
                headers=self._headers(), platform=self.label,
            )

        result = poll(
            fetch,
            is_done=lambda p: (p.get("output") or {}).get("task_status") == "SUCCEEDED",
            is_failed=lambda p: (
                f"{(p.get('output') or {}).get('code', '')} "
                f"{(p.get('output') or {}).get('message', '')}".strip()
                if (p.get("output") or {}).get("task_status") in ("FAILED", "CANCELED")
                else None
            ),
            interval=15.0,
            timeout=1800,
            platform=f"{self.label} 任务",
        )
        results = (result.get("output") or {}).get("results") or []
        if not results:
            raise PlatformError(f"万相任务完成但没有返回结果：{result}")
        url = results[0].get("video_url") or ""
        if not url:
            raise PlatformError(f"万相任务没有返回视频链接：{result}")

        dest = out_dir / "digital.mp4"
        download(url, dest, platform=self.label)
        return [dest]
