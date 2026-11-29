"""MiniMax 开放平台客户端：视频、文件。

只保留生成视频必需的模块。语音合成、图像生成这些与「数字人出片」无关的能力
已随口播部分一起移除。
"""

from .base import (
    API_BASE,
    ROUTES,
    MiniMaxError,
    api_base,
    api_key,
    load_env_file,
    minimax_route,
    route_label,
)
from .files import mm_ref, upload_file
from .video import (
    content_item_audio,
    content_item_image,
    content_item_text,
    content_item_video,
    create_video_task,
    download_video,
    get_video_task,
    wait_video_task,
)

__all__ = [
    "API_BASE",
    "ROUTES",
    "MiniMaxError",
    "api_base",
    "api_key",
    "content_item_audio",
    "content_item_image",
    "content_item_text",
    "content_item_video",
    "create_video_task",
    "download_video",
    "get_video_task",
    "load_env_file",
    "minimax_route",
    "mm_ref",
    "route_label",
    "upload_file",
    "wait_video_task",
]
