#!/usr/bin/env python3
"""开工前体检：把「小白会踩的坑」在花钱之前全部挡下来。

纯本地、零接口调用、零费用。只读取配置与素材，不修改任何文件，
也不会打印 .env 里的密钥内容。

用法：
    python3 scripts/preflight.py --platform kling --persona face.jpg --audio me.mp3

退出码：0 = 可以继续（可能有提醒），1 = 有阻断项，2 = 脚本自身异常。
"""

from __future__ import annotations

import argparse
import importlib.util
import os
import shutil
import stat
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
    get_adapter,
    list_platforms,
    resolve_name,
)

PLACEHOLDERS = ("REPLACE_ME", "xxxx", "XXXX", "sk-xxx", "your-", "changeme", "/path/to/")

OK, WARN, FAIL = "通过", "提醒", "阻断"


class Report:
    def __init__(self) -> None:
        self.rows: list[tuple[str, str, str]] = []

    def add(self, level: str, item: str, detail: str) -> None:
        self.rows.append((level, item, detail))

    @property
    def blocked(self) -> bool:
        return any(level == FAIL for level, _, _ in self.rows)

    def render(self) -> str:
        icon = {OK: "[ OK ]", WARN: "[ ! ]", FAIL: "[ X ]"}
        lines = ["=" * 62, "开工前体检（本地检查，未调用任何接口，未产生费用）", "=" * 62]
        for level, item, detail in self.rows:
            lines.append(f"{icon[level]} {item}：{detail}")
        lines.append("-" * 62)
        if self.blocked:
            lines.append("结论：有阻断项，请先修好再继续。此时不要执行任何付费阶段。")
        elif any(level == WARN for level, _, _ in self.rows):
            lines.append("结论：可以继续，但请先看完上面的提醒。")
        else:
            lines.append("结论：环境、素材、密钥都就绪，可以开始。")
        return "\n".join(lines)


def read_env(path: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    if not path.is_file():
        return values
    for line in path.read_text(encoding="utf-8", errors="ignore").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        values[key.strip()] = value.strip().strip('"').strip("'")
    return values


def check_environment(root: Path, rep: Report) -> dict[str, str]:
    ver = f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}"
    if sys.version_info >= (3, 9):
        rep.add(OK, "Python", f"{ver}（{sys.executable}）")
    else:
        rep.add(FAIL, "Python", f"{ver} 太低，需要 3.9 以上")

    if importlib.util.find_spec("requests"):
        rep.add(OK, "requests", "已安装")
    else:
        rep.add(FAIL, "requests",
                "当前解释器没有 requests。先执行 pip3 install requests，"
                "或改用已装依赖的解释器运行脚本")

    for exe in ("ffmpeg", "ffprobe"):
        found = shutil.which(exe)
        if found:
            rep.add(OK, exe, found)
        else:
            rep.add(FAIL, exe, "未找到。macOS: brew install ffmpeg；Windows 需加入 PATH")

    env_path = root / ".env"
    if not env_path.is_file():
        rep.add(FAIL, ".env", f"不存在：{env_path}。先运行 init_workspace.py 初始化")
        return {}
    mode = stat.S_IMODE(env_path.stat().st_mode)
    if mode & 0o077:
        rep.add(WARN, ".env 权限", f"当前 {oct(mode)}，建议 chmod 600（含密钥）")
    else:
        rep.add(OK, ".env 权限", oct(mode))

    rep.add(OK, "密钥保密", "检查过程未打印任何密钥原文")
    return read_env(env_path)


def check_platform(adapter, values: dict[str, str], rep: Report) -> None:
    """检查目标平台的密钥与接口地址配置。"""
    key = values.get(adapter.key_env, "")
    if not key or any(p in key for p in PLACEHOLDERS):
        rep.add(FAIL, "API Key",
                f"{adapter.key_env} 还是空的或占位符，请在 .env 里填入自己的密钥")
    else:
        rep.add(OK, "API Key", f"{adapter.key_env} 已填（长度 {len(key)}，未显示内容）")

    base = values.get(adapter.base_env, "") or adapter.default_base
    if not base or any(p in base for p in PLACEHOLDERS):
        rep.add(FAIL, "接口地址",
                f"{adapter.base_env} 未配置。{adapter.label} 需要显式指定接口地址")
    else:
        rep.add(OK, "接口地址", base)

    if adapter.name == "volcengine":
        secret = values.get(adapter.secret_env, "")
        if not secret or any(p in secret for p in PLACEHOLDERS):
            rep.add(FAIL, "Secret Key",
                    f"{adapter.secret_env} 未配置，火山需要 AK + SK 一对")
        else:
            rep.add(OK, "Secret Key", f"{adapter.secret_env} 已填（未显示内容）")

    if adapter.name == "comfyui":
        workflow = values.get("DH_COMFYUI_WORKFLOW", "")
        if not workflow:
            rep.add(FAIL, "工作流", "DH_COMFYUI_WORKFLOW 未配置，需指向一个 API format 工作流文件")
        elif not Path(workflow).expanduser().is_file():
            rep.add(FAIL, "工作流", f"路径不存在：{workflow}")
        else:
            rep.add(OK, "工作流", workflow)


def main() -> int:
    parser = argparse.ArgumentParser(description="数字人生成开工前体检（零调用、零费用）")
    parser.add_argument("--root", default=os.getenv("DH_WORK_ROOT") or str(SKILL_ROOT),
                        help="工作目录，默认技能目录")
    parser.add_argument("--platform", help="平台名或中文别名")
    parser.add_argument("--persona", help="形象素材：正脸照片或视频")
    parser.add_argument("--persona-url", help="形象素材公网直链")
    parser.add_argument("--audio", help="驱动口型的音频")
    parser.add_argument("--audio-url", help="驱动口型的音频公网直链")
    parser.add_argument("--text", help="文本稿（仅支持文本的平台）")
    parser.add_argument("--prompt", default="", help="画面描述")
    parser.add_argument("--resolution", default="", help="分辨率档位")
    parser.add_argument("--max-seconds", type=float, default=None, help="单段时长上限")
    parser.add_argument("--list-platforms", action="store_true", help="列出全部平台")
    args = parser.parse_args()

    root = Path(args.root).expanduser().resolve()
    if not root.is_dir():
        print(f"工作目录不存在：{root}")
        return 2

    rep = Report()
    values = check_environment(root, rep)

    if args.list_platforms:
        print("=== 可用平台 ===")
        for adapter in list_platforms(SKILL_ROOT):
            print(f"  {adapter.label:24} --platform {adapter.name:12} 密钥 {adapter.key_env}")
        return 0

    if not args.platform:
        rep.add(WARN, "平台", "没指定平台，用 --list-platforms 看全部可选项")
        print(rep.render())
        return 0

    resolved = resolve_name(args.platform)
    if resolved is None:
        rep.add(FAIL, "平台", f"不认识的平台 {args.platform!r}")
        print(rep.render())
        return 1

    adapter = get_adapter(resolved, SKILL_ROOT)
    rep.add(OK, "平台", f"{adapter.label}（{adapter.capability_summary()}）")
    check_platform(adapter, values, rep)

    # 素材体检
    if args.persona_url:
        persona = Persona.from_url(args.persona_url)
    elif args.persona:
        path = Path(args.persona).expanduser()
        if not path.is_file():
            rep.add(FAIL, "形象素材", f"文件不存在：{path}")
            print(rep.render())
            return 1
        persona = Persona.from_path(path)
    else:
        rep.add(FAIL, "形象素材", "没给形象素材（--persona 或 --persona-url）")
        print(rep.render())
        return 1
    rep.add(OK, "形象素材", f"{persona.display()}（{'视频' if persona.kind == 'video' else '图片'}）")

    content = Content(
        audio=Path(args.audio).expanduser() if args.audio else None,
        audio_url=args.audio_url,
        text=args.text,
    )
    if content.audio is not None:
        if not content.audio.is_file():
            rep.add(FAIL, "音频素材", f"文件不存在：{content.audio}")
            print(rep.render())
            return 1
        rep.add(OK, "音频素材", content.audio.name)

    req = DigitalRequest(
        persona=persona,
        content=content,
        prompt=args.prompt,
        resolution=args.resolution,
        max_seconds=args.max_seconds or adapter.max_seconds,
    )

    try:
        adapter.check_supported(req)
    except Exception as exc:
        rep.add(FAIL, "能力匹配", str(exc))
    else:
        rep.add(OK, "能力匹配", "这次请求的素材形态该平台支持")

    try:
        errors, warnings = adapter.inspect(req)
    except Exception as exc:
        rep.add(FAIL, "素材体检", f"体检过程出错：{exc}")
        errors, warnings = [], []

    for item in errors:
        rep.add(FAIL, "素材规格", item)
    if not errors:
        rep.add(OK, "素材规格", "符合该平台的接口限制")
    for item in warnings:
        rep.add(WARN, "画质建议", item)

    # 报价
    try:
        quote = adapter.quote(req)
        rep.add(OK, "费用预估",
                f"{quote.label}：{quote.describe()}"
                + ("" if quote.exact else "（估算，以平台账单为准）"))
        for note in quote.notes:
            rep.add(WARN, "费用说明", note)
    except Exception as exc:
        rep.add(WARN, "费用预估", f"算不了价：{exc}")

    print(rep.render())
    print(f"\n工作目录：{root}")
    print("提示：本脚本只读，不会替你修改素材或 .env。")
    return 1 if rep.blocked else 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        raise SystemExit(130)
