"""MiniMax H3 适配器。

MiniMax 是「参考音频驱动口型」的路线：把音频和形象一起喂给视频模型，
模型生成嘴型对得上的说话画面。

接口细节见 `references/platform-apis.md` 的 MiniMax 一节。
"""

from __future__ import annotations

import shutil
from pathlib import Path
from typing import Optional

from ..client.files import upload_file
from ..client.video import (
    content_item_audio,
    content_item_image,
    content_item_text,
    content_item_video,
    create_video_task,
    download_video,
    wait_video_task,
)
from ..media.ffmpeg import (
    concat_videos,
    mux_audio,
    normalize_ratio,
    probe,
    resolve_ratio,
    split_audio,
)
from .base import (
    Content,
    DigitalRequest,
    PlatformAdapter,
    PlatformError,
    Quote,
)


class MiniMaxAdapter(PlatformAdapter):
    """MiniMax 开放平台（H3 系列）。"""

    name = "minimax"
    label = "MiniMax H3"
    docs_url = "https://platform.minimaxi.com/document/video_generation"

    key_env = "MINIMAX_API_KEY"
    base_env = "MINIMAX_BASE_URL"
    default_base = "https://api.minimax.cn"

    accepts_text = False       # 文本稿由 TTS 处理，不在本适配器范围
    accepts_audio = True
    accepts_video_persona = True
    persona_requires_audio = True

    max_seconds = 15.0
    min_seconds = 4.0

    # ---- 官方硬性限制 ----
    IMAGE_SUFFIXES = {".jpg", ".jpeg", ".png", ".webp", ".heic", ".heif"}
    SUPPORTED_VIDEO_SUFFIXES = {".mp4", ".mov"}
    VIDEO_CODECS = {"h264", "hevc"}
    MIN_EDGE_PX = 256
    MAX_EDGE_PX = 5760
    MIN_ASPECT = 0.4
    MAX_ASPECT = 2.5
    MIN_FPS = 23.976
    MAX_FPS = 60.0
    MAX_IMAGE_MB = 30
    MAX_VIDEO_MB = 50
    MIN_REFERENCE_SECONDS = 2.0
    MAX_REFERENCE_SECONDS = 15.0
    RECOMMENDED_EDGE_PX = 720

    # ---- 计费（元/秒）----
    VIDEO_TIERS: dict[tuple[str, str], float] = {
        ("MiniMax-H3", "768P"): 0.50,
        ("MiniMax-H3", "2K"): 0.80,
        ("MiniMax-H3-Highspeed", "480P"): 0.26,
        ("MiniMax-H3-Highspeed", "768P"): 0.40,
        ("MiniMax-H3-Lite", "480P"): 0.16,
        ("MiniMax-H3-Lite", "768P"): 0.26,
        ("MiniMax-H3-Max", "480P"): 0.33,
        ("MiniMax-H3-Max", "768P"): 0.50,
    }
    DEFAULT_MODEL = "MiniMax-H3"
    DEFAULT_RESOLUTION = "768P"

    def model(self, req: DigitalRequest) -> str:
        return req.resolution and "" or self.DEFAULT_MODEL

    # ------------------------------------------------------------------
    def inspect(self, req: DigitalRequest) -> tuple[list[str], list[str]]:
        errors: list[str] = []
        warnings: list[str] = []
        persona = req.persona.path
        if persona is None:
            errors.append("没有形象素材")
            return errors, warnings
        size_mb = self.size_mb(persona)

        if req.persona.kind == "image":
            if persona.suffix.lower() not in self.IMAGE_SUFFIXES:
                errors.append(
                    f"图片格式 {persona.suffix or '未知'} 不支持，要转成 jpg / png / webp"
                )
            if size_mb > self.MAX_IMAGE_MB:
                errors.append(f"图片 {size_mb:.1f} MB 超过 {self.MAX_IMAGE_MB} MB 上限")
        else:
            if persona.suffix.lower() not in self.SUPPORTED_VIDEO_SUFFIXES:
                errors.append(
                    f"视频容器 {persona.suffix or '未知'} 不支持，要转成 mp4 / mov"
                )
            if size_mb > self.MAX_VIDEO_MB:
                errors.append(f"视频 {size_mb:.1f} MB 超过 {self.MAX_VIDEO_MB} MB 上限")

        info = probe(persona)
        width = info["display_width"] if req.persona.kind == "video" else info["width"]
        height = info["display_height"] if req.persona.kind == "video" else info["height"]
        if not width or not height:
            errors.append("读不到素材尺寸，文件可能损坏")
            return errors, warnings

        if req.persona.kind == "video":
            codec = (info.get("codec") or "").lower()
            if codec and codec not in self.VIDEO_CODECS:
                errors.append(f"视频编码 {codec} 不支持，要 H.264 / H.265")
            duration = info.get("duration") or 0.0
            if duration > self.MAX_REFERENCE_SECONDS:
                errors.append(
                    f"参考视频 {duration:.1f} 秒超过 {self.MAX_REFERENCE_SECONDS:g} 秒上限"
                    "（所有参考视频的总时长也算），要先剪短"
                )
            elif duration < self.MIN_REFERENCE_SECONDS:
                errors.append(
                    f"参考视频只有 {duration:.1f} 秒，不足 {self.MIN_REFERENCE_SECONDS:g} 秒下限"
                )

        audio = req.content.audio
        if audio is None:
            errors.append(
                "MiniMax H3 需要本地音频文件（要上传拿 file_id），"
                "只给公网链接不行，请把音频文件放到本地"
            )
        else:
            if not audio.is_file():
                errors.append(f"音频文件不存在：{audio}")
            else:
                duration = probe(audio)["duration"]
                if duration < self.MIN_REFERENCE_SECONDS:
                    errors.append(
                        f"音频只有 {duration:.1f} 秒，不足 {self.MIN_REFERENCE_SECONDS:g} 秒下限"
                    )

        if width < self.MIN_EDGE_PX or height < self.MIN_EDGE_PX:
            errors.append(f"宽高 {width}×{height} 小于 {self.MIN_EDGE_PX} px 下限")
        if width > self.MAX_EDGE_PX or height > self.MAX_EDGE_PX:
            errors.append(f"宽高 {width}×{height} 超过 {self.MAX_EDGE_PX} px 上限")
        aspect = width / height
        if aspect < self.MIN_ASPECT or aspect > self.MAX_ASPECT:
            errors.append(f"宽高比 {aspect:.2f} 超出 {self.MIN_ASPECT}–{self.MAX_ASPECT} 的允许范围")
        short_edge = min(width, height)
        if short_edge < self.RECOMMENDED_EDGE_PX:
            warnings.append(
                f"短边只有 {short_edge} px，建议至少 {self.RECOMMENDED_EDGE_PX} px，"
                "否则脸部细节不足以生成清晰口型"
            )
        return errors, warnings

    def quote(self, req: DigitalRequest) -> Quote:
        if not req.content.has_audio:
            raise PlatformError("MiniMax H3 需要音频文件驱动口型")
        audio_duration = self.audio_duration(req)
        segments = max(
            1,
            int(audio_duration // req.max_seconds)
            + (1 if audio_duration % req.max_seconds else 0),
        )
        billed = 0.0
        for _ in range(segments):
            billed += max(self.min_seconds, min(self.max_seconds, req.max_seconds))
        model = self.DEFAULT_MODEL
        price = self.VIDEO_TIERS[(model, self.DEFAULT_RESOLUTION)]
        return Quote(
            platform=self.name,
            label=self.label,
            amount=round(billed * price, 2),
            seconds=billed,
            unit="秒",
            exact=True,
            notes=[
                f"{model} @ {self.DEFAULT_RESOLUTION}，{price:.2f} 元/秒",
                f"音频 {audio_duration:.1f} 秒，按单段上限 {req.max_seconds:g} 秒切 {segments} 段",
            ],
        )

    def generate(self, req: DigitalRequest, out_dir: str | Path) -> list[Path]:
        if req.content.audio is None:
            raise PlatformError("MiniMax H3 需要音频文件驱动口型")
        out_dir = Path(out_dir)
        out_dir.mkdir(parents=True, exist_ok=True)
        ratio = resolve_ratio(req.ratio, req.persona.path)

        # 音频按单段上限切开，每段单独生成
        pieces = split_audio(
            req.content.audio, out_dir / "audio", max_seconds=req.max_seconds
        )
        if req.limit_segments:
            pieces = pieces[: req.limit_segments]

        # 形象素材：视频先裁到目标比例，避免输出留黑边
        if req.persona.kind == "video":
            normalized = normalize_ratio(
                req.persona.path, out_dir / "persona_normalized.mp4", ratio=ratio
            )
            persona_ref = upload_file(normalized, purpose="video_generation_input")
            persona_item = content_item_video(f"mm_file://{persona_ref}", role="reference_video")
        else:
            persona_ref = upload_file(req.persona.path, purpose="video_generation_input")
            persona_item = content_item_image(f"mm_file://{persona_ref}", role="reference_image")

        prompt = req.prompt or "角色正面看向镜头说话，口型与音频同步，画面稳定。"

        results: list[Path] = []
        for index, piece in enumerate(pieces, start=1):
            audio_ref = upload_file(piece, purpose="video_generation_input")
            duration = max(
                int(self.min_seconds),
                min(int(self.max_seconds), int(round(probe(piece)["duration"] + 0.5))),
            )
            task_id = create_video_task(
                prompt=prompt,
                model=self.DEFAULT_MODEL,
                content=[
                    content_item_text(prompt),
                    persona_item,
                    content_item_audio(f"mm_file://{audio_ref}", role="reference_audio"),
                ],
                resolution=self.DEFAULT_RESOLUTION,
                duration=duration,
                ratio=ratio,
            )
            task = wait_video_task(task_id, timeout=1800)
            url = ((task.get("content") or {}).get("url")) or ""
            if not url:
                raise PlatformError(f"任务 {task_id} 没有返回视频链接")

            raw_path = out_dir / f"seg_{index:03d}_raw.mp4"
            final_path = out_dir / f"seg_{index:03d}.mp4"
            download_video(url, raw_path)
            # 换成原始音轨，避免平台回传的压缩音频降低音质
            mux_audio(raw_path, piece, final_path)
            results.append(final_path)
            print(f"  段 {index}/{len(pieces)} 完成（{duration}s）", flush=True)

        if results:
            concat_videos(results, out_dir / "digital.mp4", transition=req.transition)
        return results
