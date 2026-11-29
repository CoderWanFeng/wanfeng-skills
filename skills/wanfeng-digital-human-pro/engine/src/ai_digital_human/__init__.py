"""ai-digital-human：多平台数字人生成。

顶层符号改成惰性导出（PEP 562）：只要纯计算模块时不会连带加载网络客户端，
`import ai_digital_human.pricing` 这类本地操作在没装 requests 的机器上也能跑。
报价预览、素材体检这些不花钱的动作不该被网络依赖卡住。
"""

from __future__ import annotations

from importlib import import_module
from typing import Any

# 顶层符号 → 真正定义它的子模块
_LAZY: dict[str, str] = {
    "Content": "ai_digital_human.platforms",
    "DigitalRequest": "ai_digital_human.platforms",
    "Persona": "ai_digital_human.platforms",
    "PlatformAdapter": "ai_digital_human.platforms",
    "PlatformError": "ai_digital_human.platforms",
    "Quote": "ai_digital_human.platforms",
    "get_adapter": "ai_digital_human.platforms",
    "list_platforms": "ai_digital_human.platforms",
    "resolve_name": "ai_digital_human.platforms",
    "MiniMaxError": "ai_digital_human.client",
    "create_video_task": "ai_digital_human.client",
    "upload_file": "ai_digital_human.client",
    "wait_video_task": "ai_digital_human.client",
    "count_charged_chars": "ai_digital_human.pricing",
    "estimate_cost": "ai_digital_human.pricing",
    "estimate_image_cost": "ai_digital_human.pricing",
    "estimate_video_cost": "ai_digital_human.pricing",
}

__all__ = sorted(_LAZY)


def __getattr__(name: str) -> Any:
    module_name = _LAZY.get(name)
    if module_name is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    return getattr(import_module(module_name), name)


def __dir__() -> list[str]:
    return sorted(set(globals()) | set(_LAZY))
