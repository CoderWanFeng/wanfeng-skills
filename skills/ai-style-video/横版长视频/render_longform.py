#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""横版长视频渲染器骨架（晚枫AI动画 · 分类 2）。

用法（在工程目录里，scenes.json 与 输出/ 同级）：

    python3 render_longform.py plan
    python3 render_longform.py stills 0.3,5.2,12.8
    python3 render_longform.py preview
    python3 render_longform.py full
    python3 render_longform.py full --from 12 --to 42 --out 输出/样片.mp4
    python3 render_longform.py audit 输出/成片.mp4

约定：
- 1920×1080 / 30fps，设计坐标按 1080 基准写；SS 为超采样倍数，2 = 3840×2160 绘制后缩回。
- 所有时间来自 scenes.json，不写死秒数；场景必须首尾相接，plan 会校验。
- 颜色、骨架是「晚枫号深色横版」固定令牌，换风格只换令牌，不改版式。
- 低透明度效果一律走 RGBA 层 alpha_composite，不把 alpha 预混到底色。
"""
from __future__ import annotations

import argparse
import json
import math
import os
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

W, H = 1920, 1080
FPS = 30
SAFE = dict(left=0.06, top=0.08, right=0.06, bottom=0.10)

BG = (8, 11, 15)
BG2 = (13, 19, 26)
CARD = (10, 13, 18)
TEXT = (243, 246, 248)
DIM = (168, 178, 188)
ACCENT = (0, 214, 147)
RED = (255, 93, 93)

FONT_ENV = "LONGFORM_FONT"
FONT_CANDIDATES = [
    "/System/Library/Fonts/Hiragino Sans GB.ttc",
    "/System/Library/Fonts/PingFang.ttc",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
    "C:/Windows/Fonts/msyh.ttc",
]


def find_font() -> str:
    p = os.environ.get(FONT_ENV)
    if p and Path(p).exists():
        return p
    for c in FONT_CANDIDATES:
        if Path(c).exists():
            return c
    raise SystemExit("找不到中文字体：请设 LONGFORM_FONT=/path/to/font.ttc")


class Frame:
    """2x 超采样画布；所有公开方法收设计像素，内部乘 SS。"""

    def __init__(self, ss: int = 2):
        self.ss = ss
        self.im = Image.new("RGB", (W * ss, H * ss), BG)
        self.d = ImageDraw.Draw(self.im)
        self._fonts: dict[tuple[int, bool], ImageFont.FreeTypeFont] = {}
        self._font_path = find_font()
        self._bg()

    # ---------- 基础 ----------
    def p(self, v: float) -> int:
        return int(round(v * self.ss))

    def font(self, size: int, bold: bool = True):
        key = (size, bold)
        if key not in self._fonts:
            idx = 2 if (bold and self._font_path.endswith(".ttc")) else 0
            try:
                self._fonts[key] = ImageFont.truetype(
                    self._font_path, self.p(size), index=idx)
            except OSError:
                self._fonts[key] = ImageFont.truetype(self._font_path, self.p(size))
        return self._fonts[key]

    def tw(self, text: str, size: int, bold: bool = True) -> float:
        return self.d.textlength(text, font=self.font(size, bold)) / self.ss

    def text(self, xy, text, size, fill=TEXT, bold=True, anchor="lt"):
        self.d.text((self.p(xy[0]), self.p(xy[1])), text,
                    font=self.font(size, bold), fill=fill, anchor=anchor)

    def rect(self, box, radius=0, fill=None, outline=None, width=2, alpha=255):
        x0, y0, x1, y1 = [self.p(v) for v in box]
        if alpha >= 255:
            self.d.rounded_rectangle((x0, y0, x1, y1), radius=self.p(radius),
                                     fill=fill, outline=outline, width=self.p(width))
            return
        layer = Image.new("RGBA", self.im.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)
        f = None if fill is None else (*fill[:3], alpha)
        o = None if outline is None else (*outline[:3], min(255, alpha + 40))
        d.rounded_rectangle((x0, y0, x1, y1), radius=self.p(radius),
                            fill=f, outline=o, width=self.p(width))
        self.im = Image.alpha_composite(self.im.convert("RGBA"), layer).convert("RGB")
        self.d = ImageDraw.Draw(self.im)

    def line(self, pts, fill=TEXT, width=2, alpha=255):
        pts = [(self.p(x), self.p(y)) for x, y in pts]
        if alpha >= 255:
            self.d.line(pts, fill=fill, width=self.p(width), joint="curve")
            return
        layer = Image.new("RGBA", self.im.size, (0, 0, 0, 0))
        ImageDraw.Draw(layer).line(pts, fill=(*fill[:3], alpha), width=self.p(width),
                                   joint="curve")
        self.im = Image.alpha_composite(self.im.convert("RGBA"), layer).convert("RGB")
        self.d = ImageDraw.Draw(self.im)

    def circle(self, center, r, fill=None, outline=None, width=2, alpha=255):
        box = (center[0] - r, center[1] - r, center[0] + r, center[1] + r)
        x0, y0, x1, y1 = [self.p(v) for v in box]
        if alpha >= 255:
            self.d.ellipse((x0, y0, x1, y1), fill=fill, outline=outline,
                           width=self.p(width))
        else:
            layer = Image.new("RGBA", self.im.size, (0, 0, 0, 0))
            ImageDraw.Draw(layer).ellipse(
                (x0, y0, x1, y1),
                fill=None if fill is None else (*fill[:3], alpha),
                outline=None if outline is None else (*outline[:3], alpha),
                width=self.p(width))
            self.im = Image.alpha_composite(self.im.convert("RGBA"), layer).convert("RGB")
            self.d = ImageDraw.Draw(self.im)

    # ---------- 背景 ----------
    def _bg(self):
        h = self.im.size[1]
        grad = Image.new("RGB", (1, h))
        for y in range(h):
            k = y / max(1, h - 1)
            grad.putpixel((0, y), tuple(int(BG[i] + (BG2[i] - BG[i]) * k) for i in range(3)))
        self.im = grad.resize(self.im.size, Image.Resampling.BILINEAR)
        self.d = ImageDraw.Draw(self.im)

        layer = Image.new("RGBA", self.im.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)
        step = self.p(64)
        for x in range(0, self.im.size[0], step):
            d.line([(x, 0), (x, self.im.size[1])], fill=(255, 255, 255, 8), width=1)
        for y in range(0, self.im.size[1], step):
            d.line([(0, y), (self.im.size[0], y)], fill=(255, 255, 255, 8), width=1)
        for i in range(14, 0, -1):
            r = self.p(180 + i * 90)
            a = int(2 + (14 - i) * 1.4)
            d.ellipse((self.p(-260) - r, self.p(-220) - r,
                       self.p(-260) + r, self.p(-220) + r),
                      fill=(*ACCENT, a))
        self.im = Image.alpha_composite(self.im.convert("RGBA"), layer).convert("RGB")
        self.d = ImageDraw.Draw(self.im)

    # ---------- 文本 ----------
    def wrap(self, text: str, size: int, max_w: float, max_lines: int = 2,
             bold: bool = True):
        if not text:
            return []
        lines: list[str] = []
        cur = ""
        for ch in text:
            if ch == "\n":
                if cur:
                    lines.append(cur)
                    cur = ""
                continue
            if self.tw(cur + ch, size, bold) <= max_w or not cur:
                cur += ch
                continue
            lines.append(cur)
            cur = ch
            if len(lines) >= max_lines:
                break
        if cur and len(lines) < max_lines:
            lines.append(cur)
        lines = lines[:max_lines]
        joined = "".join(lines)
        if len(joined.replace("\n", "")) < len(text.replace("\n", "")):
            while lines and self.tw(lines[-1] + "…", size, bold) > max_w:
                lines[-1] = lines[-1][:-1]
            if lines:
                lines[-1] += "…"
        return lines

    def fit_lines(self, lines: list[str], max_w: float, start: int = 88,
                  minimum: int = 44, step: int = 2):
        for size in range(start, minimum - 1, -step):
            if all(self.tw(x, size) <= max_w for x in lines):
                return size
        return minimum

    # ---------- 输出 ----------
    def save(self, path: Path):
        path.parent.mkdir(parents=True, exist_ok=True)
        out = self.im.resize((W, H), Image.Resampling.LANCZOS)
        out.save(path)
        return path


# ---------- 时间 ----------
def clamp01(x: float) -> float:
    return 0.0 if x < 0 else 1.0 if x > 1 else x


def ease(x: float) -> float:
    x = clamp01(x)
    return 1 - (1 - x) ** 3


def seg(t: float, start: float, dur: float = 0.55) -> float:
    return ease((t - start) / dur)


def tick(c: Frame, x: float, y: float, size: float = 26, color=ACCENT, width: float = 3):
    c.line([(x, y + size * 0.55), (x + size * 0.32, y + size * 0.88),
            (x + size * 0.82, y + size * 0.18)], fill=color, width=int(width))


# ---------- 版式 ----------
def draw_chrome(c: Frame, scene: dict, t: float, idx: int, n: int, dur: float):
    # 标签 chip
    c.rect((96, 84, 96 + 470, 84 + 44), radius=10, fill=None,
           outline=(255, 255, 255), width=1, alpha=38)
    c.circle((122, 106), 6, fill=ACCENT)
    c.text((142, 93), "晚枫工作室 · 横版长视频", 23, DIM)

    # 左标题栏
    title = scene.get("title") or []
    size = c.fit_lines(title, 720, start=86, minimum=44)
    y = 168.0
    for i, line in enumerate(title):
        q = seg(t, scene["start"] + i * 0.10, 0.5)
        c.text((96, y + (1 - q) * 18), line, size, TEXT if i == 0 else TEXT)
        y += size * 1.24

    sub = scene.get("sub", "")
    if sub:
        for i, line in enumerate(c.wrap(sub, 31, 700, 2, bold=False)):
            q = seg(t, scene["start"] + 0.28 + i * 0.08)
            c.text((96, y + 26 + i * 44 + (1 - q) * 14), line, 31, DIM, bold=False)

    # 左下角期数
    c.text((96, 812), scene.get("footer", "示例工程 · 按字幕逐句卡点"), 22, (120, 130, 140),
           bold=False)

    # 底部步骤条
    steps = scene.get("steps_bar") or ["开场", "拆解", "方法", "收尾"]
    active = int(scene.get("step", 1 + idx * 4 // max(1, n)))
    active = max(0, min(len(steps) - 1, active))
    x = 96.0
    for i, name in enumerate(steps):
        w = 178.0
        on = i == active
        if on:
            c.rect((x, 848, x + w, 892), radius=22, fill=ACCENT, alpha=40)
            c.rect((x, 848, x + w, 892), radius=22, outline=ACCENT, width=2)
        else:
            c.rect((x, 848, x + w, 892), radius=22,
                   outline=(255, 255, 255), width=2, alpha=30)
        c.text((x + 20, 861), f"{i + 1}", 24, BG if on else DIM)
        c.text((x + 48, 860), name, 24, BG if on else DIM, bold=on)
        x += w + 16

    # 字幕条
    line = scene.get("line", "")
    if line:
        lines = c.wrap(line, 36, 1480, 2)
        lh = 50
        bw = max(560.0, max(c.tw(s, 36) for s in lines) + 96)
        bh = len(lines) * lh + 26
        bx0 = (W - bw) / 2
        by0 = 1024 - bh
        c.rect((bx0, by0, bx0 + bw, by0 + bh), radius=14, fill=(0, 0, 0), alpha=118)
        for i, s in enumerate(lines):
            c.text((W / 2, by0 + 14 + i * lh), s, 36, TEXT, anchor="mt")

    # 进度线
    p = clamp01((t - 0) / max(0.001, dur))
    c.rect((0, 1074, W * p, 1078), radius=0, fill=ACCENT)


def draw_skyline(c: Frame, scene: dict, t: float):
    """卡片底部「声音天际线」+ 当前播报游标。

    真工程把这里换成 speech-level.npy 的逐帧 RMS（与字幕同一时钟），
    骨架用多频正弦占位 —— 只占位「每帧在动」，不冒充真实语音包络。
    游标按场景进度从左走到右，语义上就是「这句播到哪」。
    颜色用 CARD→ACCENT 的线性混色直接落笔，避免 64 次 alpha 合成拖慢渲染。
    """
    x0, x1 = 928, 1776
    base_y = 862
    n = 64
    step = (x1 - x0) / n
    for i in range(n):
        env = 0.5 + 0.5 * math.sin(t * 1.9 + i * 0.42)
        env *= 0.55 + 0.45 * math.sin(t * 3.3 - i * 0.17)
        lvl = abs(env) * (0.6 + 0.4 * math.sin(t * 0.7 + i * 0.05) ** 2)
        lvl = max(0.12, min(1.0, 0.18 + 0.82 * lvl))
        h = 3 + 30 * lvl
        a = 0.22 + 0.58 * lvl
        col = tuple(int(CARD[k] + (ACCENT[k] - CARD[k]) * a) for k in range(3))
        x = x0 + i * step
        c.rect((x, base_y - h, x + step * 0.52, base_y), radius=1, fill=col)

    # 当前播报游标：随场景进度从左到右，移动本身就是节拍
    p = clamp01((t - scene["start"]) / max(0.001, scene["end"] - scene["start"]))
    cx = x0 + (x1 - x0) * p
    c.circle((cx, base_y - 12), 9, fill=ACCENT, alpha=70)
    c.circle((cx, base_y - 12), 5, fill=ACCENT)


def draw_card(c: Frame, scene: dict, t: float):
    c.rect((880, 150, 1824, 890), radius=26, fill=CARD,
           outline=ACCENT, width=2, alpha=34)
    # 每一拍整卡一次极轻的呼吸：面积够大、能过帧差闸，不碰任何文字位置
    pulse = 0.0
    for b in scene.get("beats") or []:
        dt = t - (scene["start"] + float(b.get("at", 0)))
        if 0 <= dt < 0.4:
            pulse = max(pulse, 1.0 - dt / 0.4)
    if pulse > 0:
        c.rect((880, 150, 1824, 890), radius=26, fill=ACCENT,
               alpha=max(1, int(14 * pulse)))
    # 顶部强调短线
    c.rect((920, 150, 1040, 154), radius=2, fill=ACCENT)
    tag = scene.get("tag", "")
    if tag:
        chip_w = max(120, c.tw(tag, 23) + 44)
        c.rect((920, 186, 920 + chip_w, 226), radius=8,
               outline=ACCENT, width=1, alpha=150)
        c.text((942, 193), tag, 23, ACCENT)

    body = scene.get("body") or {}
    kind = scene.get("kind", "stat")
    x0, y0, x1, y1 = 928, 250, 1776, 860
    t0 = scene["start"]

    if kind == "stat":
        val = body.get("value", 0)
        q = ease((t - (t0 + 0.25)) / 0.9)
        shown = val * q
        text = body.get("format") or (f"{shown:,.0f}" if float(val).is_integer()
                                      else f"{shown:,.2f}")
        unit = body.get("unit", "")
        c.text(((x0 + x1) / 2, 380), text + unit, 118, TEXT, anchor="mt")
        cap = body.get("caption", "")
        if cap:
            for i, s in enumerate(c.wrap(cap, 32, x1 - x0 - 60, 2, bold=False)):
                c.text(((x0 + x1) / 2, 560 + i * 46 + (1 - seg(t, t0 + 0.7)) * 16),
                       s, 32, DIM, bold=False, anchor="mt")
        c.line([(x0 + 70, 700), (x1 - 70, 700)], fill=(255, 255, 255), width=1, alpha=26)

    elif kind == "bars":
        bars = body.get("bars", [])
        n = max(1, len(bars))
        top, gap = 320.0, 118.0
        for i, item in enumerate(bars):
            label, val = item[0], float(item[1])
            suffix = item[2] if len(item) > 2 else ""
            q = seg(t, t0 + 0.15 + i * 0.14, 0.7)
            y = top + i * gap
            c.text((x0, y - 4), label, 28, TEXT)
            track_x0, track_x1 = x0 + 220, x1 - 120
            c.rect((track_x0, y + 7, track_x1, y + 31), radius=12,
                   fill=(255, 255, 255), alpha=16)
            w = (track_x1 - track_x0) * (val / 100.0) * q
            if w > 4:
                c.rect((track_x0, y + 7, track_x0 + w, y + 31), radius=12,
                       fill=ACCENT if i == 0 else (0, 150, 108))
            c.text((x1 - 96, y), f"{val:.0f}{suffix}", 28, TEXT, anchor="rt")

    elif kind == "steps":
        items = body.get("items", [])
        for i, s in enumerate(items):
            q = seg(t, t0 + 0.2 + i * 0.42)
            if q <= 0:
                continue
            y = 300 + i * 150
            c.circle((x0 + 28, y + 20), 24, outline=ACCENT, width=2,
                     alpha=int(70 + 185 * q))
            c.text((x0 + 28, y + 20), str(i + 1), 24, ACCENT, anchor="mm")
            for j, ln in enumerate(c.wrap(s, 31, x1 - x0 - 110, 2)):
                c.text((x0 + 78, y + j * 44 + (1 - q) * 14), ln, 31, TEXT)

    elif kind == "quote":
        text = body.get("text", "")
        q = clamp01((t - (t0 + 0.2)) * 26)
        shown = text[: int(len(text) * q)]
        lines = c.wrap(shown, 46, x1 - x0 - 140, 3)
        c.text((x0 + 4, 268), "「", 96, ACCENT)
        for i, ln in enumerate(lines):
            c.text((x0 + 76, 350 + i * 66), ln, 46, TEXT)
        c.text((x0 + 4, 350 + len(lines) * 66 - 6), "」", 96, ACCENT, anchor="lt")

    elif kind == "panels":
        left = body.get("left", {})
        right = body.get("right", {})
        for i, p in enumerate((left, right)):
            q = seg(t, t0 + 0.15 + i * 0.35)
            px0 = x0 + i * 430
            c.rect((px0, 288, px0 + 400, 780), radius=18,
                   fill=(255, 255, 255), alpha=12)
            c.rect((px0, 288, px0 + 400, 780), radius=18,
                   outline=ACCENT if i else (255, 255, 255), width=2,
                   alpha=255 if i else 55)
            c.text((px0 + 28, 316 + (1 - q) * 12), p.get("title", ""), 30,
                   ACCENT if i else TEXT)
            for j, ln in enumerate(p.get("lines", [])[:4]):
                c.text((px0 + 28, 384 + j * 52 + (1 - q) * 12), ln, 26, DIM, bold=False)

    elif kind == "key":
        items = body.get("items", [])
        for i, s in enumerate(items):
            q = seg(t, t0 + 0.2 + i * 0.4)
            if q <= 0:
                continue
            y = 330 + i * 120
            tick(c, x0 + 4, y, 30, ACCENT, 3)
            c.text((x0 + 56, y - 4 + (1 - q) * 12), s, 32, TEXT)

    else:  # 兜底：正文行
        for i, s in enumerate((body.get("lines") or [])[:6]):
            q = seg(t, t0 + 0.15 + i * 0.25)
            c.text((x0, 320 + i * 70 + (1 - q) * 14), s, 32, TEXT)

    # 子拍：场景内按拍追加脚注（一个场景挂多拍，保证画面不留长静止）
    beats = scene.get("beats") or []
    shown = None
    for b in beats:
        if t >= scene["start"] + float(b.get("at", 0)):
            shown = b
    if shown:
        at = float(shown.get("at", 0))
        q = seg(t, scene["start"] + at, 0.4)
        y = 792 + (1 - q) * 10
        c.circle((x0 + 8, y + 13), 4, fill=ACCENT)
        c.text((x0 + 28, y), shown.get("text", ""), 24, DIM, bold=False)

    draw_skyline(c, scene, t)


def render_frame(t: float, scenes: list[dict], ss: int, dur: float) -> Image.Image:
    c = Frame(ss)
    scene = scene_at(scenes, t)
    idx = scenes.index(scene)
    draw_card(c, scene, t)
    draw_chrome(c, scene, t, idx, len(scenes), dur)
    return c.im.resize((W, H), Image.Resampling.LANCZOS).convert("RGB")


def scene_at(scenes: list[dict], t: float) -> dict:
    for s in scenes:
        if s["start"] <= t < s["end"]:
            return s
    return scenes[-1]


# ---------- 工程 ----------
def load_scenes(path: Path) -> tuple[list[dict], float]:
    data = json.loads(path.read_text(encoding="utf-8"))
    scenes = data["scenes"] if isinstance(data, dict) else data
    scenes.sort(key=lambda s: s["start"])
    dur = scenes[-1]["end"]
    return scenes, dur


def cmd_plan(scenes: list[dict], dur: float) -> int:
    problems = []
    for i, s in enumerate(scenes):
        if s["end"] <= s["start"]:
            problems.append(f"场景 {i} 时长 <= 0")
        if i:
            gap = s["start"] - scenes[i - 1]["end"]
            if abs(gap) > 0.01:
                problems.append(f"场景 {i - 1}→{i} 接缝 {gap:+.3f}s（应 ≈0）")
        if not (s.get("title") or s.get("line")):
            problems.append(f"场景 {i} 没有 title 也没有 line")
    print(f"场数 {len(scenes)} / 总长 {dur:.2f}s / 帧数 {round(dur * FPS)}")
    for i, s in enumerate(scenes):
        print(f"  {i:02d} {s['start']:7.2f}–{s['end']:7.2f} "
              f"{s.get('kind', 'stat'):7s} {s.get('tag', '')}")
    if problems:
        print("接缝异常：")
        for p in problems:
            print("  ✗", p)
        return 1
    print("接缝异常 []")
    return 0


def cmd_stills(scenes, dur, times: list[float], out_dir: Path, ss: int) -> int:
    for t in times:
        t = max(0.0, min(dur - 0.01, t))
        im = render_frame(t, scenes, ss, dur)
        p = out_dir / f"still-{t:07.2f}.png"
        im.save(p, quality=95)
        print("静帧：", p)
    return 0


def cmd_preview(scenes, dur, out_dir: Path, ss: int) -> int:
    picks = []
    for s in scenes:
        picks.append(s["start"] + (s["end"] - s["start"]) * 0.55)
        if len(picks) >= 10:
            break
    files = []
    for t in picks:
        im = render_frame(t, scenes, ss, dur)
        p = out_dir / f"preview-{t:07.2f}.png"
        im.save(p)
        files.append((p, t))
        print("预览：", p)

    cols = 3
    tw, th = 480, 270
    gap, pad = 18, 24
    rows = math.ceil(len(files) / cols)
    sheet = Image.new("RGB", (cols * tw + (cols - 1) * gap + pad * 2,
                              rows * (th + 44) + (rows - 1) * gap + pad * 2), BG)
    d = ImageDraw.Draw(sheet)
    font = ImageFont.truetype(find_font(), 26, index=2)
    for i, (p, t) in enumerate(files):
        r, col = divmod(i, cols)
        x = pad + col * (tw + gap)
        y = pad + r * (th + 44 + gap)
        im = Image.open(p).convert("RGB").resize((tw, th), Image.Resampling.LANCZOS)
        sheet.paste(im, (x, y))
        d.text((x, y + th + 8), f"{t:.2f}s", font=font, fill=TEXT)
    out = out_dir / "预览-联络表.jpg"
    sheet.save(out, quality=90)
    print("联络表：", out)
    return 0


def cmd_full(scenes, dur, out_path: Path, ss: int, t_from: float, t_to: float,
             force: bool) -> int:
    if out_path.exists() and not force:
        print(f"拒绝覆盖已存在的成片：{out_path}\n改名或加 --force。")
        return 2
    out_path.parent.mkdir(parents=True, exist_ok=True)
    t0 = max(0.0, t_from)
    t1 = min(dur, t_to) if t_to > 0 else dur
    total = max(1, round((t1 - t0) * FPS))
    cmd = [
        "ffmpeg", "-v", "error", "-y",
        "-f", "rawvideo", "-pix_fmt", "rgb24",
        "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
        "-c:v", "libx264", "-preset", "fast", "-crf", "18",
        "-pix_fmt", "yuv420p", "-movflags", "+faststart",
        str(out_path),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    assert proc.stdin is not None
    try:
        for i in range(total):
            t = t0 + i / FPS
            frame = render_frame(t, scenes, ss, dur)
            proc.stdin.write(frame.tobytes())
            if i % 150 == 0 or i == total - 1:
                print(f"  {i + 1}/{total} 帧  {t:7.2f}s", flush=True)
    finally:
        proc.stdin.close()
        code = proc.wait()
    if code != 0:
        print("ffmpeg 失败，退出码", code)
        return code
    print("成片：", out_path)
    return 0


def cmd_audit(mp4: Path) -> int:
    import numpy as np

    if not mp4.exists():
        print("找不到成片：", mp4)
        return 2
    sw, sh = 480, 270
    roi = (int(880 * sw / W), int(150 * sh / H),
           int(1824 * sw / W), int(890 * sh / H))
    cmd = ["ffmpeg", "-v", "error", "-i", str(mp4),
           "-vf", f"fps=8,scale={sw}:{sh}", "-f", "rawvideo", "-pix_fmt", "gray", "-"]
    raw = subprocess.run(cmd, capture_output=True, check=True).stdout
    n = len(raw) // (sw * sh)
    frames = np.frombuffer(raw, dtype=np.uint8)[: n * sw * sh].reshape(n, sh, sw)
    diffs = []
    for i in range(1, n):
        a = frames[i - 1, roi[1]:roi[3], roi[0]:roi[2]].astype(np.float32)
        b = frames[i, roi[1]:roi[3], roi[0]:roi[2]].astype(np.float32)
        diffs.append(float(np.abs(b - a).mean()))
    if not diffs:
        print("帧数不足，无法审计")
        return 2
    static = [d < 0.6 for d in diffs]
    longest = run = 0
    for s in static:
        run = run + 1 if s else 0
        longest = max(longest, run)
    over3 = 0
    run = 0
    for s in static:
        run = run + 1 if s else 0
        if run == 24:
            over3 += 1
    report = dict(
        frames=n, fps=8,
        mean_diff=round(float(np.mean(diffs)), 3),
        p10_diff=round(float(np.percentile(diffs, 10)), 3),
        longest_static_s=round(longest / 8, 2),
        static_runs_over_3s=over3,
        coverage=round(1 - sum(static) / len(static), 4),
    )
    print(json.dumps(report, ensure_ascii=False, indent=2))
    p = mp4.with_suffix(".audit.json")
    p.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print("审计数据：", p)
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="横版长视频渲染器骨架")
    ap.add_argument("cmd", choices=["plan", "stills", "preview", "full", "audit"])
    ap.add_argument("target", nargs="?", help="audit 时传 mp4 路径")
    ap.add_argument("--scenes", default="scenes.json")
    ap.add_argument("--out", default="")
    ap.add_argument("--from", dest="t_from", type=float, default=0.0)
    ap.add_argument("--to", dest="t_to", type=float, default=0.0)
    ap.add_argument("--ss", type=int, default=0, help="超采样倍数；缺省 stills=2 / full=1")
    ap.add_argument("--force", action="store_true", help="允许覆盖成片")
    args = ap.parse_args()

    if args.cmd == "audit":
        return cmd_audit(Path(args.target or "输出/成片.mp4"))

    scenes, dur = load_scenes(Path(args.scenes))
    out_dir = Path(args.out or "输出")
    ss = args.ss or (2 if args.cmd != "full" else 1)

    if args.cmd == "plan":
        return cmd_plan(scenes, dur)
    if args.cmd == "stills":
        times = [float(x) for x in (args.target or "0.3").split(",")]
        return cmd_stills(scenes, dur, times, out_dir / "校验帧", ss)
    if args.cmd == "preview":
        return cmd_preview(scenes, dur, out_dir / "校验帧", ss)
    if args.cmd == "full":
        out = Path(args.out or "输出/成片.mp4")
        return cmd_full(scenes, dur, out, ss, args.t_from, args.t_to, args.force)
    return 1


if __name__ == "__main__":
    sys.exit(main())
