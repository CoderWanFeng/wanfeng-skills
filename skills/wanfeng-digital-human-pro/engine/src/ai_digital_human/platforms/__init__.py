"""多平台数字人适配层。

每家平台一个适配器，统一实现 `PlatformAdapter` 契约：
体检素材 → 报价 → 调接口生成 → 返回本地视频。

对外入口是 `registry.get_adapter`。
"""

from .base import (
    Content,
    DigitalRequest,
    Persona,
    PlatformAdapter,
    PlatformError,
    Quote,
)
from .registry import ALIASES, PLATFORMS, get_adapter, list_platforms, resolve_name

__all__ = [
    "ALIASES",
    "Content",
    "DigitalRequest",
    "PLATFORMS",
    "Persona",
    "PlatformAdapter",
    "PlatformError",
    "Quote",
    "get_adapter",
    "list_platforms",
    "resolve_name",
]
