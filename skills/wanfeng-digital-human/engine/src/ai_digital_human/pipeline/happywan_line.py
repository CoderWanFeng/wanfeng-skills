"""HappyWan 数字人产线：形象素材 + 分段音频 → 逐段生成 → 拼接。

流程与 MiniMax H3 那条线保持一致：切段在入口做，这里只负责逐段生成，
生成完把原始音轨贴回去再拼接，保证成片声音是克隆音色的无损版本。

差别只在接口本身：

- 素材靠 ``input.media`` 传，参考素材按类型分别编号（图1、音频1……），
  提示词里用 ``@图1`` / ``@音频1`` 指代；
- 参考图与参考音频一起传时，任务形态是 ``reference``（参考生视频）；
- 角色外观靠参考图锁定，声音靠参考音频驱动，两者与台词一起写进提示词。
"""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from ..client.happywan import (
    MAX_DURATION,
    MIN_DURATION,
    create_happywan_task,
    download_video,
    media_item,
    media_ref,
    wait_happywan_task,
)
from ..media.ffmpeg import concat_videos, mux_audio, probe, resolve_ratio
from .talking_line import (
    EMOTION_SCENES,
    SegmentVideo,
    TalkingResult,
    build_prompt,
    mux_is_stale,
)
from .voice_line import VoiceSegment

# 形象素材是视频时，参考编号是「视频1」；是图片时是「图1」。
PERSONA_REF_IMAGE = "图1"
PERSONA_REF_VIDEO = "视频1"

# 台词模式：把这一段的台词写进画面提示词。
TALK_PROMPT = (
    "角色外观参考@{ref}，声音风格参考@音频1，"
    "角色说：{line}，画面稳定，角色正面看向镜头，自然口播。{scene}"
)

# 录音模式：没有台词行，提示词换一版，避免出现空的「角色说：」。
AUDIO_PROMPT = (
    "角色外观参考@{ref}，声音风格参考@音频1，"
    "角色跟着音频说话，口型与音频严格对齐，画面稳定，"
    "角色正面看向镜头，表情自然。{scene}"
)


def prompt_template(persona_kind: str = "image", audio_mode: bool = False) -> str:
    """按形象素材类型与输入形态选提示词模板。"""
    ref = PERSONA_REF_VIDEO if persona_kind == "video" else PERSONA_REF_IMAGE
    base = AUDIO_PROMPT if audio_mode else TALK_PROMPT
    return base.replace("{ref}", ref)


def resolve_output_ratio(ratio: str, persona_asset: str | Path) -> str:
    """确定输出画幅。

    HappyWan 的 ``adaptive`` 交给模型按素材比例自己选，保留原样；
    其他值（含 auto）走素材自身的观感比例，与 H3 那条线保持一致。
    """
    if ratio == "adaptive":
        return ratio
    return resolve_ratio(ratio, persona_asset)


def _persona_media(persona_asset: str | Path, persona_kind: str, model: str) -> dict:
    """把形象素材变成 reference_image / reference_video 一项。"""
    if persona_kind == "video":
        return media_item("reference_video", media_ref(persona_asset, "reference_video", model=model))
    return media_item("reference_image", media_ref(persona_asset, "reference_image", model=model))


def generate_happywan_videos(
    segments: list[VoiceSegment],
    *,
    persona_asset: str | Path,
    out_dir: str | Path,
    model: str = "happywan",
    resolution: str = "1080P",
    ratio: str = "adaptive",
    prompt_template_text: str = "",
    scene: str = "",
    persona_kind: str = "image",
    wait_timeout: int = 1800,
    max_workers: int = 4,
    transition: float = 0.0,
    resume: bool = True,
) -> TalkingResult:
    """逐段生成数字人视频并拼接。

    max_workers>1 时并发提交视频任务；resume=True 时复用已存在的分段文件，
    中途失败重跑不会重复花钱。
    """
    out_dir = Path(out_dir)
    raw_dir = out_dir / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)

    # B-roll 段只出旁白、不生成画面，这里直接跳过，省下的是视频模型的调用成本
    roll_segments = [seg for seg in segments if seg.is_a_roll]

    out_ratio = resolve_output_ratio(ratio, persona_asset)
    result = TalkingResult(model=model, resolution=resolution, ratio=out_ratio)
    template = prompt_template_text or prompt_template(persona_kind)

    # 形象素材所有分段共用一份，上传一次就够
    persona_media = _persona_media(persona_asset, persona_kind, model)

    def produce(seg: VoiceSegment) -> SegmentVideo:
        """生成一段视频；已存在且允许续跑时复用。"""
        final_path = out_dir / f"seg_{seg.index:03d}.mp4"
        raw_path = raw_dir / f"seg_{seg.index:03d}.mp4"
        seg_scene = seg.scene or scene
        seg_emotion = EMOTION_SCENES.get(seg.emotion or "", "")
        if resume and final_path.is_file() and raw_path.is_file():
            if mux_is_stale(final_path):
                mux_audio(raw_path, seg.audio_path, final_path)
                return SegmentVideo(
                    index=seg.index, task_id="", raw_path=raw_path, final_path=final_path,
                    duration=probe(final_path)["duration"], text=seg.text,
                    reused=True, remuxed=True,
                    emotion=seg.emotion, scene=seg_scene,
                )
            return SegmentVideo(
                index=seg.index, task_id="", raw_path=raw_path, final_path=final_path,
                duration=probe(final_path)["duration"], text=seg.text, reused=True,
                emotion=seg.emotion, scene=seg_scene,
            )

        audio_media = media_item(
            "reference_audio", media_ref(seg.audio_path, "reference_audio", model=model)
        )
        prompt = build_prompt(template, seg.text, seg_scene, seg_emotion)
        duration = max(MIN_DURATION, min(MAX_DURATION, int(round(seg.duration + 0.5))))
        task_id = create_happywan_task(
            prompt=prompt,
            media=[persona_media, audio_media],
            model=model,
            resolution=resolution,
            ratio=out_ratio,
            duration=duration,
            audio=True,
            reference_task_type="reference",
        )
        output = wait_happywan_task(task_id, timeout=wait_timeout)
        url = output.get("video_url") or ""
        if not url:
            raise RuntimeError(f"任务 {task_id} 没有返回视频链接")

        download_video(url, raw_path)
        mux_audio(raw_path, seg.audio_path, final_path)
        return SegmentVideo(
            index=seg.index, task_id=task_id, raw_path=raw_path, final_path=final_path,
            duration=probe(final_path)["duration"], text=seg.text,
            emotion=seg.emotion, scene=seg_scene,
        )

    workers = max(1, min(max_workers, len(roll_segments)))
    produced: dict[int, SegmentVideo] = {}
    failures: list[tuple[int, Exception]] = []

    if workers == 1:
        for seg in roll_segments:
            produced[seg.index] = produce(seg)
    else:
        with ThreadPoolExecutor(max_workers=workers) as pool:
            futures = {pool.submit(produce, seg): seg for seg in roll_segments}
            done = 0
            for future in as_completed(futures):
                seg = futures[future]
                try:
                    produced[seg.index] = future.result()
                except Exception as exc:  # 收集全部失败项后再统一抛出
                    failures.append((seg.index, exc))
                done += 1
                state = "失败" if any(i == seg.index for i, _ in failures) else "完成"
                print(f"  视频段 {done}/{len(roll_segments)} {state}（seg_{seg.index:03d}）", flush=True)

    if failures:
        detail = "；".join(f"seg_{i:03d}: {exc}" for i, exc in failures)
        raise RuntimeError(f"{len(failures)} 段生成失败：{detail}")

    result.segments = [produced[seg.index] for seg in roll_segments]
    if result.segments:
        result.final_video = concat_videos(
            [seg.final_path for seg in result.segments],
            out_dir / "talking.mp4",
            transition=transition,
        )
    return result
