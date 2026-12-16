#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""晚枫写作搭子 · 按文章段落生成信息插图（Pillow 代码生图，不调生图模型）。

这是**默认配图方式**：不调用任何生图模型、不联网、不花钱。图里的每一个字
都由调用方（Agent 读文章后）写进 spec，脚本只负责排版绘制，不编造、不改写
内容。五种风格可选，不选就是 mograph 默认风格。

用法：
  python3 illustrate.py --spec spec.json --out <文章目录>/素材/261201-xxx.jpg   # 默认 mograph
  python3 illustrate.py --spec spec.json --out ... --style warm
  python3 illustrate.py --spec spec.json --out ... --style ink
  python3 illustrate.py --spec spec.json --out ... --style editorial

spec.json（文字必须来自文章原文，脚本不生成内容）：
{
  "type": "flow" | "compare" | "checklist" | "quote" | "stats" | "heatmap",
  "title": "晚枫数字人的三步用法",
  "subtitle": "给素材 → 给台词 → 等出片",
  "eyebrow": "三步用法",                     // 可选
  "size": [1200, 640],                       // 可选，heatmap / 拼贴建议 [1200, 810]
  "cards": [
    {"no": "1", "title": "丢素材", "body": "一段视频或一张照片"},
    {"no": "2", "title": "给台词", "body": "想让他说的话"},
    {"no": "3", "title": "等出片", "body": "4 到 10 秒的短片"}
  ],
  // stats 版式用 big（大数字）+ title（这档是什么）+ body（一句人话）
  // heatmap 版式改用：
  //   "row_labels": ["做视频", "写代码"], "col_labels": ["免费工具", "免费 Token"],
  //   "values": [[9, 2], [16, 0]],        // 与正文表格逐格对得上，不许估
  //   "col_hl": 1,                        // 整列同值时圈出来（可选）
  "footer": "· 晚枫自制插图"                  // 可选
}

字段校验（缺字段、拼错字段名、卡片为空都会直接退出码 1 报错，不再静默出空图）：
  flow       需要 2–4 张 cards，每张至少 title 或 body
  compare    需要 2–3 张 cards，每张至少 title 或 body
  checklist  需要 1–5 张 cards，每张至少 title 或 body
  quote      需要 title（引文正文）；subtitle 可选
  stats      需要 1–4 张 cards，每张必须有 big，另有 title / body / color 可选
  heatmap    需要 row_labels / col_labels / values；values 行数 = 行标签数，
             每行列数 = 列标签数，单元格必须是数字；col_hl 可选（列索引）
  顶层允许字段：type / title / subtitle / eyebrow / size / cards / footer /
               row_labels / col_labels / values / col_hl
  卡片允许字段：no / title / body / big / color；未知字段会报错并列出允许字段

风格：
  warm      暖白底 + 橙红强调，与既有 warm_illustration.py 一致（纯观点、生活向文章）
  ink       纯白底 + 墨黑 + 细线，极简克制
  note      浅黄便签底 + 深棕字，轻松随性
  mograph   「剪视频（晚枫）」：默认风格，与 mograph-pro 自动剪视频同一套设计令牌
            （冷深墨渐变 #0A0E13→#101720 + 6% 网格 + 左上品牌绿晕光、
              白字 #F3F6F8、品牌绿 #00D693 卡片刻度条、琥珀 #FFC24B 利益点、
              亮青 #9BF0D4 描边强调）。与排版主题 --theme mograph 成套使用。
  editorial 「深色杂志感（晚枫）」：墨底 #100F0B + 56px 点阵 + 右上柠檬绿/左下
            红双晕光 + 颗粒暗角，米白正文 #F7F1E3，柠檬绿 #C6F24E 只给最大数字，
            红 #FF543A 只给"空/坑/已下线"，琥珀 #EEAA48 给会过期的东西。
            适合晒数据、晒池子、晒对比的证据型文章；与封面同套色。

产出默认 1200×640（2 倍超采样后 LANCZOS 缩回），可用 spec 里的 "size" 覆盖。
依赖 Pillow；numpy 可选（有则加颗粒暗角）。缺依赖会明确报错，请用带 Pillow 的
解释器运行（例如项目 venv）。
"""
import argparse
import json
import os
import sys
from datetime import datetime
from pathlib import Path

try:
    from PIL import Image, ImageDraw, ImageFilter, ImageFont
except ImportError:
    sys.exit("缺少 Pillow。请改用带 Pillow 的解释器运行本脚本"
             "（或先执行：pip3 install pillow）")

S = 2                       # 超采样倍数
W, H = 1200, 640
PAD = 64

# 前三套是暖白 / 极简 / 便签；mograph 与 mograph-pro 自动剪视频共用设计令牌
# （references/wanfeng-path.md §4.1 配色 / §5.7 胶囊配对铁律）：
# INK(8,11,15)→渐变 #0A0E13→#101720、TEXT(243,246,248)、DIM(168,178,188)、
# ACCENT(0,214,147) 品牌绿、AMBER(255,194,75) 利益点、亮青(155,240,212) 描边强调。
# grad/grid/glow/tick/badge_fg 只有 mograph 有，旧风格走原路径、行为完全不变。
STYLES = {
    "warm": {"bg": (250, 247, 241), "card": (255, 255, 255),
             "panel": (238, 240, 243), "accent": (240, 118, 40),
             "ink": (28, 32, 38), "line": (226, 229, 233),
             "dim": (126, 134, 144), "dim2": (162, 167, 173)},
    "ink":  {"bg": (255, 255, 255), "card": (255, 255, 255),
             "panel": (246, 246, 246), "accent": (31, 35, 40),
             "ink": (31, 35, 40), "line": (210, 210, 210),
             "dim": (110, 110, 110), "dim2": (160, 160, 160)},
    "note": {"bg": (255, 248, 225), "card": (255, 253, 244),
             "panel": (250, 235, 196), "accent": (198, 124, 42),
             "ink": (74, 56, 36), "line": (232, 214, 170),
             "dim": (140, 116, 80), "dim2": (176, 156, 120)},
    "mograph": {
        "bg": (10, 14, 19), "bg2": (16, 23, 32),
        "card": (18, 27, 38), "panel": (24, 38, 51),
        "accent": (0, 214, 147), "ink": (243, 246, 248),
        "line": (42, 58, 71), "dim": (168, 178, 188), "dim2": (110, 126, 142),
        "amber": (255, 194, 75), "mint": (155, 240, 212),
        "badge_fg": (8, 14, 12),          # 实心绿胶囊上的深墨字（§5.7）
        "body": (205, 215, 224), "arrow": (0, 214, 147),
        "grad": True, "grid": True, "glow": True, "tick": True,
    },
    # editorial =「深色杂志感（晚枫）」，公众号封面与正文配图共用的一套色：
    # 墨底 + 点阵 + 双晕光 + 颗粒暗角。柠檬绿只给最大数字，红只给坑/空/下线，
    # 琥珀给"会过期"。字体优先腾讯光标楷（无则回落系统黑体），见 _FAM。
    "editorial": {
        "bg": (16, 15, 11), "bg2": (22, 21, 16),
        "card": (30, 29, 24), "panel": (38, 36, 29),
        "accent": (198, 242, 78), "ink": (247, 241, 227),
        "line": (56, 53, 43), "dim": (176, 168, 152), "dim2": (120, 113, 100),
        "red": (255, 84, 58), "amber": (238, 170, 72), "zero": (66, 28, 24),
        "dot": (48, 45, 36), "badge_fg": (16, 15, 11),
        "body": (223, 217, 203), "arrow": (198, 242, 78),
        "grad": True, "dots": True, "glow2": True, "grain": True,
    },
}

_FONT_CANDIDATES = [
    os.environ.get("WARM_ILLUS_FONT", ""),
    "/System/Library/Fonts/Hiragino Sans GB.ttc",
    "/System/Library/Fonts/PingFang.ttc",
    "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
    "C:/Windows/Fonts/msyh.ttc",
]
# editorial 风格优先用腾讯楷黑（封面同款）。用户字体目录用 expanduser 取，
# 不把用户名写进代码。找不到就回落上面的系统黑体，不影响出图。
_FONT_BOLD_EXTRA = [os.path.expanduser("~/Library/Fonts/TencentSans-W7.ttf")]
_FONT_REG_EXTRA = [os.path.expanduser("~/Library/Fonts/TencentSans-W3.ttf")]
_FAM = "system"                 # main() 按 --style 设为 "editorial"
_fc, _font_path = {}, {}


def _find_font(bold=True):
    if _FAM == "editorial":
        cands = (_FONT_BOLD_EXTRA if bold else _FONT_REG_EXTRA) + _FONT_CANDIDATES
    else:
        cands = _FONT_CANDIDATES
    key = ("path", _FAM, bold)
    if key not in _font_path:
        _font_path[key] = next((p for p in cands if p and os.path.exists(p)), "")
        if not _font_path[key]:
            raise FileNotFoundError(
                "找不到中文字体，请设置 WARM_ILLUS_FONT=/path/to/font.ttc")
    return _font_path[key]


def font(size, bold=True):
    key = (size, bold, _FAM)
    if key not in _fc:
        fp = _find_font(bold)
        idx = 2 if (bold and fp.endswith(".ttc")) else 0
        try:
            _fc[key] = ImageFont.truetype(fp, int(size * S), index=idx)
        except Exception:
            _fc[key] = ImageFont.truetype(fp, int(size * S))
    return _fc[key]


def tw(s, size, bold=True):
    return font(size, bold).getlength(s) / S


def text(img, xy, s, size, color, bold=True, anchor="lt"):
    ImageDraw.Draw(img).text((xy[0] * S, xy[1] * S), s, font=font(size, bold),
                             fill=color + (255,), anchor=anchor)


def fit_text(img, xy, s, size, color, bold=True, maxw=10 ** 6, minsize=17,
             anchor="lt"):
    while size > minsize and tw(s, size, bold) > maxw:
        size -= 1
    text(img, xy, s, size, color, bold, anchor)
    return size


def wrap(s, size, maxw, bold=True):
    """按像素宽度折行（中文逐字累加，不做语义改写）。"""
    lines, cur = [], ""
    for ch in str(s):
        if ch == "\n":
            lines.append(cur)
            cur = ""
            continue
        if cur and tw(cur + ch, size, bold) > maxw:
            lines.append(cur)
            cur = ch
        else:
            cur += ch
    if cur:
        lines.append(cur)
    return lines


def add_grain_vignette(img, sigma=2.6, vignette=0.30):
    """颗粒 + 暗角（editorial 专用，让深底不像纯色 PPT）。没装 numpy 就直接返回，
    不影响出图，只是画面略平。噪声按行加同一个值（竖条状），比逐像素更接近胶片。"""
    try:
        import numpy as np
    except ImportError:
        return img
    w, h = img.size
    arr = np.asarray(img.convert("RGB")).astype(np.int16)
    arr += np.random.normal(0, sigma, (h, 1, 1)).astype(np.int16)
    yy, xx = np.mgrid[0:h, 0:w]
    d = np.sqrt((xx - w / 2) ** 2 + (yy - h / 2) ** 2) / (np.hypot(w, h) / 2)
    f = (1 - vignette * np.clip(d, 0, 1) ** 1.6)[..., None]
    arr = np.clip(arr * f, 0, 255).astype(np.uint8)
    return Image.fromarray(arr).convert("RGBA")


def make_background(C):
    """mograph：竖向渐变 + 6% 网格 + 左上品牌绿晕光（§4.1 bg_layer）。
    editorial：竖向渐变 + 56px 点阵 + 右上柠檬绿/左下红晕光 + 颗粒暗角。
    旧三风格仍是纯色。半透明元素走独立 RGBA 图层再 alpha_composite——
    Pillow 直接把半透明画在 RGBA 图上会丢弃 alpha、变成实色边。"""
    img = Image.new("RGBA", (W * S, H * S), C["bg"] + (255,))
    if not C.get("grad"):
        return img
    top, bot = C["bg"], C["bg2"]
    d = ImageDraw.Draw(img)
    for yy in range(H * S):
        t = yy / max(1, H * S - 1)
        d.line([(0, yy), (W * S, yy)],
               fill=tuple(int(top[i] + (bot[i] - top[i]) * t) for i in range(3)) + (255,))
    if C.get("grid"):
        layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
        gd = ImageDraw.Draw(layer)
        step = 90 * S
        for xx in range(0, W * S, step):
            gd.line([(xx, 0), (xx, H * S)], fill=(255, 255, 255, 15))
        for yy in range(0, H * S, step):
            gd.line([(0, yy), (W * S, yy)], fill=(255, 255, 255, 15))
        img = Image.alpha_composite(img, layer)
    if C.get("dots"):                       # 点阵比网格更柔，深底不刺眼
        layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
        gd = ImageDraw.Draw(layer)
        step, r = 56 * S, max(1, S)
        dc = C.get("dot", (48, 45, 36)) + (255,)
        for yy in range(step // 2, H * S, step):
            for xx in range(step // 2, W * S, step):
                gd.ellipse([xx - r, yy - r, xx + r, yy + r], fill=dc)
        img = Image.alpha_composite(img, layer)
    if C.get("glow"):
        layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
        ImageDraw.Draw(layer).ellipse(
            [(-170 * S, -220 * S), (400 * S, 300 * S)], fill=C["accent"] + (40,))
        img = Image.alpha_composite(img, layer.filter(ImageFilter.GaussianBlur(110 * S)))
    if C.get("glow2"):                      # 两处晕光：右上主色给"多"，左下红给"坑"
        layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
        ld = ImageDraw.Draw(layer)
        ld.ellipse([(W - 560) * S, -280 * S, (W + 200) * S, 420 * S],
                   fill=C["accent"] + (34,))
        ld.ellipse([-240 * S, (H - 360) * S, 420 * S, (H + 180) * S],
                   fill=C.get("red", (255, 84, 58)) + (26,))
        img = Image.alpha_composite(img, layer.filter(ImageFilter.GaussianBlur(120 * S)))
    if C.get("grain"):
        img = add_grain_vignette(img)
    return img


def card(img, box, C, radius=22, fill=None, outline=None, tick=None):
    x, y, w, h = box
    d = ImageDraw.Draw(img)
    d.rounded_rectangle(
        [x * S, y * S, (x + w) * S, (y + h) * S], radius=radius * S,
        fill=(fill or C["card"]) + (255,),
        outline=(outline or C["line"]) + (255,), width=max(1, S))
    if tick if tick is not None else C.get("tick"):
        # 卡片左侧一道绿色刻度条：6 段递减透明度（§4.1 卡片规范），radius 4。
        # 用「品牌绿按 alpha 混到卡片底色」的实色画，避免 alpha_composite
        # 返回新对象、调用方拿不到而丢失刻度条。
        base = fill or C["card"]
        seg_h = (h - 48) / 6
        for i in range(6):
            a = 0.88 * (1 - i / 6.5)
            col = tuple(int(base[j] + (C["accent"][j] - base[j]) * a)
                        for j in range(3))
            d.rounded_rectangle(
                [(x + 12) * S, (y + 24 + i * (seg_h + 5)) * S,
                 (x + 18) * S, (y + 24 + i * (seg_h + 5) + seg_h) * S],
                radius=4 * S, fill=col + (255,))


def badge(img, cx, cy, C, label=None, r=24):
    d = ImageDraw.Draw(img)
    d.ellipse([(cx - r) * S, (cy - r) * S, (cx + r) * S, (cy + r) * S],
              fill=C["accent"] + (255,))
    fg = C.get("badge_fg", (255, 255, 255))   # 实心绿胶囊配深墨字（§5.7 W10）
    if label:
        text(img, (cx, cy), str(label), 24, fg, bold=True, anchor="mm")
    else:  # 勾选
        d.line([(cx - 9) * S, cy * S, (cx - 2) * S, (cy + 8) * S,
                (cx + 10) * S, (cy - 8) * S],
               fill=fg + (255,), width=3 * S, joint="curve")


def arrow(img, x, y, C):
    d = ImageDraw.Draw(img)
    col = C.get("arrow", C["dim2"])
    d.line([x * S, y * S, (x + 22) * S, y * S],
           fill=col + (255,), width=2 * S)
    d.polygon([((x + 22) * S, y * S), ((x + 13) * S, (y - 6) * S),
               ((x + 13) * S, (y + 6) * S)], fill=col + (255,))


def header(img, C, spec, skip_text=False):
    d = ImageDraw.Draw(img)
    y = 52
    eyebrow = spec.get("eyebrow", "")
    if eyebrow:
        # 剪视频里的小标签走琥珀 / 品牌绿（§5.2），旧风格仍是次要灰
        text(img, (PAD, y), eyebrow, 19, C.get("amber", C["dim"]), bold=False)
        y += 34
    d.line([PAD * S, y * S, (W - PAD) * S, y * S],
           fill=C["line"] + (255,), width=max(1, S))
    y += 26
    if skip_text:  # quote 版式：大字放卡片里，页头不重复画标题副句
        return y
    fit_text(img, (PAD, y), spec.get("title", ""), 40, C["ink"],
             maxw=W - 2 * PAD, minsize=26)
    y += 62
    sub = spec.get("subtitle", "")
    if sub:
        fit_text(img, (PAD, y), sub, 22, C["dim"], bold=False,
                 maxw=W - 2 * PAD, minsize=16)
    return y + 54


def footer(img, C, spec):
    text(img, (PAD, H - 42), spec.get("footer", "· 晚枫自制插图"),
         17, C["dim2"], bold=False)


def body_lines(img, lines, x, y, size, C, lh=34, max_lines=5):
    col = C.get("body", C["ink"])   # 深色主题卡片正文用稍柔的白，不刺眼
    for i, ln in enumerate(lines[:max_lines]):
        text(img, (x, y + i * lh), ln, size, col, bold=False)
    return y + min(len(lines), max_lines) * lh


def draw_flow(img, C, spec, top):
    cards = spec.get("cards", [])[:4]
    n = max(2, len(cards))
    gap, ch = 30, 286
    cw = (W - 2 * PAD - gap * (n - 1)) / n
    for i, c in enumerate(cards):
        x = PAD + i * (cw + gap)
        card(img, (x, top, cw, ch), C)
        badge(img, x + 44, top + 48, C, c.get("no", str(i + 1)))
        fit_text(img, (x + 26, top + 92), c.get("title", ""), 27, C["ink"],
                 maxw=cw - 52, minsize=19)
        lines = wrap(c.get("body", ""), 20, cw - 52, bold=False)
        body_lines(img, lines, x + 26, top + 142, 20, C, lh=32, max_lines=4)
        if i < n - 1:
            arrow(img, x + cw + 4, top + ch / 2, C)


def draw_compare(img, C, spec, top):
    cards = spec.get("cards", [])[:3]
    n = max(2, len(cards))
    gap, ch = 30, 286
    cw = (W - 2 * PAD - gap * (n - 1)) / n
    for i, c in enumerate(cards):
        x = PAD + i * (cw + gap)
        card(img, (x, top, cw, ch), C)
        d = ImageDraw.Draw(img)
        d.rounded_rectangle([x * S, top * S, (x + cw) * S, (top + 8) * S],
                            radius=4 * S, fill=C["accent"] + (255,))
        fit_text(img, (x + 26, top + 40), c.get("title", ""), 27, C["ink"],
                 maxw=cw - 52, minsize=19)
        lines = wrap(c.get("body", ""), 20, cw - 52, bold=False)
        body_lines(img, lines, x + 26, top + 96, 20, C, lh=34, max_lines=5)


def draw_checklist(img, C, spec, top):
    cards = spec.get("cards", [])[:5]
    rh = min(74, (H - 90 - top) / max(1, len(cards)))
    for i, c in enumerate(cards):
        y = top + i * rh
        card(img, (PAD, y, W - 2 * PAD, rh - 12), C, radius=16)
        badge(img, PAD + 48, y + (rh - 12) / 2, C, r=20)
        s = c.get("title", "")
        if c.get("body"):
            s = s + "——" + c["body"] if s else c["body"]
        fit_text(img, (PAD + 92, y + (rh - 12) / 2), s, 24, C["ink"],
                 bold=False, maxw=W - 2 * PAD - 140, minsize=17, anchor="lm")


def draw_quote(img, C, spec, top):
    area_top, area_h = top + 8, H - 100 - top - 8
    lines = wrap(spec.get("title", ""), 46, W - 2 * PAD - 160, bold=True)[:4]
    sub = spec.get("subtitle", "")
    sub_h = 46 if sub else 0
    box_h = min(area_h, max(260, len(lines) * 64 + sub_h + 96))
    y0 = area_top + (area_h - box_h) / 2          # 卡片在剩余区域垂直居中
    # quote 自带左侧实心长竖条，不再叠加卡片刻度条（否则两道绿条重复）
    card(img, (PAD, y0, W - 2 * PAD, box_h), C, radius=26, fill=C["panel"], tick=False)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([(PAD + 36) * S, (y0 + 36) * S,
                         (PAD + 44) * S, (y0 + 36 + 150) * S],
                        radius=4 * S, fill=C["accent"] + (255,))
    y = y0 + (box_h - len(lines) * 64 - sub_h) / 2  # 文字在卡内垂直居中
    for i, ln in enumerate(lines):
        text(img, (PAD + 76, y + i * 64), ln, 46, C["ink"], bold=True)
    if sub:
        fit_text(img, (PAD + 76, y + len(lines) * 64 + 14), sub, 21, C["dim"],
                 bold=False, maxw=W - 2 * PAD - 160, minsize=16)


def draw_stats(img, C, spec, top):
    """大数字版式：一栏一个数，配一句"这是什么"和一句"代价"。
    数字必须能在正文里找到同一口径，不许为了好看凑数。"""
    cards = spec.get("cards", [])[:4]
    n = max(1, len(cards))
    gap = 28
    cw = (W - 2 * PAD - gap * (n - 1)) / n
    ch = H - top - 88
    for i, c in enumerate(cards):
        x = PAD + i * (cw + gap)
        col = tuple(c.get("color") or C["accent"])   # JSON 传进来是 list，转成 tuple
        card(img, (x, top, cw, ch), C)
        d = ImageDraw.Draw(img)
        d.rounded_rectangle([x * S, top * S, (x + cw) * S, (top + 8) * S],
                            radius=4 * S, fill=col + (255,))
        fit_text(img, (x + cw / 2, top + 86), c.get("big", ""), 54,
                 col, anchor="mm", maxw=cw - 40, minsize=30)
        fit_text(img, (x + 22, top + 138), c.get("title", ""), 23, C["ink"],
                 maxw=cw - 44, minsize=17)
        lines = wrap(c.get("body", ""), 19, cw - 44, bold=False)
        body_lines(img, lines, x + 22, top + 182, 19, C, lh=30, max_lines=5)


def draw_heatmap(img, C, spec, top):
    """N×M 格子热力图。三条从返工里换来的规矩：
    ① 0 格必须跟有值的格子长得不一样（红底 + "空"），否则读者以为"没数据"；
    ② 中间档的格子底色会逼近卡片色，所以正文一律用米白，只有满格用反色；
    ③ 整列同值时用绿框圈出来并说明原因，不圈的话读者会以为是 bug。"""
    rows, cols = spec.get("row_labels", []), spec.get("col_labels", [])
    vals = spec.get("values", [])
    if not rows or not cols or not vals:
        return
    d = ImageDraw.Draw(img)
    gx = PAD + 132
    gap = 12
    hh = 46
    gh = H - top - 96
    rh = max(40, (gh - hh - gap) / len(rows))
    cw = (W - gx - PAD - gap * (len(cols) - 1)) / len(cols)
    mx = max([v for r in vals for v in r] + [1])
    for j, lab in enumerate(cols):
        x = gx + j * (cw + gap)
        fit_text(img, (x + 10, top + hh / 2), lab, 20, C["dim"], bold=False,
                 maxw=cw - 16, minsize=13, anchor="lm")
    for i, rl in enumerate(rows):
        y = top + hh + gap + i * (rh + gap)
        fit_text(img, (PAD, y + rh / 2), rl, 22, C["ink"],
                 maxw=gx - PAD - 18, minsize=15, anchor="lm")
        for j in range(len(cols)):
            v = vals[i][j] if j < len(vals[i]) else 0
            x = gx + j * (cw + gap)
            if v == 0:
                fill = C.get("zero", (66, 28, 24))
            elif v >= mx:
                fill = C["accent"]
            else:                       # 按值深浅做有限渐变，最亮只到米白的 37%
                t = v / mx
                fill = tuple(int(C["bg"][k] + (C["ink"][k] - C["bg"][k])
                                 * (0.05 + 0.32 * t)) for k in range(3))
            d.rounded_rectangle([x * S, y * S, (x + cw) * S, (y + rh) * S],
                                radius=12 * S, fill=fill + (255,),
                                outline=C["line"] + (255,), width=S)
            if v == 0:
                text(img, (x + cw / 2, y + rh / 2 - 12), "空", 22,
                     C.get("red", (255, 84, 58)), anchor="mm")
                text(img, (x + cw / 2, y + rh / 2 + 14), "0 条候选", 15,
                     C["dim2"], bold=False, anchor="mm")
            else:
                fit_text(img, (x + cw / 2, y + rh / 2), str(v), 34,
                         C.get("badge_fg", C["bg"]) if v >= mx else C["ink"],
                         anchor="mm", maxw=cw - 18, minsize=20)
    hl = spec.get("col_hl")
    if isinstance(hl, int) and 0 <= hl < len(cols):
        x0 = gx + hl * (cw + gap)
        y0 = top + hh + gap
        y1 = top + hh + gap + len(rows) * (rh + gap) - gap
        d.rounded_rectangle([x0 * S, y0 * S, (x0 + cw) * S, y1 * S],
                            radius=14 * S, outline=C["accent"] + (255,),
                            width=3 * S)


DRAWERS = {"flow": draw_flow, "compare": draw_compare,
           "checklist": draw_checklist, "quote": draw_quote,
           "stats": draw_stats, "heatmap": draw_heatmap}

TOP_KEYS = {"type", "title", "subtitle", "eyebrow", "size", "cards", "footer",
            "row_labels", "col_labels", "values", "col_hl"}
CARD_KEYS = {"no", "title", "body", "big", "color"}
CARD_LIMITS = {"flow": (2, 4), "compare": (2, 3), "checklist": (1, 5),
               "stats": (1, 4)}


def _filled(v):
    return isinstance(v, str) and bool(v.strip())


def validate_spec(spec, t):
    """检查 spec 字段契约；返回错误列表（空列表 = 通过）。

    退出码 0 但出空图是生图脚本最危险的失败模式——Agent 只看退出码会以为成功。
    所以字段名拼错、必填为空、卡片数量越界、heatmap 形状对不上都在出图前拦下。"""
    if not isinstance(spec, dict):
        return ["spec 顶层必须是 JSON 对象"]
    errs = []
    unknown = sorted(set(spec) - TOP_KEYS)
    if unknown:
        errs.append("spec 有未知字段 %s（允许：%s）"
                    % (unknown, sorted(TOP_KEYS)))
    if not _filled(spec.get("title")):
        errs.append("spec 缺 title（图里的字必须来自原文，不能编造；quote 的引文也放 title）")
    for key in ("subtitle", "eyebrow", "footer"):
        if key in spec and not isinstance(spec[key], str):
            errs.append("%s 必须是字符串" % key)
    if "size" in spec:
        size = spec["size"]
        if not (isinstance(size, (list, tuple)) and len(size) == 2
                and all(isinstance(v, int) and not isinstance(v, bool)
                        and 400 <= v <= 2400 for v in size)):
            errs.append("size 必须是 [宽, 高] 两个 400–2400 的整数")
    if "cards" in spec and not isinstance(spec["cards"], list):
        errs.append("cards 必须是数组")
        return errs

    if t == "heatmap":
        rows, cols, vals = (spec.get("row_labels"), spec.get("col_labels"),
                            spec.get("values"))
        if not (isinstance(rows, list) and rows
                and all(_filled(x) for x in rows)):
            errs.append("heatmap 的 row_labels 必须是非空字符串数组")
        if not (isinstance(cols, list) and cols
                and all(_filled(x) for x in cols)):
            errs.append("heatmap 的 col_labels 必须是非空字符串数组")
        if not isinstance(vals, list) or not vals:
            errs.append("heatmap 的 values 必须是非空二维数组")
        else:
            if isinstance(rows, list) and rows and len(vals) != len(rows):
                errs.append("values 有 %d 行，与 row_labels 的 %d 个不一致"
                            % (len(vals), len(rows)))
            for i, row in enumerate(vals, 1):
                if not isinstance(row, list):
                    errs.append("values 第 %d 行必须是数组" % i)
                    continue
                if isinstance(cols, list) and cols and len(row) != len(cols):
                    errs.append("values 第 %d 行有 %d 列，与 col_labels 的 %d 个不一致"
                                % (i, len(row), len(cols)))
                bad = [v for v in row
                       if not isinstance(v, (int, float)) or isinstance(v, bool)]
                if bad:
                    errs.append("values 第 %d 行含非数字：%r" % (i, bad[:3]))
        hl = spec.get("col_hl")
        if hl is not None and not (isinstance(hl, int) and not isinstance(hl, bool)
                                   and isinstance(cols, list)
                                   and 0 <= hl < len(cols)):
            errs.append("col_hl 必须是 0 到列数-1 的整数")
        return errs

    if t in CARD_LIMITS:
        cards = spec.get("cards")
        lo, hi = CARD_LIMITS[t]
        if not isinstance(cards, list) or not cards:
            errs.append("%s 版式需要 %d–%d 张 cards，当前没有 cards" % (t, lo, hi))
            return errs
        if not (lo <= len(cards) <= hi):
            errs.append("%s 版式需要 %d–%d 张 cards，当前 %d 张（超出会被截掉）"
                        % (t, lo, hi, len(cards)))
        for i, c in enumerate(cards, 1):
            if not isinstance(c, dict):
                errs.append("cards 第 %d 项必须是对象" % i)
                continue
            extra = sorted(set(c) - CARD_KEYS)
            if extra:
                errs.append("cards 第 %d 项有未知字段 %s（允许：%s）"
                            % (i, extra, sorted(CARD_KEYS)))
            for k in ("no", "title", "body", "big"):
                if k in c and not isinstance(c[k], str):
                    errs.append("cards 第 %d 项的 %s 必须是字符串" % (i, k))
            if t == "stats":
                if not _filled(c.get("big")):
                    errs.append("stats 第 %d 项缺 big（大数字）" % i)
                if not (_filled(c.get("title")) or _filled(c.get("body"))):
                    errs.append("stats 第 %d 项至少要有 title 或 body" % i)
                if "color" in c:
                    col = c["color"]
                    if not (isinstance(col, (list, tuple)) and len(col) == 3
                            and all(isinstance(x, int) and not isinstance(x, bool)
                                    and 0 <= x <= 255 for x in col)):
                        errs.append("stats 第 %d 项 color 必须是 [R, G, B] 三个 0–255 整数" % i)
            elif not (_filled(c.get("title")) or _filled(c.get("body"))):
                errs.append("cards 第 %d 项没有可显示的文字（至少要有 title 或 body）" % i)
    return errs


def save(img, out):
    out = Path(out).expanduser().resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    flat = img.convert("RGB").resize((W, H), Image.LANCZOS)
    if out.suffix.lower() == ".png":
        flat.save(out, format="PNG", optimize=True)
    else:
        flat.save(out, format="JPEG", quality=92, optimize=True, subsampling=0)
    return out


def main():
    ap = argparse.ArgumentParser(description="晚枫写作搭子 · 代码生图（多风格）")
    ap.add_argument("--spec", required=True, help="内容 spec.json（文字来自文章原文）")
    ap.add_argument("--out", help="输出图片路径，建议放本文 素材/ 目录")
    # 默认风格口径（2026-12-13 用户确认）：
    #   AI 工具 / 产品测评类文章不指定风格 → mograph（冷深墨 + 品牌绿，与视频/封面同源）；
    #   纯观点、生活向文章才切 warm；晒数据晒对比的段落用 editorial。
    #   脚本拿不到文章类型，这条只能在调用侧按类型传 --style；这里锁定默认值兜底。
    ap.add_argument("--style", choices=list(STYLES), default="mograph",
                    help="风格：mograph 剪视频（晚枫，默认）冷深墨品牌绿 / "
                         "warm 暖白橙 / ink 极简 / note 便签 / "
                         "editorial 深色杂志感（墨底柠檬绿，晒数据晒池子用）")
    a = ap.parse_args()
    global _FAM, W, H
    _FAM = "editorial" if a.style == "editorial" else "system"

    spec_path = Path(a.spec).expanduser().resolve()
    if not spec_path.is_file():
        print(json.dumps({"error": "spec 文件不存在: %s" % spec_path},
                         ensure_ascii=False))
        return 1
    try:
        spec = json.loads(spec_path.read_text(encoding="utf-8"))
    except Exception as e:
        print(json.dumps({"error": "spec 不是合法 JSON: %s" % e}, ensure_ascii=False))
        return 1
    if not isinstance(spec, dict):
        print(json.dumps({"error": "spec 顶层必须是 JSON 对象"},
                         ensure_ascii=False))
        return 1
    t = spec.get("type", "flow")
    if t not in DRAWERS:
        print(json.dumps({"error": "type 必须是 %s" % list(DRAWERS)},
                         ensure_ascii=False))
        return 1
    errs = validate_spec(spec, t)
    if errs:
        print(json.dumps({"error": "spec 校验失败：" + "；".join(errs),
                          "errors": errs}, ensure_ascii=False))
        return 1
    size = spec.get("size")
    if isinstance(size, (list, tuple)) and len(size) == 2 and \
            all(isinstance(v, int) and 400 <= v <= 2400 for v in size):
        W, H = size[0], size[1]

    out = Path(a.out).expanduser().resolve() if a.out else (
        Path.cwd() / "素材" /
        ("%s-illustration-%s.jpg" % (datetime.now().strftime("%y%m%d"), t)))
    C = STYLES[a.style]
    img = make_background(C)
    top = header(img, C, spec, skip_text=(t == "quote"))
    DRAWERS[t](img, C, spec, min(top, 250))
    footer(img, C, spec)
    saved = save(img, out)

    print(json.dumps({
        "path": str(saved),
        "style": a.style,
        "type": t,
        "size": [W, H],
        "bytes": saved.stat().st_size,
        "cards": len(spec.get("cards", [])),
        "textFromSpec": True,
        "note": "生成后必须逐张打开目检：文字不溢出、脚注未被压住、一张图只讲一件事",
    }, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
