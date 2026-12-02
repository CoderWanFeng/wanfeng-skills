#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""两档渲染参数（draft / final）+ QC 临时目录，零第三方依赖。

渲染器 import 用：
    from render_profile import plan, qc_dir, ffmpeg_cmd
命令行用：
    python3 render_profile.py --profile draft --project 三不接 \
        --total 3765 --fps 30 --w 1080 --h 1920
输出 JSON，字段见 plan() 的返回。

约定：draft 只缩短时间轴，绝不改设计令牌 / CANVAS / S / 配色；
      S=2 工程收尾缩放必须走 cv2.INTER_AREA（W27）。
"""
import argparse
import json
import re
import sys
import tempfile
from pathlib import Path

PROFILES = {
    "draft": {
        "seconds": 8.0,          # 5–10 秒样片，默认 8 秒
        "crf": 22,
        "preset": "veryfast",
        "qc_frames": 4,
        "skip_loudnorm": True,
        "skip_cover": True,
        "skip_full_qc": True,
        "note": "8 秒样片，改版式时先看这一版；不进发布包",
    },
    "final": {
        "seconds": None,         # 全片
        "crf": 18,
        "preset": "veryfast",
        "qc_frames": 0,          # 0 = 每场景抽帧
        "skip_loudnorm": False,
        "skip_cover": False,
        "skip_full_qc": False,
        "note": "全片 + 终检 + 响度 + 封面；产物进发布包",
    },
}


def slug(name):
    """工程名 → 目录名，避免中文/空格/特殊字符进路径。"""
    s = re.sub(r"[^\w\u4e00-\u9fff-]+", "-", str(name)).strip("-")
    return s or "untitled"


def qc_dir(project, create=False):
    """所有中间帧 / 过程帧 / contact sheet / draft 样片的根目录。"""
    root = Path(tempfile.gettempdir()) / "mg-qc" / slug(project)
    if create:
        root.mkdir(parents=True, exist_ok=True)
    return root


def ffmpeg_cmd(p, out):
    """按档位生成 ffmpeg 命令（无音轨；要合音的渲染器自行加 -i / -map）。"""
    return [
        "ffmpeg", "-v", "error", "-n",
        "-f", "rawvideo", "-pix_fmt", "rgb24",
        "-s", f"{p['w']}x{p['h']}", "-r", str(p["fps"]),
        "-i", "pipe:0",
        "-an", "-c:v", "libx264", "-preset", p["preset"], "-crf", str(p["crf"]),
        "-pix_fmt", "yuv420p", "-movflags", "+faststart",
        str(out),
    ]


def plan(profile="draft", *, total_frames=None, fps=30, w=1080, h=1920,
         project="untitled", out_dir=None):
    """返回这一档该用的全部参数。total_frames 为 None 时由 seconds 推算。"""
    if profile not in PROFILES:
        raise ValueError(f"未知档位：{profile}（用 draft / final）")
    cfg = PROFILES[profile]
    seconds = cfg["seconds"]
    if seconds is None:
        if not total_frames:
            raise ValueError("final 档必须给 total_frames")
        frames = int(total_frames)
    else:
        frames = round(seconds * fps)
        if total_frames:
            frames = min(frames, int(total_frames))
    p = {
        "profile": profile,
        "project": slug(project),
        "frames": frames,
        "start_sec": 0.0,
        "end_sec": round(frames / fps, 4),
        "fps": fps,
        "w": w,
        "h": h,
        "crf": cfg["crf"],
        "preset": cfg["preset"],
        "qc_frames": cfg["qc_frames"],
        "qc_root": str(qc_dir(project)),
        # draft 默认 /tmp/mg-qc/；final 不给默认，必须由调用方传发布包路径
        "out_dir": str(out_dir) if out_dir else (str(qc_dir(project)) if profile == "draft" else None),
        "skip_loudnorm": cfg["skip_loudnorm"],
        "skip_cover": cfg["skip_cover"],
        "skip_full_qc": cfg["skip_full_qc"],
        "note": cfg["note"],
    }
    p["ffmpeg"] = ffmpeg_cmd(p, Path(p["out_dir"]) / f"{slug(project)}-{profile}-样片.mp4"
                             if profile == "draft" else "<成片路径>")
    return p


def main():
    ap = argparse.ArgumentParser(description="两档渲染参数（draft / final）")
    ap.add_argument("--profile", choices=list(PROFILES), default="draft")
    ap.add_argument("--project", default="untitled", help="工程名（决定 QC 目录）")
    ap.add_argument("--total", type=int, default=None, help="全片总帧数（final 必填）")
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--w", type=int, default=1080)
    ap.add_argument("--h", type=int, default=1920)
    ap.add_argument("--out-dir", default=None)
    ap.add_argument("--make-qc-dir", action="store_true", help="顺手创建 QC 目录")
    a = ap.parse_args()
    if a.make_qc_dir:
        qc_dir(a.project, create=True)
    p = plan(a.profile, total_frames=a.total, fps=a.fps, w=a.w, h=a.h,
             project=a.project, out_dir=a.out_dir)
    print(json.dumps(p, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
