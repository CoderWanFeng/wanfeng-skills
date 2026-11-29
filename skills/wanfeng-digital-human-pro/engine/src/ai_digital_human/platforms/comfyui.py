"""ComfyUI（自托管）适配器。

把一段工作流提交给本地或远端的 ComfyUI 实例，拿到视频。
工作流必须是 API format（数字节点 ID），不是 UI format。
官方文档：https://docs.comfy.org/development/comfyui-server/comms_routes.md
"""

from __future__ import annotations

import json
import uuid
from pathlib import Path
from typing import Optional

from ..media.ffmpeg import probe
from .base import DigitalRequest, PlatformAdapter, PlatformError, Quote
from .http import download, request


class ComfyUIAdapter(PlatformAdapter):
    """自托管 ComfyUI 实例。"""

    name = "comfyui"
    label = "ComfyUI 自托管"
    docs_url = "https://docs.comfy.org/development/comfyui-server/comms_routes.md"

    key_env = "COMFYUI_API_KEY"       # 自托管默认无鉴权，可留空
    base_env = "COMFYUI_BASE_URL"
    default_base = "http://127.0.0.1:8188"

    accepts_text = False
    accepts_audio = True
    accepts_video_persona = False
    persona_requires_audio = True

    max_seconds = 300.0
    min_seconds = 1.0

    AUDIO_SUFFIXES = {".mp3", ".wav", ".flac", ".m4a", ".ogg"}
    IMAGE_SUFFIXES = {".jpg", ".jpeg", ".png", ".webp"}

    def _headers(self) -> dict:
        headers = {"Content-Type": "application/json"}
        import os

        key = os.getenv(self.key_env, "").strip()
        if key:
            headers["X-API-KEY"] = key
        return headers

    def workflow_path(self) -> Optional[Path]:
        """工作流文件路径，来自 DH_COMFYUI_WORKFLOW 环境变量。"""
        import os

        value = os.getenv("DH_COMFYUI_WORKFLOW", "").strip()
        if not value:
            return None
        path = Path(value).expanduser()
        return path if path.is_file() else None

    def inspect(self, req: DigitalRequest) -> tuple[list[str], list[str]]:
        errors: list[str] = []
        warnings: list[str] = []

        workflow = self.workflow_path()
        if workflow is None:
            errors.append(
                "ComfyUI 需要一个 API format 工作流文件，"
                "在 .env 里用 DH_COMFYUI_WORKFLOW 指向它"
            )
        else:
            try:
                data = json.loads(workflow.read_text(encoding="utf-8"))
            except (OSError, ValueError) as exc:
                errors.append(f"工作流文件读不出来：{exc}")
            else:
                if not isinstance(data, dict) or not data:
                    errors.append("工作流文件格式不对，应是 API format 的节点字典")
                elif any(k.startswith("nodes") for k in data):
                    errors.append(
                        "这是 UI format 的工作流，ComfyUI API 只认 API format。"
                        "在 ComfyUI 里用「导出（API 格式）」重新导一份。"
                    )

        persona = req.persona.path
        if req.persona.kind != "image":
            errors.append("ComfyUI 数字人工作流通常只接受图片形象")
        elif persona is not None and persona.suffix.lower() not in self.IMAGE_SUFFIXES:
            errors.append(
                f"图片格式 {persona.suffix or '未知'} 不支持，要转成 jpg / jpeg / png / webp"
            )

        audio = req.content.audio
        if audio is None:
            errors.append("ComfyUI 数字人工作流需要音频")
        elif not audio.is_file():
            errors.append(f"音频文件不存在：{audio}")
        elif audio.suffix.lower() not in self.AUDIO_SUFFIXES:
            warnings.append(
                f"音频格式 {audio.suffix or '未知'} 不常见，确认工作流的音频节点能吃这个格式"
            )

        return errors, warnings

    def quote(self, req: DigitalRequest) -> Quote:
        duration = self.audio_duration(req)
        return Quote(
            platform=self.name,
            label=self.label,
            amount=0.0,
            currency="CNY",
            seconds=duration,
            unit="秒",
            exact=False,
            notes=[
                "自托管没有平台计费，成本是你自己的 GPU + 模型许可",
                "部分节点是 Partner Node（付费），需要单独配 key",
            ],
        )

    def generate(self, req: DigitalRequest, out_dir: str | Path) -> list[Path]:
        workflow = self.workflow_path()
        if workflow is None:
            raise PlatformError("没有配置 DH_COMFYUI_WORKFLOW")
        out_dir = Path(out_dir)
        out_dir.mkdir(parents=True, exist_ok=True)
        base = self.base_url()

        # 上传素材
        image_name = self._upload(base, req.persona.path, kind="image")
        audio_name = self._upload(base, req.content.audio, kind="audio")

        prompt = json.loads(workflow.read_text(encoding="utf-8"))
        # 把素材名塞进工作流里常见的 LoadImage / LoadAudio 节点
        for node in prompt.values():
            if not isinstance(node, dict):
                continue
            inputs = node.get("inputs")
            if not isinstance(inputs, dict):
                continue
            class_type = str(node.get("class_type", ""))
            if "LoadImage" in class_type and "image" in inputs:
                inputs["image"] = image_name
            if "LoadAudio" in class_type:
                for key in ("audio", "audio_file"):
                    if key in inputs:
                        inputs[key] = audio_name

        client_id = uuid.uuid4().hex
        payload = request(
            "POST", f"{base}/prompt",
            headers=self._headers(),
            json_body={"prompt": prompt, "client_id": client_id},
            platform=self.label,
        )
        prompt_id = payload.get("prompt_id") or ""
        if not prompt_id:
            raise PlatformError(f"ComfyUI 没有返回 prompt_id：{payload}")

        # 轮询历史
        import time

        deadline = time.time() + 3600
        while time.time() < deadline:
            history = request(
                "GET", f"{base}/history/{prompt_id}", headers=self._headers(),
                platform=self.label,
            )
            entry = history.get(prompt_id)
            if entry:
                status = entry.get("status") or {}
                if status.get("status_str") == "error":
                    raise PlatformError(f"ComfyUI 执行失败：{status.get('messages') or status}")
                output = self._find_video(entry)
                if output:
                    dest = out_dir / "digital.mp4"
                    self._download_output(base, output, dest)
                    return [dest]
            time.sleep(5.0)
        raise PlatformError("ComfyUI 任务超时")

    def _download_output(self, base: str, output: dict, dest: Path) -> None:
        """从 /view 拉生成物。

        /view 返回的是二进制流，不是 JSON，所以这里直接用 requests 拿字节。
        """
        import requests

        headers = {}
        import os

        key = os.getenv(self.key_env, "").strip()
        if key:
            headers["X-API-KEY"] = key
        resp = requests.get(
            f"{base}/view",
            params={
                "filename": output["filename"],
                "subfolder": output.get("subfolder", ""),
                "type": "output",
            },
            headers=headers,
            timeout=300,
        )
        resp.raise_for_status()
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(resp.content)

    def _upload(self, base: str, path: Optional[Path], *, kind: str) -> str:
        import os

        if path is None:
            raise PlatformError("缺少要上传的素材")
        headers = {}
        key = os.getenv(self.key_env, "").strip()
        if key:
            headers["X-API-KEY"] = key
        with path.open("rb") as handle:
            payload = request(
                "POST", f"{base}/upload/image",
                headers=headers,
                files={"image": (path.name, handle)},
                data={"type": "input", "overwrite": "true"},
                platform=self.label,
            )
        name = payload.get("name") or path.name
        return str(name)

    @staticmethod
    def _find_video(entry: dict) -> Optional[dict]:
        outputs = entry.get("outputs") or {}
        candidates: list[dict] = []

        def collect(value) -> None:
            if isinstance(value, list):
                for child in value:
                    collect(child)
            elif isinstance(value, dict):
                if value.get("filename"):
                    candidates.append(value)
                else:
                    for child in value.values():
                        collect(child)

        collect(outputs)
        for item in candidates:
            if item.get("type") != "output":
                continue
            if Path(str(item.get("filename", ""))).suffix.lower() in (
                ".mp4", ".mov", ".webm", ".mkv"
            ):
                return item
        return None
