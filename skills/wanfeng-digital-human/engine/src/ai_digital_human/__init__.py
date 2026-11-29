"""ai-digital-human：基于 MiniMax 开放平台的「声音 + 形象 + 口播」一体化生产工具。

顶层符号改成惰性导出（PEP 562）：只要纯计算模块时不会连带加载网络客户端，
`import ai_digital_human.pricing` 这类本地操作在没装 requests 的机器上也能跑。
报价预览、切段测算这些不花钱的动作不该被网络依赖卡住。
"""

from __future__ import annotations

from importlib import import_module
from typing import Any

# 顶层符号 → 真正定义它的子模块
_LAZY: dict[str, str] = {
    "MiniMaxError": "ai_digital_human.client",
    "clone_voice": "ai_digital_human.client",
    "create_video_task": "ai_digital_human.client",
    "generate_image": "ai_digital_human.client",
    "list_voices": "ai_digital_human.client",
    "t2a": "ai_digital_human.client",
    "upload_file": "ai_digital_human.client",
    "wait_video_task": "ai_digital_human.client",
    "generate_persona_images": "ai_digital_human.pipeline",
    "generate_talking_videos": "ai_digital_human.pipeline",
    "synthesize_script": "ai_digital_human.pipeline",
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
