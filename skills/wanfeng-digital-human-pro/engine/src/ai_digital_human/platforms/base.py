"""多平台数字人适配层的公共类型与基类。

每个数字人平台的差异集中在三个地方：**素材怎么传**、**任务怎么建**、
**成片怎么拿**。这三件事各平台都不一样，但对外的形状应该一样——
上层只认 `PlatformAdapter` 这一个契约。

适配器只做三件事：

1. **体检**：素材不符合平台硬性规格时，在花钱之前拦下来；
2. **报价**：按平台自己的计费口径算出这次要花多少钱；
3. **生成**：提交任务、轮询、下载，返回本地视频路径。

不做什么：不写稿、不切段、不合成语音、不做剪辑包装。
"""

from __future__ import annotations

import os
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

IMAGE_SUFFIXES = {".jpg", ".jpeg", ".png", ".webp", ".heic", ".heif"}
VIDEO_SUFFIXES = {".mp4", ".mov", ".m4v", ".webm", ".mkv"}


class PlatformError(RuntimeError):
    """平台接口调用、鉴权或参数错误。

    消息必须直接能转述给用户：说清是哪家平台、报了什么、怎么改。
    """


@dataclass
class Persona:
    """形象素材。

    `path` 是本地文件；`url` 是可选的公网直链。
    有些平台（阿里云百炼、腾讯智影、D-ID）只接受公网 URL，不接受本地文件，
    这时用 `url` 传入，或先把本地文件传到对象存储再把链接给过来。
    """

    path: Optional[Path] = None
    kind: str = "image"  # "image" | "video"
    url: Optional[str] = None

    @classmethod
    def from_path(cls, path: str | Path) -> "Persona":
        p = Path(path).expanduser()
        kind = "video" if p.suffix.lower() in VIDEO_SUFFIXES else "image"
        return cls(path=p, kind=kind)

    @classmethod
    def from_url(cls, url: str, kind: str = "image") -> "Persona":
        return cls(path=None, kind=kind, url=url)

    @property
    def has_local(self) -> bool:
        return self.path is not None and self.path.is_file()

    def display(self) -> str:
        if self.url:
            return self.url
        return self.path.name if self.path else "（未指定）"


@dataclass
class Content:
    """内容来源。

    - `audio` 已有录音，驱动口型；
    - `text` 文本稿，交给平台自带的 TTS；
    - `audio_url` 已有录音的公网直链（部分平台只收 URL）。

    音频与文本至少给一个；平台支持哪个由适配器自己声明。
    """

    audio: Optional[Path] = None
    audio_url: Optional[str] = None
    text: Optional[str] = None
    voice_id: Optional[str] = None  # 平台音色 id（仅支持 text 的平台用）
    subtitle: Optional[Path] = None  # 字幕 srt，给「文本 + 音频」平台补台词

    @property
    def mode(self) -> str:
        if self.audio is not None or self.audio_url:
            return "audio"
        return "text"

    @property
    def has_audio(self) -> bool:
        return self.audio is not None or bool(self.audio_url)


@dataclass
class DigitalRequest:
    """一次生成请求。"""

    persona: Persona
    content: Content
    prompt: str = ""          # 画面描述（动作、景别、背景）
    resolution: str = ""      # 平台分辨率档位，留空用平台默认
    ratio: str = "auto"       # 画幅
    duration: Optional[float] = None  # 单段目标秒数
    max_seconds: float = 10.0 # 单段时长上限
    limit_segments: Optional[int] = None
    transition: float = 0.0   # 段间转场秒数


@dataclass
class Quote:
    """一次生成的报价。"""

    platform: str
    label: str
    amount: float = 0.0
    currency: str = "CNY"
    seconds: float = 0.0
    unit: str = "秒"          # 计费单位说明
    exact: bool = True        # False 表示「按平台规则估算」，不是确定金额
    notes: list[str] = field(default_factory=list)

    def describe(self) -> str:
        money = f"{self.amount:.2f} {self.currency}"
        if self.seconds:
            money += f"（{self.seconds:g} {self.unit}）"
        tail = "" if self.exact else "（按平台规则估算，以平台实际扣费为准）"
        return money + tail


class PlatformAdapter(ABC):
    """所有数字人平台的统一契约。"""

    # ---- 身份 ----
    name: str = ""
    label: str = ""
    docs_url: str = ""

    # ---- 鉴权配置 ----
    key_env: str = ""
    base_env: str = ""
    default_base: str = ""

    # ---- 能力声明（用于选型校验与对话提示）----
    accepts_text: bool = False
    accepts_audio: bool = False
    accepts_image_persona: bool = True
    accepts_video_persona: bool = False
    persona_requires_audio: bool = False  # 形象必须配音频才有效
    max_seconds: float = 15.0            # 单段时长上限
    min_seconds: float = 4.0             # 单段时长下限（计费按下限算）

    def __init__(self, skill_root: str | Path | None = None) -> None:
        self.skill_root = Path(skill_root) if skill_root else None
        self._base_url = ""

    # ------------------------------------------------------------------
    # 鉴权
    # ------------------------------------------------------------------
    def base_url(self) -> str:
        """接口根地址。"""
        if self._base_url:
            return self._base_url
        value = os.getenv(self.base_env, "").strip() or self.default_base
        if not value:
            raise PlatformError(
                f"{self.label} 需要设置环境变量 {self.base_env}"
                "（接口根地址）。例如在技能目录的 .env 里写一行。"
            )
        self._base_url = value.rstrip("/")
        return self._base_url

    def api_key(self) -> str:
        """读取密钥，缺失时给出可执行的指引。"""
        self.load_env()
        key = os.getenv(self.key_env, "").strip()
        if not key:
            raise PlatformError(
                f"{self.label} 需要在技能目录的 .env 里设置 {self.key_env}。"
                f"没有这个密钥无法调用接口。官方文档：{self.docs_url or '见平台官网'}"
            )
        return key

    def load_env(self) -> None:
        """从技能根目录的 .env 载入环境变量。

        .env 优先于 shell 里残留的同名变量，避免换了终端就用错 Key。
        """
        if not self.skill_root:
            return
        env_path = self.skill_root / ".env"
        if not env_path.is_file():
            return
        for line in env_path.read_text(errors="ignore").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            name, _, value = line.partition("=")
            name = name.strip()
            if name:
                os.environ[name] = value.strip().strip('"').strip("'")

    def key_configured(self) -> bool:
        """密钥是否已配置（用于体检报告，不回显密钥本身）。"""
        try:
            self.load_env()
            return bool(os.getenv(self.key_env, "").strip())
        except OSError:
            return False

    def base_url_hint(self) -> str:
        """给用户看的接口地址示例（不含任何密钥）。"""
        if self.default_base:
            return self.default_base
        if self.name == "wanxiang":
            return "https://{WorkspaceId}.cn-beijing.maas.aliyuncs.com"
        return f"https://你的平台域名"

    # ------------------------------------------------------------------
    # 能力校验
    # ------------------------------------------------------------------
    def check_supported(self, req: DigitalRequest) -> None:
        """校验这次请求的内容形态该平台吃不吃。"""
        if not req.content.has_audio and req.content.text is None:
            raise PlatformError(
                f"{self.label} 需要音频文件或文本，二选一。"
            )
        if req.content.has_audio and not self.accepts_audio:
            raise PlatformError(f"{self.label} 不接受音频驱动口型，请改成提供文本。")
        if req.content.text is not None and not self.accepts_text:
            raise PlatformError(f"{self.label} 不接受文本稿，请改成提供音频文件。")
        if req.persona.kind == "video" and not self.accepts_video_persona:
            raise PlatformError(
                f"{self.label} 只接受图片形象，请先用视频抽一张正脸帧当参考图。"
            )

    # ------------------------------------------------------------------
    # 体检与报价（子类实现）
    # ------------------------------------------------------------------
    @abstractmethod
    def inspect(self, req: DigitalRequest) -> tuple[list[str], list[str]]:
        """体检素材。返回 (不达标项, 建议项)。

        不达标项会让平台接口直接报参数错，必须在花钱之前拦下来。
        建议项不影响能不能跑，只影响成片好不好看。
        """

    @abstractmethod
    def quote(self, req: DigitalRequest) -> Quote:
        """按平台自己的计费口径报价。"""

    @abstractmethod
    def generate(self, req: DigitalRequest, out_dir: str | Path) -> list[Path]:
        """真正生成。返回本地视频片段路径列表（按顺序）。"""

    # ------------------------------------------------------------------
    # 通用工具
    # ------------------------------------------------------------------
    @staticmethod
    def size_mb(path: str | Path) -> float:
        return Path(path).stat().st_size / 1024 / 1024

    def persona_ref(self, req: DigitalRequest, *, with_prefix: bool = False) -> str:
        """形象素材引用：优先用公网直链，否则读本地文件转 base64。

        `with_prefix` 决定 base64 是否带 `data:image/png;base64,` 前缀——
        各平台要求相反（Kling 要纯 base64，Vidu 要带前缀），所以做成显式参数。
        """
        if req.persona.url:
            return req.persona.url
        if not req.persona.has_local:
            raise PlatformError("没有形象素材：请给一张图片或一个公网链接")
        from .http import read_file_base64

        return read_file_base64(req.persona.path, with_prefix=with_prefix)

    def audio_ref(self, req: DigitalRequest, *, with_prefix: bool = False) -> str:
        """音频引用：优先用公网直链，否则读本地文件转 base64。"""
        if req.content.audio_url:
            return req.content.audio_url
        if req.content.audio is None:
            raise PlatformError("没有音频素材：请给一个音频文件或一个公网链接")
        from .http import read_file_base64

        return read_file_base64(req.content.audio, with_prefix=with_prefix)

    def audio_duration(self, req: DigitalRequest) -> float:
        """音频时长。本地文件直接量；只有公网链接时量不了，返回 0。"""
        if req.content.audio is None:
            return 0.0
        from ..media.ffmpeg import probe

        return probe(req.content.audio)["duration"]

    def needs_local_audio(self) -> bool:
        """该平台是否必须本地音频文件（不接受公网直链）。

        MiniMax 要先上传文件拿 file_id，火山音频只收公网 URL 且本地文件走不了，
        所以这两家都要求本地文件；其余平台可以直接传 URL。
        """
        return False

    def capability_summary(self) -> str:
        """一句话讲清这个平台支持什么，用于对话里给用户选。"""
        bits = []
        bits.append("文本稿" if self.accepts_text else "音频驱动")
        if self.accepts_text and self.accepts_audio:
            bits.append("音频驱动")
        persona = "图片或视频形象" if self.accepts_video_persona else "图片形象"
        return f"{self.label}：{'/'.join(bits)}，{persona}，单段 ≤ {self.max_seconds:g} 秒"
