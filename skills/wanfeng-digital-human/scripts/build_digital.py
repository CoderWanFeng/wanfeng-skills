#!/usr/bin/env python3
"""数字人长视频生成入口（MiniMax H3 / HappyWan）。

两种输入形态：

1. 文稿模式 ``--script 稿子.txt``
   文稿 → 切段 → TTS 合成每段音频 → 用音频驱动口型 → 拼接成片
2. 录音模式 ``--audio 我的录音.mp3 [--subtitle 字幕.srt]``
   录音 → 按静音点切段 → 直接用这段音频驱动口型 → 拼接成片
   这条路不合成声音，片子里是什么声音就是用户自己的声音。

视频生成有两个后端，**流程完全一致**（切段 → 逐段生成 → 拼接 → 贴回原始音轨），
差别只在模型、素材限制、时长区间与单价：

- ``--video-backend minimax``（默认）：MiniMax H3，4 个画质档位，0.16–0.80 元/秒
- ``--video-backend happywan``：千问AI平台 HappyWan，2 个模型多个分辨率，0.30–3.80 元/秒

默认只输出计划与报价，不调用任何接口；确认费用后再加 ``--run`` 真正生成。
"""

from __future__ import annotations

import argparse
import hashlib
import os
import re
import shutil
import sys
import tarfile
import tempfile
from pathlib import Path


def _engine_cache_dir(skill_root: Path) -> Path:
    """挑一个可写的缓存目录，用来放解包后的引擎。

    优先技能目录里，其次用户缓存目录，最后系统临时目录——
    装包后的技能目录未必可写，所以要留退路。
    """
    for candidate in (
        skill_root / ".engine-cache",
        Path.home() / ".cache" / "wanfeng-digital-human",
        Path(tempfile.gettempdir()) / "wanfeng-digital-human-engine",
    ):
        try:
            candidate.mkdir(parents=True, exist_ok=True)
            probe = candidate / ".write-test"
            probe.write_text("", encoding="utf-8")
            probe.unlink()
            return candidate
        except OSError:
            continue
    raise RuntimeError("找不到可写的目录来放引擎")


def _prepare_engine_src(skill_root: Path) -> Path:
    """返回可以 import 的引擎源码目录。

    源码形态：技能目录里有 engine/，直接用 engine/src。

    分发形态：engine/ 在打包时被压成 engine.tar.gz 放在包根——平台限制包内
    目录层级，engine/src/ai_digital_human/client/base.py 这种深度装不进去。
    这里把归档解到缓存目录再 import，两种形态用同一份脚本。
    """
    src = skill_root / "engine" / "src"
    if src.is_dir():
        return src

    archive = skill_root / "engine.tar.gz"
    if not archive.is_file():
        raise RuntimeError("引擎缺失：技能目录里既没有 engine/ 也没有 engine.tar.gz")

    digest = hashlib.sha256(archive.read_bytes()).hexdigest()
    cache = _engine_cache_dir(skill_root)
    target = cache / "engine"
    stamp = cache / "engine.stamp"
    intact = (
        stamp.is_file()
        and stamp.read_text(encoding="utf-8").strip() == digest
        and (target / "src" / "ai_digital_human" / "__init__.py").is_file()
    )
    if not intact:
        shutil.rmtree(target, ignore_errors=True)
        target.mkdir(parents=True, exist_ok=True)
        with tarfile.open(archive, "r:gz") as tar:
            try:
                tar.extractall(target, filter="data")
            except TypeError:  # Python 3.11 之前没有 filter 参数
                tar.extractall(target)
        stamp.write_text(digest, encoding="utf-8")
    return target / "src"


SKILL_ROOT = Path(__file__).resolve().parents[1]
try:
    ENGINE_SRC = _prepare_engine_src(SKILL_ROOT)
except RuntimeError as exc:
    raise SystemExit(f"引擎不可用：{exc}") from exc
if str(ENGINE_SRC) not in sys.path:
    sys.path.insert(0, str(ENGINE_SRC))

from ai_digital_human.media.ffmpeg import frame_rate, probe, split_audio  # noqa: E402
from ai_digital_human.pipeline.voice_line import (  # noqa: E402
    VoiceSegment,
    estimate_seconds,
    group_script,
)
from ai_digital_human.pricing import (  # noqa: E402
    HAPPYWAN_MODEL_INFO,
    HAPPYWAN_TIERS,
    VIDEO_MODEL_INFO,
    VIDEO_TIERS,
    VOICE_FEE,
    estimate_cost,
    estimate_happywan_video_cost,
    estimate_video_cost,
    happywan_tier_min_seconds,
    video_tier_min_seconds,
)

# 视频客户端与语音合成要联网，等真正生成时再导入；
# 这样报价预览与切段测算在没装 requests 的机器上也能跑。

# 视频生成后端。两个后端的流程一样（切段 → 逐段生成 → 拼接 → 贴回原始音轨），
# 差别在模型、素材限制、时长区间与单价。
VIDEO_BACKENDS = ("minimax", "happywan")

# 每个后端的默认档位（--video-model / --resolution 不填时用这个）。
BACKEND_DEFAULTS = {
    "minimax": {"model": "MiniMax-H3", "resolution": "768P", "label": "MiniMax H3"},
    "happywan": {"model": "happywan", "resolution": "1080P", "label": "HappyWan"},
}

# 视频接口单次请求的时长区间：下限随档位而变（H3 Max 是 5 秒，其余 4 秒），
# 超过 15 秒截断。
MIN_SEGMENT_SECONDS = 4
MAX_SEGMENT_SECONDS = 15

# HappyWan 单次请求的时长区间：2–45 秒。
HAPPYWAN_MIN_SEGMENT_SECONDS = 2
HAPPYWAN_MAX_SEGMENT_SECONDS = 45

# ---- MiniMax H3 对素材的硬性限制（官方接口文档）----
# 违反这些不是效果打折，是接口直接报参数错，所以要在花钱前拦下来。
IMAGE_SUFFIXES = {".jpg", ".jpeg", ".png", ".webp", ".heic", ".heif"}
# 官方只接受这两种容器；上面 VIDEO_SUFFIXES 是「判断这是不是视频」的宽松集合。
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
# 建议短边分辨率：低于这个值，脸部细节不足以生成清晰口型。
RECOMMENDED_EDGE_PX = 720

# ---- HappyWan 对素材的硬性限制（官方接口文档）----
# 同样是违反就报参数错，所以要在花钱前拦下来。
HW_IMAGE_SUFFIXES = {".jpg", ".jpeg", ".png", ".bmp", ".webp", ".heic", ".heif", ".tiff", ".gif"}
HW_VIDEO_SUFFIXES = {".mp4", ".mov"}
HW_VIDEO_CODECS = {"h264", "hevc"}
HW_AUDIO_SUFFIXES = {".wav", ".mp3"}
HW_MIN_EDGE_PX = 240
# 图片单边到 8000 px，参考视频单边到 4096 px
HW_MAX_IMAGE_EDGE_PX = 8000
HW_MAX_VIDEO_EDGE_PX = 4096
# 长宽比不超过 8:1（短边可以到长边的 1/8）
HW_MAX_ASPECT = 8.0
HW_MIN_ASPECT = 0.125
HW_MAX_IMAGE_MB = 30
HW_MAX_VIDEO_MB = 200
HW_MAX_AUDIO_MB = 15
# 参考视频与参考音频都是单段 2–45 秒
HW_MIN_REF_SECONDS = 2.0
HW_MAX_REF_SECONDS = 45.0
HW_MIN_FPS = 24.0
HW_MAX_FPS = 60.0

# 录音模式没有台词行，提示词换一版，避免出现空的「角色说：」。
AUDIO_PROMPT = "角色跟着音频说话，口型与音频严格对齐，画面稳定，角色正面看向镜头，表情自然。{scene}"

# 不指定音色时使用的系统音色，不收音色复刻费。
DEFAULT_VOICE_ID = "male-qn-qingse"

# 本地语音后端（mlx_audio / Ming）需要的配置，缺一个就跑不起来。
LOCAL_TTS_ENV = ("MING_TTS_MODEL", "MING_TTS_REF_AUDIO", "MING_TTS_REF_TEXT")

VIDEO_SUFFIXES = {".mp4", ".mov", ".m4v", ".webm", ".mkv"}


def load_env(skill_root: Path) -> None:
    """从技能根目录的 .env 载入环境变量。

    .env 优先于 shell 里残留的同名变量，避免换了终端就用错 Key。
    """
    env_path = skill_root / ".env"
    if not env_path.is_file():
        return
    for line in env_path.read_text(errors="ignore").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        name, _, value = line.partition("=")
        name = name.strip()
        if name:
            os.environ[name] = value.strip().strip('"').strip("'")


SRT_TIME = re.compile(
    r"(\d+):(\d+):(\d+)[,.](\d+)\s*-->\s*(\d+):(\d+):(\d+)[,.](\d+)"
)


def _srt_seconds(h: int, m: int, s: int, ms: int) -> float:
    return h * 3600 + m * 60 + s + ms / 1000


def parse_srt(path: Path) -> list[tuple[float, float, str]]:
    """解析 srt 字幕，返回 [(开始秒, 结束秒, 文本), ...]。"""
    cues: list[tuple[float, float, str]] = []
    times: tuple[float, float] | None = None
    body: list[str] = []

    def flush() -> None:
        if times and body:
            cues.append((times[0], times[1], " ".join(body)))

    for raw in path.read_text(errors="ignore").splitlines():
        line = raw.strip()
        if not line:
            flush()
            times, body = None, []
            continue
        match = SRT_TIME.search(line)
        if match:
            flush()
            body = []
            g = [int(x) for x in match.groups()]
            times = (
                _srt_seconds(g[0], g[1], g[2], g[3]),
                _srt_seconds(g[4], g[5], g[6], g[7]),
            )
            continue
        if times and not line.isdigit():
            body.append(line)
    flush()
    return cues


def text_in_window(cues: list[tuple[float, float, str]], start: float, end: float) -> str:
    """取落在 [start, end) 区间内的字幕文本，拼成一段。"""
    picked = [t for s, e, t in cues if e > start and s < end]
    return " ".join(picked).strip()


def _dimension_errors(
    width: int,
    height: int,
    *,
    min_edge: int,
    max_edge: int,
    min_aspect: float,
    max_aspect: float,
) -> list[str]:
    """尺寸与宽高比体检。两个后端判定逻辑一样，只是阈值不同。"""
    errors: list[str] = []
    if width < min_edge or height < min_edge:
        errors.append(f"宽高 {width}×{height} 小于 {min_edge} px 下限")
    if width > max_edge or height > max_edge:
        errors.append(f"宽高 {width}×{height} 超过 {max_edge} px 上限")
    aspect = width / height
    if aspect < min_aspect or aspect > max_aspect:
        errors.append(f"宽高比 {aspect:.2f} 超出 {min_aspect:g}–{max_aspect:g} 的允许范围")
    return errors


def _short_edge_warning(width: int, height: int, recommended_edge: int) -> list[str]:
    """短边不够高时提醒一句：这不是接口会拒，是成片不够清晰。"""
    short_edge = min(width, height)
    if short_edge >= recommended_edge:
        return []
    return [
        f"短边只有 {short_edge} px，建议至少 {recommended_edge} px，"
        "否则脸部细节不足以生成清晰口型"
    ]


def inspect_persona(path: Path, kind: str) -> tuple[list[str], list[str]]:
    """按 MiniMax H3 的接口限制体检形象素材。

    返回 (不达标项, 建议项)。不达标项会让接口直接报参数错，必须先改；
    建议项不影响能不能跑，只影响成片好不好看。
    """
    errors: list[str] = []
    warnings: list[str] = []
    size_mb = path.stat().st_size / 1024 / 1024

    if kind == "image":
        if path.suffix.lower() not in IMAGE_SUFFIXES:
            errors.append(f"图片格式 {path.suffix or '未知'} 不支持，要转成 jpg / png / webp")
        if size_mb > MAX_IMAGE_MB:
            errors.append(f"图片 {size_mb:.1f} MB 超过 30 MB 上限")
    else:
        if path.suffix.lower() not in SUPPORTED_VIDEO_SUFFIXES:
            errors.append(f"视频容器 {path.suffix or '未知'} 不支持，要转成 mp4 / mov")
        if size_mb > MAX_VIDEO_MB:
            errors.append(f"视频 {size_mb:.1f} MB 超过 50 MB 上限")

    info = probe(path)
    width = info["display_width"] if kind == "video" else info["width"]
    height = info["display_height"] if kind == "video" else info["height"]
    if not width or not height:
        errors.append("读不到素材尺寸，文件可能损坏")
        return errors, warnings

    if kind == "video":
        codec = (info.get("codec") or "").lower()
        if codec and codec not in VIDEO_CODECS:
            errors.append(f"视频编码 {codec} 不支持，要 H.264 / H.265")
        duration = info.get("duration") or 0.0
        if duration > MAX_REFERENCE_SECONDS:
            errors.append(
                f"参考视频 {duration:.1f} 秒超过 15 秒上限（所有参考视频的总时长也算），要先剪短"
            )
        elif duration < MIN_REFERENCE_SECONDS:
            errors.append(f"参考视频只有 {duration:.1f} 秒，不足 2 秒下限")
        fps = frame_rate(path)
        if fps < MIN_FPS - 0.01 or fps > MAX_FPS + 0.01:
            errors.append(f"帧率 {fps:.3f} 超出 23.976–60 的允许范围")
        elif fps < 24:
            warnings.append(f"帧率 {fps:.3f} 偏低，建议用 30 或 60")

    errors += _dimension_errors(
        width, height,
        min_edge=MIN_EDGE_PX, max_edge=MAX_EDGE_PX,
        min_aspect=MIN_ASPECT, max_aspect=MAX_ASPECT,
    )
    warnings += _short_edge_warning(width, height, RECOMMENDED_EDGE_PX)
    return errors, warnings


def inspect_persona_happywan(path: Path, kind: str) -> tuple[list[str], list[str]]:
    """按 HappyWan 的接口限制体检形象素材。

    阈值比 H3 宽（图片单边到 8000 px、宽高比到 8:1、参考视频到 45 秒），
    但参考音频另有限制，音频段单独体检。
    """
    errors: list[str] = []
    warnings: list[str] = []
    size_mb = path.stat().st_size / 1024 / 1024

    if kind == "image":
        if path.suffix.lower() not in HW_IMAGE_SUFFIXES:
            errors.append(
                f"图片格式 {path.suffix or '未知'} 不支持，"
                "要转成 jpg / png / webp / bmp / tiff / gif"
            )
        if size_mb > HW_MAX_IMAGE_MB:
            errors.append(f"图片 {size_mb:.1f} MB 超过 30 MB 上限")
    else:
        if path.suffix.lower() not in HW_VIDEO_SUFFIXES:
            errors.append(f"视频容器 {path.suffix or '未知'} 不支持，要转成 mp4 / mov")
        if size_mb > HW_MAX_VIDEO_MB:
            errors.append(f"视频 {size_mb:.1f} MB 超过 200 MB 上限")

    info = probe(path)
    width = info["display_width"] if kind == "video" else info["width"]
    height = info["display_height"] if kind == "video" else info["height"]
    if not width or not height:
        errors.append("读不到素材尺寸，文件可能损坏")
        return errors, warnings

    if kind == "video":
        codec = (info.get("codec") or "").lower()
        if codec and codec not in HW_VIDEO_CODECS:
            errors.append(f"视频编码 {codec} 不支持，要 H.264 / H.265")
        duration = info.get("duration") or 0.0
        if duration > HW_MAX_REF_SECONDS:
            errors.append(
                f"参考视频 {duration:.1f} 秒超过 45 秒上限（所有参考视频的总时长也算），要先剪短"
            )
        elif duration < HW_MIN_REF_SECONDS:
            errors.append(f"参考视频只有 {duration:.1f} 秒，不足 2 秒下限")
        fps = frame_rate(path)
        if fps < HW_MIN_FPS - 0.01 or fps > HW_MAX_FPS + 0.01:
            errors.append(f"帧率 {fps:.3f} 超出 24–60 的允许范围")

    errors += _dimension_errors(
        width, height,
        min_edge=HW_MIN_EDGE_PX,
        max_edge=HW_MAX_IMAGE_EDGE_PX if kind == "image" else HW_MAX_VIDEO_EDGE_PX,
        min_aspect=HW_MIN_ASPECT, max_aspect=HW_MAX_ASPECT,
    )
    warnings += _short_edge_warning(width, height, RECOMMENDED_EDGE_PX)
    return errors, warnings


def inspect_audio_segment(
    path: Path, duration: float, *, min_seconds: float, max_seconds: float
) -> list[str]:
    """体检参考音频段，返回不达标项；空列表表示这一段能直接用。"""
    errors: list[str] = []
    suffix = path.suffix.lower()
    if suffix not in HW_AUDIO_SUFFIXES:
        errors.append(f"音频格式 {suffix or '未知'} 不支持，要转成 wav / mp3")
    size_mb = path.stat().st_size / 1024 / 1024
    if size_mb > HW_MAX_AUDIO_MB:
        errors.append(f"音频 {size_mb:.1f} MB 超过 15 MB 上限")
    if duration > max_seconds:
        errors.append(f"音频 {duration:.1f} 秒超过 {max_seconds:g} 秒上限")
    elif duration < min_seconds:
        errors.append(f"音频只有 {duration:.1f} 秒，不足 {min_seconds:g} 秒下限")
    return errors


def backend_tiers(backend: str) -> tuple[dict, dict]:
    """返回该后端的档位表与模型说明。"""
    if backend == "happywan":
        return HAPPYWAN_TIERS, HAPPYWAN_MODEL_INFO
    return VIDEO_TIERS, VIDEO_MODEL_INFO


def backend_tier_min_seconds(backend: str, model: str, resolution: str) -> int:
    """该档位的最短请求秒数；段时长不足时按这个下限计费。"""
    if backend == "happywan":
        return happywan_tier_min_seconds(model, resolution)
    return video_tier_min_seconds(model, resolution)


def backend_max_seconds(backend: str) -> int:
    """该后端单次请求的时长上限。"""
    if backend == "happywan":
        return HAPPYWAN_MAX_SEGMENT_SECONDS
    return MAX_SEGMENT_SECONDS


def backend_video_cost(backend: str, model: str, resolution: str, seconds: float) -> float:
    """该后端的视频费用估算，单位：元。"""
    if backend == "happywan":
        return estimate_happywan_video_cost(model, resolution, seconds)
    return estimate_video_cost(model, resolution, seconds)


def print_tiers(
    current_model: str,
    current_resolution: str,
    *,
    tiers: dict,
    model_info: dict,
    max_seconds: int,
) -> None:
    """把可选的视频档位摊开，方便直接转述给用户挑。"""
    print()
    print("--- 可选档位（按秒计费）---")
    for model, info in model_info.items():
        resolutions = [res for (m, res) in tiers if m == model]
        resolutions.sort(key=lambda res: tiers[(model, res)][0])
        star = "  ★推荐" if info.get("recommended") else ""
        print(f"  {info['label']}  {model}{star}")
        print(f"    {info['desc']}")
        for res in resolutions:
            price, min_sec = tiers[(model, res)]
            picked = "  ← 当前选择" if (model, res) == (current_model, current_resolution) else ""
            print(f"      {res:<8} {price:.2f} 元/秒   单次 {min_sec}–{max_seconds} 秒{picked}")


def billed_seconds(
    durations: list[float],
    min_seconds: int = MIN_SEGMENT_SECONDS,
    max_seconds: int = MAX_SEGMENT_SECONDS,
) -> float:
    """按接口实际请求时长计费：单段不足下限按下限算，超过上限截断。"""
    return float(
        sum(
            max(min_seconds, min(max_seconds, int(round(d + 0.5))))
            for d in durations
        )
    )


def segments_from_audio(
    audio: Path,
    out_dir: Path,
    max_seconds: float,
    cues: list[tuple[float, float, str]],
) -> list[VoiceSegment]:
    """把用户自己的录音按静音点切段，逐段构造口型驱动素材。

    切段不改变时间轴，第 i 段的起点等于前 i-1 段时长之和，
    所以字幕可以按累计时长精确对到段上。
    """
    files = split_audio(audio, out_dir / "segments", max_seconds=max_seconds)
    segments: list[VoiceSegment] = []
    offset = 0.0
    for index, file in enumerate(files, start=1):
        duration = probe(file)["duration"]
        segments.append(
            VoiceSegment(
                index=index,
                text=text_in_window(cues, offset, offset + duration),
                audio_path=file,
                duration=duration,
                charged_chars=0,
                model="user-audio",
            )
        )
        offset += duration
    return segments


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="用 MiniMax H3 生成数字人长视频（默认只报价不生成）",
    )
    parser.add_argument("--persona", required=True, help="形象素材：正脸照片或视频")
    parser.add_argument("--script", help="文稿文件（与 --audio 二选一）")
    parser.add_argument("--audio", help="已有录音（与 --script 二选一），直接驱动口型")
    parser.add_argument("--subtitle", help="字幕 srt，给录音模式补台词文本用")
    parser.add_argument("--out", default="output/digital", help="输出目录")
    parser.add_argument("--voice-id", default=None, help="音色 ID；不填用系统音色，不收音色费")
    parser.add_argument("--voice-model", default="speech-2.8-hd", help="TTS 模型")
    parser.add_argument(
        "--voice-backend",
        choices=("minimax", "local"),
        default="minimax",
        help="声音来源：minimax = MiniMax 合成（自然，按字符计费）；"
             "local = 本机合成（不花钱，但语气机械）",
    )
    parser.add_argument(
        "--video-backend",
        choices=VIDEO_BACKENDS,
        default="minimax",
        help="视频生成后端：minimax = MiniMax H3（默认）；"
             "happywan = 千问AI平台 HappyWan。两者流程一致，只是模型与计费不同",
    )
    parser.add_argument(
        "--video-model",
        default=None,
        help="视频档位；不填按后端取默认（minimax=MiniMax-H3，happywan=happywan）",
    )
    parser.add_argument(
        "--resolution",
        default=None,
        help="输出分辨率；不填按后端取默认（minimax=768P，happywan=1080P）",
    )
    parser.add_argument("--ratio", default="auto", help="画幅，auto = 跟随素材")
    parser.add_argument("--scene", default="", help="场景描述，写进画面提示词")
    parser.add_argument("--emotion", default=None, help="全局情绪，文稿里可用 [[A:happy]] 逐段指定")
    parser.add_argument("--max-seconds", type=float, default=13.0, help="文稿单段上限秒数")
    parser.add_argument("--audio-max-seconds", type=float, default=14.0, help="录音单段上限秒数")
    parser.add_argument("--limit-segments", type=int, default=None, help="只处理前 N 段，试跑省钱")
    parser.add_argument("--max-workers", type=int, default=4, help="并发提交的视频任务数")
    parser.add_argument("--transition", type=float, default=0.25, help="拼接转场秒数")
    parser.add_argument("--run", action="store_true", help="真正调用接口并计费；不加则只输出计划与报价")
    parser.add_argument("--no-resume", action="store_true", help="不复用已生成的分段")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    load_env(SKILL_ROOT)

    persona = Path(args.persona).expanduser()
    out_dir = Path(args.out).expanduser()

    if not persona.is_file():
        print(f"形象素材不存在：{persona}")
        return 2
    if bool(args.script) == bool(args.audio):
        print("文稿与录音二选一：--script 与 --audio 只能给一个")
        return 2

    backend = args.video_backend
    defaults = BACKEND_DEFAULTS[backend]
    if not args.video_model:
        args.video_model = defaults["model"]
    if not args.resolution:
        args.resolution = defaults["resolution"]
    tiers, model_info = backend_tiers(backend)
    max_seconds = backend_max_seconds(backend)

    persona_kind = "video" if persona.suffix.lower() in VIDEO_SUFFIXES else "image"
    audio_mode = bool(args.audio)

    # ---- 档位校验：组合不存在时直接列出全部可选，不让接口报参数错 ----
    if (args.video_model, args.resolution) not in tiers:
        print(f"档位不存在：{args.video_model} @ {args.resolution}")
        print("可用档位：")
        for model, info in model_info.items():
            resolutions = [res for (m, res) in tiers if m == model]
            print(f"  {model}：{' / '.join(resolutions)}")
        return 2

    # ---- 形象素材体检：素材必须达标，否则接口直接报参数错 ----
    print(f"=== 形象素材体检（{defaults['label']}）===")
    if backend == "happywan":
        errors, warnings = inspect_persona_happywan(persona, persona_kind)
    else:
        errors, warnings = inspect_persona(persona, persona_kind)
    if errors:
        print(f"不达标（{len(errors)} 项，接口会直接报参数错，先改完再报价）：")
        for item in errors:
            print(f"  ✗ {item}")
        print()
        print("可参考这条命令改：")
        if persona_kind == "video":
            clip = max_seconds if backend == "happywan" else 15
            print(
                f'  ffmpeg -i "{persona}" -t {clip} -r 30 -c:v libx264 -crf 20 '
                f'-pix_fmt yuv420p -c:a aac -movflags +faststart 输出目录/规范版.mp4'
            )
        else:
            print(
                f'  ffmpeg -i "{persona}" -vf "scale=\'min(1440,iw)\':-2" '
                f'-q:v 2 输出目录/规范版.jpg'
            )
        return 2
    print("达标，接口限制都没问题。")
    for item in warnings:
        print(f"  ! {item}")
    if not warnings:
        print("  画质建议也都达标。")
    print()

    # ---- 备料：切段、定时长、算报价（此阶段不调用任何接口）----
    if audio_mode:
        audio_path = Path(args.audio).expanduser()
        if not audio_path.is_file():
            print(f"录音文件不存在：{audio_path}")
            return 2
        subtitle_path = Path(args.subtitle).expanduser() if args.subtitle else None
        if subtitle_path and not subtitle_path.is_file():
            print(f"字幕文件不存在：{subtitle_path}")
            return 2
        cues = parse_srt(subtitle_path) if subtitle_path else []
        segments = segments_from_audio(
            audio_path, out_dir, args.audio_max_seconds, cues
        )
        durations = [s.duration for s in segments]
        tts_cost = 0.0
        charged_chars = 0
    else:
        script_path = Path(args.script).expanduser()
        if not script_path.is_file():
            print(f"文稿文件不存在：{script_path}")
            return 2
        text = script_path.read_text(errors="ignore")
        groups = group_script(text, max_seconds=args.max_seconds)
        if not groups:
            print("文稿切分后没有内容，检查一下文稿是不是空的")
            return 2
        skipped = [g for g in groups if g.kind != "a"]
        if skipped:
            print(
                f"提示：文稿里有 {len(skipped)} 段非出镜标记（如 [[BROLL]]），"
                "这些段不生成画面，已从本次生成中排除。"
            )
        full_text = "".join(g.text for g in groups)
        charged_chars = len(full_text)
        durations = [estimate_seconds(g.text) for g in groups]
        tts_cost = (
            estimate_cost(full_text, args.voice_model)
            if args.voice_backend == "minimax"
            else 0.0
        )

    if not durations:
        print("切分后没有可生成的段")
        return 2

    # ---- 参考音频体检：HappyWan 对参考音频单独有限制，先拦下来 ----
    if backend == "happywan" and audio_mode:
        audio_errors: list[str] = []
        for seg in segments:
            for item in inspect_audio_segment(
                seg.audio_path, seg.duration,
                min_seconds=HW_MIN_REF_SECONDS, max_seconds=HW_MAX_REF_SECONDS,
            ):
                audio_errors.append(f"第 {seg.index} 段：{item}")
        if audio_errors:
            print("=== 参考音频体检 ===")
            print(f"不达标（{len(audio_errors)} 项，接口会直接报参数错）：")
            for item in audio_errors:
                print(f"  ✗ {item}")
            return 2

    min_seconds = backend_tier_min_seconds(backend, args.video_model, args.resolution)
    billed = billed_seconds(durations, min_seconds=min_seconds, max_seconds=max_seconds)
    video_cost = backend_video_cost(backend, args.video_model, args.resolution, billed)

    # 本地语音后端的配置检查：缺环境变量要在报价阶段就说，别等生成时炸
    if not audio_mode and args.voice_backend == "local":
        missing = [name for name in LOCAL_TTS_ENV if not os.getenv(name, "").strip()]
        if missing:
            print(f"警告：本地语音还缺配置 {'、'.join(missing)}，写进 .env 才能跑")

    # 视频后端的 Key 检查：同理，报价阶段就该说清楚，别等生成时才发现
    if backend == "happywan" and not os.getenv("DASHSCOPE_API_KEY", "").strip():
        print("警告：HappyWan 还缺配置 DASHSCOPE_API_KEY，写进 .env 才能跑")

    # ---- 报价 ----
    print("=== 生成计划 ===")
    print(f"形象素材：{persona.name}（{'视频' if persona_kind == 'video' else '图片'}）")
    if audio_mode:
        print("输入方式：已有录音 → 按静音切段 → 直接驱动口型（不合成声音）")
    else:
        print("输入方式：文稿 → 切段 → TTS 合成 → 驱动口型")
    print(f"段数：{len(durations)} 段")
    print(f"视频后端：{defaults['label']}")
    print(f"视频模型：{args.video_model} @ {args.resolution}")
    print(f"预计请求时长：{billed:.0f} 秒")
    print_tiers(
        args.video_model, args.resolution,
        tiers=tiers, model_info=model_info, max_seconds=max_seconds,
    )
    print()
    print("--- 切段结果 ---")
    if audio_mode:
        offset = 0.0
        for index, seg in enumerate(segments, start=1):
            print(
                f"  第 {index} 段  {offset:6.1f}s ~ {offset + seg.duration:6.1f}s"
                f"  台词：{seg.text or '（无字幕，用音频驱动）'}"
            )
            offset += seg.duration
    else:
        for index, (group, dur) in enumerate(zip(groups, durations), start=1):
            print(f"  第 {index} 段  约 {dur:4.1f}s  台词：{group.text}")

    print()
    print("=== 预计费用 ===")
    if audio_mode:
        print("语音合成：0 元（用你自己的录音，不合成声音）")
    elif args.voice_backend == "local":
        print(
            "语音合成：0 元（本地机器合成，不花钱；音色克隆自你自己的参考音频，"
            "但语气机械、情绪平，听着像机器人）"
        )
    else:
        print(
            f"语音合成（{args.voice_model}）：{charged_chars} 字符 → {tts_cost:.2f} 元"
            "（MiniMax 合成，音色自然、有情绪起伏）"
        )
    if backend == "happywan":
        print(
            f"视频生成（{billed:.0f} 秒 @{args.resolution}）：{video_cost:.2f} 元"
            "（按输出秒数计费；本次没有输入视频，不产生输入费）"
        )
    else:
        print(f"视频生成（{billed:.0f} 秒）：{video_cost:.2f} 元")
    print(f"合计：{tts_cost + video_cost:.2f} 元")
    if args.voice_id:
        print(f"另：首次正式使用该克隆音色时一次性收取 {VOICE_FEE:.2f} 元")

    if not args.run:
        print()
        print("这是报价预览，没有调用任何接口。确认费用后再加 --run 真正生成。")
        return 0

    # ---- 生成 ----
    print()
    print("=== 开始生成 ===")
    out_dir.mkdir(parents=True, exist_ok=True)

    if audio_mode:
        voice_segments = segments
    else:
        from ai_digital_human.pipeline.voice_line import synthesize_script

        voice_id = args.voice_id or DEFAULT_VOICE_ID
        voice_result = synthesize_script(
            text,
            voice_id=voice_id,
            out_dir=out_dir / "audio",
            model=args.voice_model,
            max_seconds=args.max_seconds,
            emotion=args.emotion,
            backend=args.voice_backend,
        )
        voice_segments = voice_result.segments

    if args.limit_segments:
        voice_segments = voice_segments[: args.limit_segments]

    if backend == "happywan":
        from ai_digital_human.pipeline.happywan_line import (
            generate_happywan_videos,
            prompt_template as happywan_prompt_template,
        )

        result = generate_happywan_videos(
            voice_segments,
            persona_asset=persona,
            out_dir=out_dir / "video",
            model=args.video_model,
            resolution=args.resolution,
            ratio=args.ratio,
            prompt_template_text=happywan_prompt_template(persona_kind, audio_mode),
            scene=args.scene,
            persona_kind=persona_kind,
            max_workers=args.max_workers,
            transition=args.transition,
            resume=not args.no_resume,
        )
    else:
        from ai_digital_human.pipeline.talking_line import (
            DEFAULT_PROMPT,
            generate_talking_videos,
        )

        result = generate_talking_videos(
            voice_segments,
            persona_asset=persona,
            out_dir=out_dir / "video",
            model=args.video_model,
            resolution=args.resolution,
            ratio=args.ratio,
            prompt_template=AUDIO_PROMPT if audio_mode else DEFAULT_PROMPT,
            scene=args.scene,
            persona_kind=persona_kind,
            max_workers=args.max_workers,
            transition=args.transition,
            resume=not args.no_resume,
        )

    if not result.final_video:
        print("没有生成出成片")
        return 1

    dest = out_dir / "digital.mp4"
    shutil.copy2(result.final_video, dest)
    print()
    print(f"完成：{dest}")
    print(f"时长：{result.total_duration:.1f} 秒")
    print(f"分段：{out_dir / 'video'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
