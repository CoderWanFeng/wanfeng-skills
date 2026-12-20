"""三条产线：声音 / 形象 / 口播。

同样采用惰性导出（PEP 562）：只用到 voice_line 的切段测算时，
不会连带加载需要 requests 的视频客户端。
"""

from __future__ import annotations

from importlib import import_module
from typing import Any

_LAZY: dict[str, str] = {
    "PersonaResult": "ai_digital_human.pipeline.persona_line",
    "generate_persona_images": "ai_digital_human.pipeline.persona_line",
    "TalkingResult": "ai_digital_human.pipeline.talking_line",
    "generate_talking_videos": "ai_digital_human.pipeline.talking_line",
    "VoiceResult": "ai_digital_human.pipeline.voice_line",
    "synthesize_script": "ai_digital_human.pipeline.voice_line",
    "generate_happywan_videos": "ai_digital_human.pipeline.happywan_line",
    "happywan_prompt_template": "ai_digital_human.pipeline.happywan_line",
}

__all__ = sorted(_LAZY)


def __getattr__(name: str) -> Any:
    module_name = _LAZY.get(name)
    if module_name is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    return getattr(import_module(module_name), name)


def __dir__() -> list[str]:
    return sorted(set(globals()) | set(_LAZY))
