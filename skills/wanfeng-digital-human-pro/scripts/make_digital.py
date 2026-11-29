#!/usr/bin/env python3
"""多平台数字人生成入口。

选平台 → 本地体检 → 报价 → 调接口出片 → 本地拼接成片。

默认只输出体检结果与报价，**不调用任何接口**；确认费用后再加 `--run` 真正生成。

用法示例：

    # 看看有哪些平台
    python3 scripts/make_digital.py --list-platforms

    # 报价预览（不花钱）
    python3 scripts/make_digital.py --platform minimax \
        --persona input/persona/face.jpg --audio input/voice/me.mp3

    # 确认后真生成
    python3 scripts/make_digital.py --platform minimax \
        --persona input/persona/face.jpg --audio input/voice/me.mp3 --run
"""

from __future__ import annotations

import argparse
import os
import shutil
import sys
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parents[1]
ENGINE_SRC = SKILL_ROOT / "engine" / "src"
if str(ENGINE_SRC) not in sys.path:
    sys.path.insert(0, str(ENGINE_SRC))

from ai_digital_human.platforms import (  # noqa: E402
    Content,
    DigitalRequest,
    Persona,
    PlatformError,
    get_adapter,
    list_platforms,
    resolve_name,
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="多平台数字人生成（默认只报价不生成）",
    )
    parser.add_argument("--platform", help="平台名或中文别名：可灵 / vidu / heygen / d-id / 万相 / 火山 / minimax / comfyui")
    parser.add_argument("--persona", help="形象素材：正脸照片或视频")
    parser.add_argument("--persona-url", help="形象素材公网直链（部分平台只收 URL）")
    parser.add_argument("--audio", help="驱动口型的音频文件")
    parser.add_argument("--audio-url", help="驱动口型的音频公网直链")
    parser.add_argument("--text", help="文本稿（仅支持文本的平台，如 Vidu / D-ID）")
    parser.add_argument("--voice-id", help="平台音色 id（仅文本模式）")
    parser.add_argument("--prompt", default="", help="画面描述：动作、景别、背景")
    parser.add_argument("--resolution", default="", help="分辨率档位，如 720P / 1080p")
    parser.add_argument("--ratio", default="auto", help="画幅，auto = 跟随素材")
    parser.add_argument("--max-seconds", type=float, default=None, help="单段时长上限（秒）")
    parser.add_argument("--transition", type=float, default=0.0, help="段间转场秒数")
    parser.add_argument("--limit-segments", type=int, default=None, help="只处理前 N 段")
    parser.add_argument("--out", default="output/digital", help="输出目录")
    parser.add_argument("--run", action="store_true", help="真正调用接口并计费；不加则只输出体检与报价")
    parser.add_argument("--list-platforms", action="store_true", help="列出全部可用平台")
    return parser


def print_platforms() -> None:
    print("=== 可用平台 ===")
    print("（括号里是环境变量名，写进技能目录的 .env 即可调用）")
    for adapter in list_platforms(SKILL_ROOT):
        print(f"\n  {adapter.label}（--platform {adapter.name}）")
        print(f"    能力：{adapter.capability_summary()}")
        print(f"    密钥：{adapter.key_env}")
        if adapter.default_base:
            print(f"    接口：{adapter.default_base}")
        else:
            print(f"    接口：需要自己填 {adapter.base_env}")
        if adapter.docs_url:
            print(f"    文档：{adapter.docs_url}")


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    if args.list_platforms:
        print_platforms()
        return 0

    if not args.platform:
        print("要先选平台。用 --list-platforms 看全部，或直接 --platform 可灵 / vidu / heygen")
        return 2

    resolved = resolve_name(args.platform)
    if resolved is None:
        print(f"不认识的平台：{args.platform}")
        print_platforms()
        return 2

    adapter = get_adapter(resolved, SKILL_ROOT)

    # ---- 素材 ----
    if args.persona_url:
        persona = Persona.from_url(args.persona_url)
    elif args.persona:
        persona_path = Path(args.persona).expanduser()
        if not persona_path.is_file():
            print(f"形象素材不存在：{persona_path}")
            return 2
        persona = Persona.from_path(persona_path)
    else:
        print("需要形象素材：--persona 给文件，或 --persona-url 给公网链接")
        return 2

    content = Content(
        audio=Path(args.audio).expanduser() if args.audio else None,
        audio_url=args.audio_url,
        text=args.text,
        voice_id=args.voice_id,
    )
    if content.audio is not None and not content.audio.is_file():
        print(f"音频文件不存在：{content.audio}")
        return 2

    max_seconds = args.max_seconds or adapter.max_seconds
    req = DigitalRequest(
        persona=persona,
        content=content,
        prompt=args.prompt,
        resolution=args.resolution,
        ratio=args.ratio,
        max_seconds=max_seconds,
        limit_segments=args.limit_segments,
        transition=args.transition,
    )

    # ---- 能力校验 ----
    try:
        adapter.check_supported(req)
    except PlatformError as exc:
        print(str(exc))
        return 2

    # ---- 体检 ----
    print(f"=== {adapter.label} · 素材体检 ===")
    try:
        errors, warnings = adapter.inspect(req)
    except PlatformError as exc:
        print(f"体检失败：{exc}")
        return 2

    if errors:
        print(f"不达标（{len(errors)} 项，接口会直接报参数错，先改完再报价）：")
        for item in errors:
            print(f"  ✗ {item}")
        return 2
    print("达标，接口限制都没问题。")
    for item in warnings:
        print(f"  ! {item}")
    if not warnings:
        print("  画质建议也都达标。")
    print()

    # ---- 密钥检查 ----
    if not adapter.key_configured():
        print(f"提醒：{adapter.key_env} 还没配置。")
        if adapter.default_base:
            print(f"  在技能目录的 .env 里写：{adapter.key_env}=你的密钥")
        else:
            print(f"  在技能目录的 .env 里写：")
            print(f"    {adapter.key_env}=你的密钥")
            print(f"    {adapter.base_env}={adapter.base_url_hint()}")
        print("  没配也能看报价，只是加了 --run 会失败。")
        print()

    # ---- 报价 ----
    print("=== 报价 ===")
    try:
        quote = adapter.quote(req)
    except PlatformError as exc:
        print(f"算不了价：{exc}")
        return 2
    print(f"平台：{quote.label}")
    print(f"预计费用：{quote.describe()}")
    for note in quote.notes:
        print(f"  · {note}")

    if not args.run:
        print()
        print("这是报价预览，没有调用任何接口。确认费用后再加 --run 真正生成。")
        return 0

    # ---- 生成 ----
    print()
    print("=== 开始生成 ===")
    out_dir = Path(args.out).expanduser()
    out_dir.mkdir(parents=True, exist_ok=True)
    try:
        clips = adapter.generate(req, out_dir)
    except PlatformError as exc:
        print(f"生成失败：{exc}")
        return 1

    if not clips:
        print("没有生成出成片")
        return 1

    dest = out_dir / "digital.mp4"
    if dest not in clips:
        shutil.copy2(clips[0], dest)
    print()
    print(f"完成：{dest}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
