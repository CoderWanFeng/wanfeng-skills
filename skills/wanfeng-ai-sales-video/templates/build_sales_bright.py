#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""晚枫 AI 带货视频 · 亮色带货渲染器（9 场景 / 数据驱动）

它替换 ai-style-video 新建选题时自带的示例渲染器 build_mg_bright.py：
示例渲染器里写死的是「Nimbus 3.0 新版速览」知识类内容，不能直接出带货片。
本文件从工程根读「商品信息卡.md」+「口播稿.md」+ 素材图，自动排 9 个带货场景。

用法（在工程目录 <商品名>-带货/MG样片-亮色动效/ 下）：
    python3 build_sales_bright.py --preview   # 只出检查图 + 重叠检测报告
    python3 build_sales_bright.py             # 渲染无声 MP4 → MG-样片-无声.mp4

要改的只有顶部「可改配置」和素材文件名；版式/动画不用动。
"""
from __future__ import annotations

import math
import re
import subprocess
import sys
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent            # <商品名>-带货/
FPS = 30

# --- mgkit: overlap guard ---
import os
import sys as _mg_sys
from pathlib import Path as _mg_Path
_mg_env = os.environ.get("MG_MGKIT_DIR")
if _mg_env:
    _mg_sys.path.insert(0, _mg_env)
else:
    _mg_here = _mg_Path(__file__).resolve()
    for _p in _mg_here.parents:
        if (_p / "mgkit" / "mgkit.py").exists():
            _mg_sys.path.insert(0, str(_p / "mgkit"))
            break
        if (_p / "模板" / "mgkit" / "mgkit.py").exists():
            _mg_sys.path.insert(0, str(_p / "模板" / "mgkit"))
            break
    else:
        _mg_sys.path.insert(0, str(_mg_here.parent.parent / "mgkit"))
from mgkit import (OverlapGuard, mark_text_layer, register_layer_texts,  # noqa: E402
                   write_report, load_evidence_or_raw, load_font,
                   SHOTS_HD_DIR, EVID_DIR, CANVAS)

# ================================================================ 可改配置
BRAND_LABEL = ""                 # 顶部标签；留空自动用「<商品名> · 带货」
CARD_NAME = "商品信息卡.md"       # 工程根下的商品卡文件名
SCRIPT_NAME = "口播稿.md"         # 工程根下的口播稿文件名
ASSETS = {                       # 素材文件名（不含扩展名），放在对应目录
    "main": "主图",              # → 素材-官网截图-HD/主图.jpg|png|webp
    "detail": "细节图",          # → 素材-证据图/细节图.jpg|png|webp
    "scene": "场景图",           # → 素材-证据图/场景图.jpg|png|webp
}
SHOW_SUBTITLE = True             # 底部口播字幕条
# ================================================================

GUARD = OverlapGuard(1080, 1920, text_thresh=0.015,
                     safe_top=0, safe_bottom=0,
                     safe_left=84, safe_right=150)

W, H = 1080, 1920
TOTAL = 24.6
NFRAMES = round(TOTAL * FPS)

# ---- 亮色杂志色卡 ----
BG = (247, 245, 240)
CARD = (255, 255, 255)
INK = (26, 26, 31)
MUTED = (132, 129, 122)
LINE = (228, 224, 216)
INDIGO = (79, 70, 229)
INDIGO_S = (233, 231, 253)
GREEN = (16, 185, 129)
GREEN_S = (214, 244, 235)
YELLOW = (250, 204, 21)
YELLOW_S = (254, 244, 200)
CORAL = (255, 107, 74)
CORAL_S = (254, 231, 225)

SAFE_L = 84
SAFE_R = W - 150
CW = SAFE_R - SAFE_L          # 846

EXTS = (".jpg", ".jpeg", ".png", ".webp")


# ================================================================ Markdown 解析
def _read(p):
    try:
        return p.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def _clean(text):
    """剥 frontmatter / HTML 注释 / 标题行 / 表格分隔行 / 装饰符。"""
    text = re.sub(r"^---\s*\n.*?\n---\s*\n", "", text, flags=re.S)
    text = re.sub(r"<!--[\s\S]*?-->", "", text)
    out = []
    for line in text.splitlines():
        if re.match(r"^\s*\|[\s\-:|]+\|\s*$", line):
            continue
        if re.match(r"^\s*#{1,6}\s", line):
            continue
        out.append(re.sub(r"[*_`>#]", "", line))
    return "\n".join(out)


def _section(text, title):
    m = re.search(r"^##\s*" + re.escape(title) + r"[^\n]*\n([\s\S]*?)(?=^##\s|\Z)",
                  text, flags=re.M)
    return m.group(1) if m else ""


def _kv(sec):
    out = {}
    for line in sec.splitlines():
        m = re.match(r"^\|\s*([^|]+?)\s*\|\s*([^|]*?)\s*\|", line)
        if not m:
            continue
        k, v = m.group(1).strip(), m.group(2).strip()
        if k in ("字段", "事实", "用途", "项") or set(k) <= set("-: "):
            continue
        out[k] = v
    return out


def load_card(path):
    text = _read(path)
    basic = _kv(_section(text, "一、基本信息"))
    crowd = _kv(_section(text, "五、人群"))
    sells = []
    for line in _section(text, "三、核心卖点").splitlines():
        m = re.match(r"^\s*\d+\.\s+(.+?)\s*$", line)
        if m:
            sells.append(m.group(1))
    return {
        "name": basic.get("商品名", "").strip(),
        "category": basic.get("类目", "").strip(),
        "price": basic.get("当前价", "").strip(),
        "currency": basic.get("币种", "").strip(),
        "promo": basic.get("优惠条件", "").strip(),
        "price_time": basic.get("价格查看时间", "").strip(),
        "sells": sells,
        "fit": crowd.get("适合谁", "").strip(),
        "unfit": crowd.get("不适合谁", "").strip(),
    }


def load_script(path):
    lines = [l.strip() for l in _clean(_read(path)).splitlines() if l.strip()]
    lines = [l for l in lines if not l.startswith(("http://", "https://"))]
    while len(lines) < 9:
        lines.append("")
    return lines[:9]


SPEC = load_card(PROJECT / CARD_NAME)
SCRIPT = load_script(PROJECT / SCRIPT_NAME)
NAME = SPEC["name"] or "（商品名待填）"
TOP_LABEL = BRAND_LABEL or (NAME[:12] + " · 带货")

# 场景时长按每句字数占比分配，让画面切换与逐句配音对得上
_WEIGHTS = [max(4, len(re.sub(r"\s", "", s))) for s in SCRIPT]
_SUM = float(sum(_WEIGHTS))
SEG_STARTS, SEG_DURS = [], []
_t = 0.0
for _w in _WEIGHTS:
    _d = TOTAL * _w / _SUM
    SEG_STARTS.append(_t)
    SEG_DURS.append(_d)
    _t += _d


# ================================================================ 基础工具
def font(size, bold=False):
    return load_font("sans_bold" if bold else "sans_regular", int(size))


def clamp(x):
    return max(0.0, min(1.0, x))


def ease_out(x):
    x = clamp(x)
    return 1 - (1 - x) ** 3


def ease_in(x):
    x = clamp(x)
    return x * x


def back_out(x, s=1.9):
    x = clamp(x)
    x -= 1
    return 1 + (s + 1) * x ** 3 + s * x ** 2


def fin(t, dur=0.30):
    return ease_out(t / dur)


@lru_cache(maxsize=512)
def text_img(s, size, color, bold=False, spacing=1.28):
    f = font(size, bold)
    lines = s.split("\n")
    ws, tops = [], []
    for ln in lines:
        bb = f.getbbox(ln)
        ws.append(bb[2] - bb[0])
        tops.append(bb[1])
    step = int(size * spacing)
    im = Image.new("RGBA", (max(ws) + 18, step * len(lines) + 18), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for i, ln in enumerate(lines):
        d.text((9, i * step + 7 - tops[i]), ln, font=f, fill=color + (255,))
    return mark_text_layer(im, s.replace("\n", " / "))


def fit_text(s, max_w, size, color, bold=True, min_size=26):
    """按宽度自动缩字号，保证不越安全区。"""
    s = s or "—"
    sz = size
    while sz > min_size:
        t = text_img(s, sz, color, bold)
        if t.width <= max_w:
            return t
        sz -= 4
    return text_img(s, min_size, color, bold)


def wrap_2(s, max_chars=9):
    """长句按标点/中点拆成最多两行，给大字用。"""
    s = s.strip()
    if len(s) <= max_chars:
        return s
    mid = len(s) // 2
    parts = re.split(r"(?<=[，。；！？、,;!?:：])", s)
    parts = [p for p in parts if p]
    if len(parts) >= 2:
        best, acc = None, ""
        for p in parts:
            acc += p
            if best is None or abs(len(acc) - mid) < abs(len(best) - mid):
                best = acc
        if best and best != s:
            rest = s[len(best):]
            if rest:
                return best + "\n" + rest
    return s[:mid] + "\n" + s[mid:]


def shadow_card(w, h, radius=26, fill=CARD, border=LINE, bw=2, blur=16, alpha=30):
    """带柔和投影的卡片，返回 (图层, padding)。"""
    pad = blur * 2
    sh = Image.new("RGBA", (w + pad * 2, h + pad * 2), (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle(
        (pad, pad + 10, pad + w - 1, pad + h - 1 + 10), radius, fill=(20, 20, 30, alpha))
    sh = sh.filter(ImageFilter.GaussianBlur(blur))
    im = Image.new("RGBA", sh.size, (0, 0, 0, 0))
    im.alpha_composite(sh)
    c = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(c).rounded_rectangle((0, 0, w - 1, h - 1), radius,
                                        fill=fill + (255,), outline=border + (255,), width=bw)
    im.alpha_composite(c, (pad, pad))
    return im, pad


@lru_cache(maxsize=256)
def chip_img(s, size, fg, fill, radius=None, pad_x=24, pad_y=12):
    t = text_img(s, size, fg, True)
    w, h = t.width + pad_x * 2, t.height + pad_y * 2
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(im).rounded_rectangle((0, 0, w - 1, h - 1), radius or h // 2,
                                         fill=fill + (255,))
    im.alpha_composite(t, (pad_x, pad_y))
    return im


def place(base, layer, x, y, a=1.0, dy=0, scale=1.0, angle=0.0):
    """带 alpha / 位移 / 缩放 / 旋转的合成，并登记文字包围盒。"""
    if a <= 0.002:
        return
    if angle:
        layer = layer.rotate(angle, expand=True, resample=Image.BICUBIC)
    if scale != 1.0:
        layer = layer.resize((max(1, int(layer.width * scale)), max(1, int(layer.height * scale))),
                             Image.LANCZOS)
    if a < 0.999:
        layer = layer.copy()
        layer.putalpha(layer.getchannel("A").point([int(i * a) for i in range(256)]))
    xx, yy = int(x), int(y + dy)
    if xx < 0 or yy < 0 or xx + layer.width > base.width or yy + layer.height > base.height:
        bx0, by0 = max(0, xx), max(0, yy)
        bx1, by1 = min(base.width, xx + layer.width), min(base.height, yy + layer.height)
        if bx1 <= bx0 or by1 <= by0:
            return
        layer = layer.crop((bx0 - xx, by0 - yy, bx1 - xx, by1 - yy))
        xx, yy = bx0, by0
    base.alpha_composite(layer, (xx, yy))
    register_layer_texts(GUARD, layer, x, y, a)


def draw_bg(base):
    d = ImageDraw.Draw(base)
    d.rectangle((0, 0, W, H), fill=BG + (255,))
    blobs = [
        ((-120, 150, 420), YELLOW_S, 70),
        ((760, 1180, 1320), GREEN_S, 76),
        ((-160, 1560, 260), INDIGO_S, 62),
    ]
    for (cx, cy, r), col, a in blobs:
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(ov).ellipse((cx - r, cy - r, cx + r, cy + r), fill=col + (a,))
        base.alpha_composite(ov)


def top_bar(base, p, label=None):
    label = label or TOP_LABEL
    tag = chip_img(label, 25, INDIGO, INDIGO_S, radius=49)
    place(base, tag, SAFE_L, 70, 1.0)
    d = ImageDraw.Draw(base)
    d.rounded_rectangle((SAFE_L, 142, SAFE_R, 150), 4, fill=LINE + (255,))
    if p > 0:
        d.rounded_rectangle((SAFE_L, 142, SAFE_L + int(CW * clamp(p)), 150), 4, fill=INDIGO + (255,))
    pct = text_img(f"{int(clamp(p) * 100)}%", 26, MUTED, True)
    place(base, pct, SAFE_R - pct.width, 60, 1.0)


# ================================================================ 素材
def find_asset(kind):
    """按 ASSETS 配置找素材文件；找不到返回预期路径（load 会给占位卡）。"""
    stem = ASSETS.get(kind, kind)
    folder = SHOTS_HD_DIR if kind == "main" else EVID_DIR
    for ext in EXTS:
        p = folder / (stem + ext)
        if p.exists():
            return p
    return folder / (stem + EXTS[0])


@lru_cache(maxsize=64)
def photo(kind, w, h):
    """按卡片尺寸等比装入素材图；缺图返回占位卡。"""
    path = find_asset(kind)
    im, _ = load_evidence_or_raw(path, (0, 0, 1, 1), w, h, brightness=0.98)
    return im


def photo_panel(base, kind, x, y, w, h, t0, delay=0.22):
    """图片白卡：入场 + 图片。"""
    a = fin(t0 - delay, 0.34)
    if a <= 0:
        return
    layer, pad = shadow_card(w, h, 24, CARD, LINE, 2, blur=16, alpha=30)
    inside = 14
    img = photo(kind, w - 2 * inside, h - 2 * inside)
    layer.alpha_composite(img, (pad + inside + (w - 2 * inside - img.width) // 2,
                                pad + inside + (h - 2 * inside - img.height) // 2))
    place(base, layer, x - pad, y - pad, a, dy=int(36 * (1 - a)))


# ================================================================ 场景
def _subtitle(base, t, i):
    """底部当前句字幕条。"""
    if not SHOW_SUBTITLE:
        return
    line = SCRIPT[i]
    if not line or i in (0, 5, 7, 8):  # 场景 1 / 6 / 8 / 9 大字本身就是这句
        return
    a = fin(t - 0.10, 0.26)
    if a <= 0:
        return
    txt = fit_text(line, CW - 56, 34, (255, 255, 255), True, 24)
    bw = CW
    bh = max(84, txt.height + 34)
    bar = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
    ImageDraw.Draw(bar).rounded_rectangle((0, 0, bw - 1, bh - 1), 22,
                                          fill=(26, 26, 31, 235))
    bar.alpha_composite(txt, ((bw - txt.width) // 2, (bh - txt.height) // 2))
    place(base, bar, SAFE_L, 1572, a, dy=int(18 * (1 - a)))


def _chip(base, t, text, fg, bg, y=300, delay=0.04):
    a = fin(t - delay, 0.26)
    if a <= 0 or not text:
        return
    place(base, chip_img(text, 27, fg, bg, radius=52), SAFE_L, y, a, dy=int(14 * (1 - a)))


def sc_hook(base, t, i):
    """场景 1：钩子大字 + 主图。"""
    _chip(base, t, SPEC["category"] or "带货", INDIGO, INDIGO_S)
    s = wrap_2(SCRIPT[0] or "这条别划走", 9)
    big = fit_text(s, CW, 92, INK, True, 52)
    a = back_out((t - 0.10) / 0.5)
    place(base, big, SAFE_L, 396, a, dy=int(46 * (1 - a)))
    photo_panel(base, "main", SAFE_L, 820, CW, 680, t, 0.28)


def sc_name(base, t, i):
    """场景 2：商品名卡。"""
    _chip(base, t, "商品", INDIGO, INDIGO_S)
    s = wrap_2(NAME, 8)
    big = fit_text(s, CW, 96, INK, True, 52)
    a = back_out((t - 0.10) / 0.5)
    place(base, big, SAFE_L, 400, a, dy=int(46 * (1 - a)))
    a2 = fin(t - 0.26, 0.30)
    cat = fit_text(SPEC["category"] or "品类未填", CW, 40, MUTED, False, 28)
    place(base, cat, SAFE_L, 690, a2, dy=int(18 * (1 - a2)))
    layer, pad = shadow_card(CW, 420, 26, INDIGO_S, INDIGO, 2, blur=16, alpha=24)
    a3 = fin(t - 0.36, 0.34)
    if a3 > 0:
        line = fit_text(SCRIPT[1] or "一句话说清是什么", CW - 88, 40, INDIGO, True, 26)
        layer.alpha_composite(line, (pad + 44 + (CW - 88 - line.width) // 2,
                                     pad + (420 - line.height) // 2))
        place(base, layer, SAFE_L - pad, 820 - pad, a3, dy=int(26 * (1 - a3)))


def sc_sell(base, t, i):
    """场景 3/4/5：卖点卡 + 图片。"""
    k = i - 2                                   # 0 / 1 / 2
    title = SPEC["sells"][k] if len(SPEC["sells"]) > k else ""
    if not title:
        title = SCRIPT[i] or ("卖点 " + str(k + 1))
    _chip(base, t, "卖点 %d" % (k + 1), INDIGO, INDIGO_S)
    s = wrap_2(title, 10)
    big = fit_text(s, CW, 74, INK, True, 44)
    a = back_out((t - 0.10) / 0.5)
    place(base, big, SAFE_L, 384, a, dy=int(40 * (1 - a)))
    kind = ("detail", "main", "scene")[k]
    photo_panel(base, kind, SAFE_L, 750, CW, 750, t, 0.24)


def sc_fit(base, t, i):
    """场景 6：适合谁（大字 = 第 6 句口播，卡片 = 适合谁）。"""
    _chip(base, t, "适合谁", GREEN, GREEN_S)
    s = wrap_2(SCRIPT[5] or (SPEC["fit"] or "以商品页为准"), 10)
    big = fit_text(s, CW, 78, INK, True, 44)
    a = back_out((t - 0.10) / 0.5)
    place(base, big, SAFE_L, 388, a, dy=int(42 * (1 - a)))
    layer, pad = shadow_card(CW, 330, 26, GREEN_S, GREEN, 2, blur=16, alpha=26)
    a2 = fin(t - 0.34, 0.34)
    if a2 > 0:
        k = fit_text("适合", 200, 44, GREEN, True, 32)
        layer.alpha_composite(k, (pad + 46, pad + 44))
        body = fit_text(SPEC["fit"] or "—", CW - 92, 42, INK, True, 26)
        layer.alpha_composite(body, (pad + 46, pad + 150))
        place(base, layer, SAFE_L - pad, 880 - pad, a2, dy=int(26 * (1 - a2)))


def sc_price(base, t, i):
    """场景 7：价格卡。"""
    _chip(base, t, "价格", (33, 33, 33), YELLOW_S)
    price = SPEC["price"] or "以商品页为准"
    cur = SPEC["currency"] or ""
    show = price if (not cur or any(ch.isdigit() for ch in price[:1]) or "¥" in price
                     or "￥" in price) else "%s %s" % (price, cur)
    big = fit_text(show, CW, 148, INK, True, 72)
    a = back_out((t - 0.10) / 0.5)
    place(base, big, SAFE_L, 420, a, dy=int(44 * (1 - a)))
    if SPEC["promo"]:
        layer, pad = shadow_card(CW, 120, 22, YELLOW_S, YELLOW, 2, blur=14, alpha=24)
        a2 = fin(t - 0.28, 0.30)
        if a2 > 0:
            p = fit_text("优惠条件：" + SPEC["promo"], CW - 56, 34, INK, True, 24)
            layer.alpha_composite(p, (pad + 28 + (CW - 56 - p.width) // 2,
                                      pad + (120 - p.height) // 2))
            place(base, layer, SAFE_L - pad, 700 - pad, a2, dy=int(22 * (1 - a2)))
    a3 = fin(t - 0.40, 0.30)
    if a3 > 0:
        when = SPEC["price_time"] or "以商品页当时为准"
        small = fit_text("价格查看时间：" + when, CW, 32, MUTED, False, 24)
        place(base, small, SAFE_L, 880, a3, dy=int(16 * (1 - a3)))


def sc_unfit(base, t, i):
    """场景 8：不适合谁（大字 = 第 8 句口播，卡片 = 不适合谁）。"""
    _chip(base, t, "不适合谁", CORAL, CORAL_S)
    s = wrap_2(SCRIPT[7] or (SPEC["unfit"] or "以商品页为准"), 10)
    big = fit_text(s, CW, 78, INK, True, 44)
    a = back_out((t - 0.10) / 0.5)
    place(base, big, SAFE_L, 388, a, dy=int(42 * (1 - a)))
    layer, pad = shadow_card(CW, 330, 26, CORAL_S, CORAL, 2, blur=16, alpha=26)
    a2 = fin(t - 0.34, 0.34)
    if a2 > 0:
        k = fit_text("不适合", 240, 44, CORAL, True, 32)
        layer.alpha_composite(k, (pad + 46, pad + 44))
        body = fit_text(SPEC["unfit"] or "—", CW - 92, 42, INK, True, 26)
        layer.alpha_composite(body, (pad + 46, pad + 150))
        place(base, layer, SAFE_L - pad, 880 - pad, a2, dy=int(26 * (1 - a2)))


def sc_cta(base, t, i):
    """场景 9：CTA。"""
    _chip(base, t, "怎么买", INDIGO, INDIGO_S)
    s = wrap_2(SCRIPT[8] or "想看的话，商品页有详细参数", 9)
    big = fit_text(s, CW, 84, INK, True, 48)
    a = back_out((t - 0.10) / 0.5)
    place(base, big, SAFE_L, 392, a, dy=int(44 * (1 - a)))
    photo_panel(base, "main", SAFE_L, 780, CW, 600, t, 0.26)
    a2 = fin(t - 0.42, 0.30)
    if a2 > 0:
        btn = chip_img("商品页见 · " + NAME[:14], 30, (255, 255, 255), INDIGO, radius=60)
        place(base, btn, SAFE_L + (CW - btn.width) // 2, 1436, a2, dy=int(20 * (1 - a2)))


SCENE_FNS = [sc_hook, sc_name, sc_sell, sc_sell, sc_sell,
             sc_fit, sc_price, sc_unfit, sc_cta]


def render_frame(t):
    GUARD.reset()
    base = Image.new("RGBA", (W, H), BG + (255,))
    draw_bg(base)
    for i, (start, dur, fn) in enumerate(zip(SEG_STARTS, SEG_DURS, SCENE_FNS)):
        if start <= t < start + dur or (i == 8 and t >= start):
            fn(base, t - start, i)
            _subtitle(base, t - start, i)
            break
    top_bar(base, t / TOTAL)
    GUARD.check(f"t={t:.2f}")
    return CANVAS.fit_frame(base.convert("RGB"))


def make_contact():
    marks = []
    for st, dur in zip(SEG_STARTS, SEG_DURS):
        marks.append(st + min(0.9, dur * 0.45))
        marks.append(st + max(0.2, dur - 0.45))
    marks = sorted(set(round(m, 2) for m in marks if m < TOTAL))
    cw, ch = CANVAS.thumb(240, 426)
    cols = 6
    rows = (len(marks) + cols - 1) // cols
    sheet = Image.new("RGB", (cw * cols, ch * rows), (235, 233, 228))
    for i, t in enumerate(marks):
        fr = render_frame(t)
        fr.save(HERE / ("帧-带货-%02d-%.1fs.png" % (i + 1, t)))
        thumb = fr.resize((cw, ch), Image.LANCZOS)
        td = ImageDraw.Draw(thumb)
        td.rectangle((0, 0, cw, 30), fill=(26, 26, 31))
        td.text((9, 4), "%.1fs  S%d" % (t, _scene_index(t) + 1), font=font(18, True),
                fill=(250, 204, 21))
        sheet.paste(thumb, ((i % cols) * cw, (i // cols) * ch))
    sheet.save(HERE / "检查图-带货.png")
    write_report(GUARD, HERE, "亮色带货")
    print("检查图 %d 格 → 检查图-带货.png" % len(marks))


def _scene_index(t):
    for i, (st, dur) in enumerate(zip(SEG_STARTS, SEG_DURS)):
        if st <= t < st + dur:
            return i
    return 8


def main():
    preview = "--preview" in sys.argv
    print("商品：%s | 场景时长：" % NAME
          + " / ".join("%.2fs" % d for d in SEG_DURS))
    make_contact()
    if preview:
        print("--preview，仅生成关键帧检查图")
        return
    out = HERE / "MG-样片-无声.mp4"
    cmd = ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", "%dx%d" % (CANVAS.W, CANVAS.H), "-r", str(FPS), "-i", "-", "-an",
           "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
           "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(out)]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for i in range(NFRAMES):
        p.stdin.write(render_frame(i / FPS).tobytes())
        if i % 240 == 0:
            print("  渲染 %d/%d" % (i, NFRAMES), flush=True)
    p.stdin.close()
    if p.wait() != 0:
        raise SystemExit("ffmpeg 失败")
    print("完成 %s  %d 帧 / %.2fs" % (out.name, NFRAMES, NFRAMES / FPS))


if __name__ == "__main__":
    main()
