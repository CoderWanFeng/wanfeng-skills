#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""晚枫写作搭子 · 按文章段落生成信息插图（Pillow 代码生图，不调生图模型）。

这是**默认配图方式**：不调用任何生图模型、不联网、不花钱。图里的每一个字
都由调用方（Agent 读文章后）写进 spec，脚本只负责排版绘制，不编造、不改写
内容。四种风格可选，不选就是 warm 默认风格。

用法：
  python3 illustrate.py --spec spec.json --out <文章目录>/素材/261201-xxx.jpg
  python3 illustrate.py --spec spec.json --out ... --style ink
  python3 illustrate.py --spec spec.json --out ... --style mograph

spec.json（文字必须来自文章原文，脚本不生成内容）：
{
  "type": "flow" | "compare" | "checklist" | "quote",
  "title": "晚枫数字人的三步用法",
  "subtitle": "给素材 → 给台词 → 等出片",
  "eyebrow": "三步用法",                     // 可选
  "cards": [
    {"no": "1", "title": "丢素材", "body": "一段视频或一张照片"},
    {"no": "2", "title": "给台词", "body": "想让他说的话"},
    {"no": "3", "title": "等出片", "body": "4 到 10 秒的短片"}
  ],
  "footer": "· 晚枫自制插图"                  // 可选
}

风格：
  warm      默认，暖白底 + 橙红强调，与既有 warm_illustration.py 一致
  ink       纯白底 + 墨黑 + 细线，极简克制
  note      浅黄便签底 + 深棕字，轻松随性
  mograph   「剪视频（晚枫）」：与 mograph-pro 自动剪视频同一套设计令牌
            （冷深墨渐变 #0A0E13→#101720 + 6% 网格 + 左上品牌绿晕光、
              白字 #F3F6F8、品牌绿 #00D693 卡片刻度条、琥珀 #FFC24B 利益点、
              亮青 #9BF0D4 描边强调）。与排版主题 --theme mograph 成套使用。

产出 1200×640（2 倍超采样后 LANCZOS 缩回）。依赖 Pillow；缺依赖会明确报错，
请用带 Pillow 的解释器运行（例如项目 venv）。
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
}

_FONT_CANDIDATES = [
    os.environ.get("WARM_ILLUS_FONT", ""),
    "/System/Library/Fonts/Hiragino Sans GB.ttc",
    "/System/Library/Fonts/PingFang.ttc",
    "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
    "C:/Windows/Fonts/msyh.ttc",
]
_fc, _font_path = {}, None


def _find_font():
    global _font_path
    if _font_path:
        return _font_path
    for p in _FONT_CANDIDATES:
        if p and os.path.exists(p):
            _font_path = p
            return p
    raise FileNotFoundError("找不到中文字体，请设置 WARM_ILLUS_FONT=/path/to/font.ttc")


def font(size, bold=True):
    key = (size, bold)
    if key not in _fc:
        fp = _find_font()
        try:
            _fc[key] = ImageFont.truetype(fp, int(size * S), index=2 if bold else 0)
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


def make_background(C):
    """mograph：竖向渐变 + 6% 网格 + 左上品牌绿晕光（§4.1 bg_layer）。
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
    if C.get("glow"):
        layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
        ImageDraw.Draw(layer).ellipse(
            [(-170 * S, -220 * S), (400 * S, 300 * S)], fill=C["accent"] + (40,))
        img = Image.alpha_composite(img, layer.filter(ImageFilter.GaussianBlur(110 * S)))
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


DRAWERS = {"flow": draw_flow, "compare": draw_compare,
           "checklist": draw_checklist, "quote": draw_quote}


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
    ap.add_argument("--style", choices=list(STYLES), default="warm",
                    help="风格：warm 默认 / ink 极简 / note 便签 / "
                         "mograph 剪视频（晚枫）冷深墨品牌绿")
    a = ap.parse_args()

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
    t = spec.get("type", "flow")
    if t not in DRAWERS:
        print(json.dumps({"error": "type 必须是 %s" % list(DRAWERS)},
                         ensure_ascii=False))
        return 1
    if not spec.get("title") and t != "quote":
        print(json.dumps({"error": "spec 缺 title（图里的字必须来自原文，不能编造）"},
                         ensure_ascii=False))
        return 1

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
