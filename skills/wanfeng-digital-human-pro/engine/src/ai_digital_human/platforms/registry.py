"""平台注册表。

平台清单在 `PLATFORMS` 里登记，`get_adapter` 按名字取实例。
新增一家平台只需要写一个适配器类，再在下面登记一行。
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional

from .base import PlatformAdapter

# 适配器类在这里导入；放在函数内延迟导入，避免某个平台 SDK 缺失时整个包导入失败。
from .kling import KlingAdapter
from .vidu import ViduAdapter
from .heygen import HeyGenAdapter
from .did import DidAdapter
from .wanxiang import WanxiangAdapter
from .volcengine import VolcengineAdapter
from .comfyui import ComfyUIAdapter
from .minimax import MiniMaxAdapter


# 名称 → 适配器类。名称是 CLI 里 --platform 用的值。
PLATFORMS: dict[str, type[PlatformAdapter]] = {
    "minimax": MiniMaxAdapter,
    "kling": KlingAdapter,
    "vidu": ViduAdapter,
    "heygen": HeyGenAdapter,
    "did": DidAdapter,
    "wanxiang": WanxiangAdapter,
    "volcengine": VolcengineAdapter,
    "comfyui": ComfyUIAdapter,
}

# 对话里给用户看的中文名 → CLI 名称。
ALIASES: dict[str, str] = {
    "minimax": "minimax",
    "海螺": "minimax",
    "可灵": "kling",
    "kling": "kling",
    "快手可灵": "kling",
    "vidu": "vidu",
    "vidu": "vidu",
    "heygen": "heygen",
    "d-id": "did",
    "did": "did",
    "万相": "wanxiang",
    "阿里万相": "wanxiang",
    "百炼": "wanxiang",
    "火山": "volcengine",
    "火山引擎": "volcengine",
    "豆包": "volcengine",
    "comfyui": "comfyui",
    "自托管": "comfyui",
}


def resolve_name(name: str) -> Optional[str]:
    """把用户说的平台名（中文别名或 CLI 名）解析成 CLI 名。"""
    key = (name or "").strip().lower()
    if not key:
        return None
    if key in PLATFORMS:
        return key
    return ALIASES.get(key)


def get_adapter(name: str, skill_root: str | Path | None = None) -> PlatformAdapter:
    """按名字取适配器实例。名字不认识就抛错，并把可用列表带出来。"""
    resolved = resolve_name(name)
    if resolved is None:
        available = "、".join(sorted(PLATFORMS))
        raise KeyError(f"未知的数字人平台 {name!r}，可选：{available}")
    return PLATFORMS[resolved](skill_root)


def list_platforms(skill_root: str | Path | None = None) -> list[PlatformAdapter]:
    """列出全部平台，供体检与选型时遍历。"""
    return [cls(skill_root) for cls in PLATFORMS.values()]
