"""MiniMax 开放平台客户端：语音、图像、视频、文件。
另有千问AI平台（DashScope）的 HappyWan 视频客户端。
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
from .happywan import (
    HappyWanError,
    create_happywan_task,
    get_happywan_task,
    wait_happywan_task,
)
from .image import download_image, generate_image
from .speech import T2AResult, clone_voice, list_voices, t2a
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
    "HappyWanError",
    "MiniMaxError",
    "T2AResult",
    "api_base",
    "api_key",
    "clone_voice",
    "content_item_audio",
    "content_item_image",
    "content_item_text",
    "content_item_video",
    "create_happywan_task",
    "create_video_task",
    "download_image",
    "download_video",
    "generate_image",
    "get_happywan_task",
    "get_video_task",
    "list_voices",
    "load_env_file",
    "minimax_route",
    "mm_ref",
    "route_label",
    "t2a",
    "upload_file",
    "wait_happywan_task",
    "wait_video_task",
]
