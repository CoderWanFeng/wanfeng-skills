#!/usr/bin/env python3
"""在当前工作目录初始化一个可用的数字人工作区。

Skill 包本身应保持只读：引擎代码复制一份到工作目录，
用户的素材、`.env` 与全部产物都留在工作目录里。

纯本地操作，不调用任何接口、不产生费用。

用法：
    # 可灵 Avatar
    python3 scripts/init_workspace.py --target ./dh --platform kling \
      --persona 自拍.jpg --audio 录音.mp3

    # 自托管 ComfyUI
    python3 scripts/init_workspace.py --target ./dh --platform comfyui \
      --workflow /path/to/workflow_api.json --audio 录音.mp3
"""

from __future__ import annotations

import argparse
import shutil
import stat
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parents[1]
ENGINE_DIR = SKILL_ROOT / "engine"
ENV_TEMPLATE = SKILL_ROOT / "templates" / "env.example"

RUNTIME_DIRS = (
    "input/persona",
    "input/audio",
    "input/assets",
    "output",
    "config",
    "logs",
)
CODE_DIRS = ("scripts", "src", "prompts")


def merge_tree(src: Path, dst: Path) -> int:
    """只补缺失文件，绝不覆盖用户已经改过的代码或产物。"""
    copied = 0
    dst.mkdir(parents=True, exist_ok=True)
    for item in sorted(src.iterdir()):
        if item.name == "__pycache__" or item.suffix == ".pyc":
            continue
        target = dst / item.name
        if item.is_dir():
            copied += merge_tree(item, target)
        elif not target.exists():
            shutil.copy2(item, target)
            copied += 1
    return copied


def place_asset(path: Path, dest_dir: Path) -> str:
    dest_dir.mkdir(parents=True, exist_ok=True)
    target = dest_dir / path.name
    if target.exists():
        return f"已存在，未覆盖：{target}"
    shutil.copy2(path, target)
    return f"已放入：{target}"


def write_env(root: Path, args) -> tuple[str, Path]:
    """按选的平台写 .env；已存在则只在末尾补注释，不动用户填的值。"""
    env_path = root / ".env"
    if env_path.exists():
        with env_path.open("a", encoding="utf-8") as handle:
            handle.write(f"\n# 本次初始化选择的平台：{args.platform}\n")
        return "已存在，追加了本次选择的注释", env_path

    if ENV_TEMPLATE.is_file():
        shutil.copy2(ENV_TEMPLATE, env_path)
    else:
        env_path.write_text("# 填入自己的密钥与服务地址\n", encoding="utf-8")

    extra = [f"DH_PLATFORM={args.platform}"]
    if args.base_url:
        extra.append(f"{args.base_url[0]}={args.base_url[1]}")
    if args.workflow:
        extra.append(f"DH_COMFYUI_WORKFLOW={Path(args.workflow).expanduser().resolve()}")

    with env_path.open("a", encoding="utf-8") as handle:
        handle.write("\n# 本次初始化选择的平台\n" + "\n".join(extra) + "\n")

    env_path.chmod(stat.S_IRUSR | stat.S_IWUSR)
    return "已从模板创建（权限 600）", env_path


def next_steps(args, env_path: Path, root: Path) -> list[str]:
    skill_root = Path(__file__).resolve().parent.parent
    steps = [
        f"填 {env_path} 里目标平台的密钥（见平台列表：python3 {skill_root / 'scripts/make_digital.py'} --list-platforms）",
    ]
    if args.base_url:
        steps.append(f"确认 {args.base_url[0]} 的取值正确")
    if args.workflow:
        steps.append(f"确认 {env_path} 里 DH_COMFYUI_WORKFLOW 指向的是 ComfyUI 的「API 格式」工作流")
    steps.append(f"把形象素材放进 {root / 'input/persona'}，音频放进 {root / 'input/audio'}")
    steps.append(
        f"体检：python3 {skill_root / 'scripts/preflight.py'} --root {root} "
        f"--platform {args.platform}"
    )
    steps.append(
        f"报价：python3 {skill_root / 'scripts/make_digital.py'} --platform {args.platform} "
        f"--persona {root / 'input/persona'} --audio {root / 'input/audio'}"
    )
    steps.append("确认费用后加 --run 真正生成")
    return steps


def main() -> int:
    parser = argparse.ArgumentParser(description="初始化数字人工作区（纯本地、零费用）")
    parser.add_argument("--target", default="./digital-human-work",
                        help="工作目录路径，默认 ./digital-human-work")
    parser.add_argument("--platform", default="minimax",
                        help="目标平台：minimax / kling / vidu / heygen / did / wanxiang / volcengine / comfyui")
    parser.add_argument("--persona", default=None, help="形象素材，复制到 input/persona/")
    parser.add_argument("--audio", default=None, help="驱动口型的音频，复制到 input/audio/")
    parser.add_argument("--workflow", default=None, help="ComfyUI 的 API format 工作流文件")
    parser.add_argument("--base-url", nargs=2, metavar=("变量名", "值"), default=None,
                        help="额外写进 .env 的一对变量名与值")
    args = parser.parse_args()

    if not ENGINE_DIR.is_dir():
        print(f"找不到引擎目录：{ENGINE_DIR}\nSkill 包可能不完整，请重新解压。")
        return 1

    root = Path(args.target).expanduser().resolve()
    existed = root.exists()
    root.mkdir(parents=True, exist_ok=True)

    copied = 0
    for name in CODE_DIRS:
        source = ENGINE_DIR / name
        if source.is_dir():
            copied += merge_tree(source, root / name)
    for name in RUNTIME_DIRS:
        (root / name).mkdir(parents=True, exist_ok=True)

    env_status, env_path = write_env(root, args)

    print(f"工作区：{root}")
    print(f"{'已存在，补齐缺失文件' if existed else '新建完成'}；引擎补入 {copied} 个文件")
    print(f".env：{env_status}")
    print(f"目标平台：{args.platform}")

    for label, value, subdir in (
        ("形象素材", args.persona, "input/persona"),
        ("驱动音频", args.audio, "input/audio"),
    ):
        if not value:
            continue
        src = Path(value).expanduser().resolve()
        if not src.is_file():
            print(f"{label}不存在，跳过：{src}")
            continue
        print(f"{label}：{place_asset(src, root / subdir)}")

    print("\n下一步：")
    for idx, step in enumerate(next_steps(args, env_path, root), start=1):
        print(f"  {idx}. {step}")
    print("\n本脚本没有发起任何网络请求，也没有产生费用。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
