#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""晚枫写作搭子 · 文章主封面生成器（2350×1000，2.35:1 深墨绿科技风）。

把「深墨渐变底 + 品牌绿晕光 + 点阵 + 文字槽位 + 真实截图白卡 + 玻璃胶囊」
这套公众号主封面做法固化成可复用脚本：读一份 spec.json，2 倍超采样 Pillow 直绘，
LANCZOS 缩回 2350×1000，不联网、不调生图模型。图里每个字都来自 spec，脚本不编造。

用法：
  python3 scripts/cover_maker.py --spec cover.json --out 素材/261218-xxx-cover.jpg
  python3 scripts/cover_maker.py --spec cover.json --out 成品/x-cover.jpg \
      --archive 封面制作-261218-xxx/成品/x-cover.jpg

spec.json 顶层字段（只认这些键，拼错 / 留空 / 越界会报错 exit 1）：
  header        str   顶部品牌行文字（可选）
  logo          str   官方白字 logo 路径（PNG；给了才画 logo + 竖线，否则只画品牌绿小竖条）
  title_lines   list  1–2 行大标题，每行 {"segments":[{"text":"…","accent":false}],
                      "size":84,"y":300,"gap":0}；accent=true 用品牌绿；
                      默认第 1 行 size 84 / 基线 y=300，第 2 行 size 122 / 基线 y=456
  subtitle      str   副标题（可选，REG 31，顶部 y=526，带模糊暗影）
  quote         str   文章原话（可选，宋体 34，左侧琥珀竖条）
  quote_by      str   原话出处（可选，如「—— 晚枫原话」）
  chips         list  1–4 个信息标签（可选，y=748 自动排开）
  signature     dict  {"name":"…","slogan":"…"}；缺省画「程序员晚枫 / 科技不高冷，AI很好用。」
  cards         list  0–3 张真实截图卡片：
                      {"image":"…","width":520,"cx":1620,"cy":720,"angle":2.0,"pad":14,"radius":16,"shadow":175}
                      image / cx / cy 必填，其余可省；angle 为旋转角（度）
  pills         list  0–3 枚玻璃胶囊：{"text":"…","highlight":"…","x":1340,"y":478}（x,y 为左上角）
  size          list  [宽, 高]，默认 [2350, 1000]（改大小时版式坐标不自动缩放，会给出 warning）

配图路径（logo / cards[].image）相对 spec.json 所在目录解析，找不到再按当前目录试。
退出码：0 成功（stdout 一份 JSON）；1 校验 / 依赖错误（stdout 一份 JSON，含 error / errors）。
运行后必须打开成品目检，见 references/cover-workflow.md「生成后自检」。
"""
import argparse
import json
import os
import sys
from pathlib import Path

S = 2
BASE_W, BASE_H = 2350, 1000

CREAM = (245, 241, 232)
GREEN = (0, 214, 147)
GREEN_LT = (92, 240, 190)
AMBER = (240, 160, 86)
SOFT = (232, 234, 224)
LABEL = (236, 232, 220)
DIM = (190, 194, 184)
MUTE = (160, 160, 150)
QUOTE = (232, 224, 208)

Image = ImageDraw = ImageFilter = ImageFont = None  # main() 里延迟导入，--help 不依赖 Pillow

_FONT_CANDIDATES = {
    "bold": [
        os.environ.get("COVER_FONT_BOLD", ""),
        os.path.expanduser("~/Library/Fonts/TencentSans-W7.ttf"),
        "/System/Library/Fonts/Hiragino Sans GB.ttc",
        "/System/Library/Fonts/PingFang.ttc",
        "/System/Library/Fonts/STHeiti Medium.ttc",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
        "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
        "C:/Windows/Fonts/msyhbd.ttc",
        "C:/Windows/Fonts/msyh.ttc",
    ],
    "reg": [
        os.environ.get("COVER_FONT_REG", ""),
        os.path.expanduser("~/Library/Fonts/TencentSans-W3.ttf"),
        "/System/Library/Fonts/Hiragino Sans GB.ttc",
        "/System/Library/Fonts/PingFang.ttc",
        "/System/Library/Fonts/STHeiti Light.ttc",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
        "C:/Windows/Fonts/msyh.ttc",
    ],
    "serif": [
        os.environ.get("COVER_FONT_SERIF", ""),
        "/System/Library/Fonts/Supplemental/Songti.ttc",
        "/usr/share/fonts/opentype/noto/NotoSerifCJK-Regular.ttc",
        "C:/Windows/Fonts/simsun.ttc",
    ],
}
_font_path_cache = {}
_font_cache = {}

TOP_KEYS = {"header", "logo", "title_lines", "subtitle", "quote", "quote_by",
            "chips", "signature", "cards", "pills", "size"}
LINE_KEYS = {"segments", "size", "y", "gap"}
SEG_KEYS = {"text", "accent"}
CARD_KEYS = {"image", "width", "cx", "cy", "angle", "pad", "radius", "shadow"}
PILL_KEYS = {"text", "highlight", "x", "y"}
SIGN_KEYS = {"name", "slogan"}


def s(v):
    return int(round(v * S))


def _load_pil():
    global Image, ImageDraw, ImageFilter, ImageFont
    from PIL import Image as _Image
    from PIL import ImageDraw as _ImageDraw
    from PIL import ImageFilter as _ImageFilter
    from PIL import ImageFont as _ImageFont
    Image, ImageDraw, ImageFilter, ImageFont = _Image, _ImageDraw, _ImageFilter, _ImageFont


def _find_font(kind):
    if kind not in _font_path_cache:
        p = next((x for x in _FONT_CANDIDATES[kind] if x and os.path.exists(x)), "")
        if not p and kind == "serif":
            p = _find_font("reg")
        if not p:
            raise FileNotFoundError(
                "找不到中文字体（%s），请设置环境变量 COVER_FONT_BOLD / "
                "COVER_FONT_REG / COVER_FONT_SERIF 指向字体文件" % kind)
        _font_path_cache[kind] = p
    return _font_path_cache[kind]


def _font(kind, size):
    key = (kind, int(round(size * S)))
    if key not in _font_cache:
        fp = _find_font(kind)
        idx = 0
        if kind == "serif" and fp.endswith(".ttc"):
            idx = 1
        elif kind == "bold" and fp.endswith("Hiragino Sans GB.ttc"):
            idx = 1
        try:
            _font_cache[key] = ImageFont.truetype(fp, key[1], index=idx)
        except Exception:
            _font_cache[key] = ImageFont.truetype(fp, key[1])
    return _font_cache[key]


def _text_w(txt, kind, size):
    return _font(kind, size).getlength(txt) / S


def _resolve_asset(p, base_dir):
    p = Path(str(p)).expanduser()
    cands = [p] if p.is_absolute() else [base_dir / p, Path.cwd() / p]
    for c in cands:
        if c.is_file():
            return c.resolve()
    return None


def _rounded_mask(w, h, r):
    m = Image.new("L", (w, h), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, w - 1, h - 1), radius=r, fill=255)
    return m


def build_background(w, h):
    w2, h2 = w * S, h * S
    try:
        import numpy as np
    except ImportError:
        np = None
    if np is not None:
        yy = np.linspace(0.0, 1.0, h2, dtype=np.float32)[:, None]
        xx = np.linspace(0.0, 1.0, w2, dtype=np.float32)[None, :]
        base = np.zeros((h2, w2, 3), dtype=np.float32)
        base[:, :, 0] = 6 + 6 * yy
        base[:, :, 1] = 10 + 10 * yy
        base[:, :, 2] = 14 + 8 * yy

        def glow(cx, cy, rx, ry, color, strength):
            d = ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2
            a = np.clip(1.0 - d, 0.0, 1.0) ** 2 * strength
            return a[:, :, None] * np.array(color, dtype=np.float32)[None, None, :]

        base += glow(0.16, 0.66, 0.42, 0.62, (0, 190, 132), 0.40)
        base += glow(0.82, 0.42, 0.36, 0.55, (0, 120, 112), 0.32)
        base += glow(0.95, 0.06, 0.30, 0.35, (60, 90, 110), 0.24)
        rng = np.random.default_rng(23)
        base += rng.normal(0.0, 1.6, base.shape[:2])[:, :, None]
        img = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8), "RGB").convert("RGBA")
    else:
        grad = Image.linear_gradient("L").resize((w2, h2))
        dark = Image.new("RGB", (w2, h2), (6, 10, 14))
        light = Image.new("RGB", (w2, h2), (12, 20, 22))
        img = Image.composite(light, dark, grad).convert("RGBA")

    dots = Image.new("RGBA", (w2, h2), (0, 0, 0, 0))
    dd = ImageDraw.Draw(dots)
    step, r = 40, 1.3
    for gy in range(0, h, step):
        for gx in range(0, w, step):
            dd.ellipse((s(gx - r), s(gy - r), s(gx + r), s(gy + r)),
                       fill=(255, 255, 255, 11))
    return Image.alpha_composite(img, dots)


def build_logo(path, h=90):
    im = Image.open(path).convert("RGBA")
    bbox = im.getbbox()
    if bbox:
        im = im.crop(bbox)
    w = int(round(h * im.width / im.height))
    return im.resize((s(w), s(h)), Image.LANCZOS)


def build_card(path, width, angle=0.0, pad=14, radius=16, shadow_alpha=175):
    """白底圆角卡片包住真实截图，带投影后可旋转；返回 RGBA 图层。"""
    shot = Image.open(path).convert("RGBA")
    bg = Image.new("RGBA", shot.size, (255, 255, 255, 255))
    shot = Image.alpha_composite(bg, shot)
    h = int(round(width * shot.height / shot.width))
    shot = shot.resize((s(width), s(h)), Image.LANCZOS)

    cw, ch = width + pad * 2, h + pad * 2
    margin = 40
    canvas = Image.new("RGBA", (s(cw + margin * 2), s(ch + margin * 2)), (0, 0, 0, 0))
    shadow = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    ImageDraw.Draw(shadow).rounded_rectangle(
        (s(margin), s(margin + 16), s(margin + cw), s(margin + ch + 16)),
        radius=s(radius + 10), fill=(0, 0, 0, shadow_alpha))
    shadow = shadow.filter(ImageFilter.GaussianBlur(s(20)))
    canvas = Image.alpha_composite(canvas, shadow)

    cd = ImageDraw.Draw(canvas)
    cd.rounded_rectangle((s(margin), s(margin), s(margin + cw), s(margin + ch)),
                         radius=s(radius + 10), fill=(251, 250, 247, 255))

    shot_rgba = shot.convert("RGBA")
    shot_rgba.putalpha(_rounded_mask(s(width), s(h), s(radius)))
    canvas.alpha_composite(shot_rgba, (s(margin + pad), s(margin + pad)))
    if angle:
        canvas = canvas.rotate(angle, resample=Image.BICUBIC, expand=True)
    return canvas


def make_pill(text, highlight=None):
    """深色玻璃胶囊：绿点 + 白字（+ 亮绿强调字）。返回 RGBA 图层。"""
    f_a = _font("bold", 25)
    f_b = _font("bold", 27) if highlight else None
    probe = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    w = 34 + probe.textlength(text, font=f_a) / S
    if highlight:
        w += 12 + probe.textlength(highlight, font=f_b) / S
    w += 34
    h = 52
    layer = Image.new("RGBA", (s(w), s(h)), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.rounded_rectangle((0, 0, s(w) - 1, s(h) - 1), radius=s(h / 2),
                        fill=(10, 17, 22, 232),
                        outline=(255, 255, 255, 44), width=s(1.3))
    cy = h / 2
    d.ellipse((s(20), s(cy - 6), s(32), s(cy + 6)), fill=GREEN)
    tx = 44
    d.text((s(tx), s(cy)), text, font=f_a, fill=(232, 236, 230), anchor="lm")
    tx += d.textlength(text, font=f_a) / S
    if highlight:
        d.text((s(tx + 12), s(cy)), highlight, font=f_b, fill=GREEN_LT, anchor="lm")
    return layer


def _is_num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def _is_int(v):
    return isinstance(v, int) and not isinstance(v, bool)


def validate_spec(spec, base_dir):
    errs = []
    extra = sorted(set(spec) - TOP_KEYS)
    if extra:
        errs.append("顶层有未知字段 %s（允许：%s）" % (extra, sorted(TOP_KEYS)))

    for k in ("header", "subtitle", "quote", "quote_by"):
        if k in spec and not isinstance(spec[k], str):
            errs.append("%s 必须是字符串" % k)

    if "logo" in spec and spec["logo"] is not None:
        if not isinstance(spec["logo"], str) or not spec["logo"].strip():
            errs.append("logo 必须是图片路径字符串")
        elif _resolve_asset(spec["logo"], base_dir) is None:
            errs.append("logo 文件不存在：%s" % spec["logo"])

    lines = spec.get("title_lines")
    if not isinstance(lines, list) or not lines:
        errs.append("title_lines 必填：1–2 行大标题")
    elif len(lines) > 2:
        errs.append("title_lines 最多 2 行（当前 %d 行；三行以上请拆图或自定义脚本）" % len(lines))
    else:
        for i, ln in enumerate(lines, 1):
            if not isinstance(ln, dict):
                errs.append("title_lines 第 %d 行必须是对象" % i)
                continue
            ex = sorted(set(ln) - LINE_KEYS)
            if ex:
                errs.append("title_lines 第 %d 行有未知字段 %s（允许：%s）"
                            % (i, ex, sorted(LINE_KEYS)))
            segs = ln.get("segments")
            if not isinstance(segs, list) or not segs:
                errs.append("title_lines 第 %d 行缺 segments（至少 1 段）" % i)
            else:
                for j, sg in enumerate(segs, 1):
                    if not isinstance(sg, dict):
                        errs.append("title_lines 第 %d 行第 %d 段必须是对象" % (i, j))
                        continue
                    ex = sorted(set(sg) - SEG_KEYS)
                    if ex:
                        errs.append("title_lines 第 %d 行第 %d 段有未知字段 %s（允许：%s）"
                                    % (i, j, ex, sorted(SEG_KEYS)))
                    if not isinstance(sg.get("text"), str) or not sg.get("text", "").strip():
                        errs.append("title_lines 第 %d 行第 %d 段 text 必须是非空字符串" % (i, j))
                    if "accent" in sg and not isinstance(sg["accent"], bool):
                        errs.append("title_lines 第 %d 行第 %d 段 accent 必须是 true/false" % (i, j))
            if "size" in ln and not (_is_int(ln["size"]) and 32 <= ln["size"] <= 220):
                errs.append("title_lines 第 %d 行 size 必须是 32–220 的整数" % i)
            if "y" in ln and not (_is_num(ln["y"]) and 100 <= ln["y"] <= 900):
                errs.append("title_lines 第 %d 行 y 必须是 100–900 的基线数字" % i)
            if "gap" in ln and not (_is_int(ln["gap"]) and 0 <= ln["gap"] <= 120):
                errs.append("title_lines 第 %d 行 gap 必须是 0–120 的整数" % i)

    chips = spec.get("chips")
    if chips is not None:
        if not isinstance(chips, list) or not (1 <= len(chips) <= 4):
            errs.append("chips 必须是 1–4 个字符串的数组")
        else:
            for i, c in enumerate(chips, 1):
                if not isinstance(c, str) or not c.strip():
                    errs.append("chips 第 %d 项必须是非空字符串" % i)

    sig = spec.get("signature")
    if sig is not None:
        if not isinstance(sig, dict):
            errs.append("signature 必须是对象 {\"name\":\"…\",\"slogan\":\"…\"}")
        else:
            ex = sorted(set(sig) - SIGN_KEYS)
            if ex:
                errs.append("signature 有未知字段 %s（允许：%s）" % (ex, sorted(SIGN_KEYS)))
            for k in ("name", "slogan"):
                if k in sig and not isinstance(sig[k], str):
                    errs.append("signature.%s 必须是字符串" % k)

    cards = spec.get("cards")
    if cards is not None:
        if not isinstance(cards, list) or len(cards) > 3:
            errs.append("cards 必须是 0–3 张截图卡片的数组")
        else:
            for i, c in enumerate(cards, 1):
                if not isinstance(c, dict):
                    errs.append("cards 第 %d 项必须是对象" % i)
                    continue
                ex = sorted(set(c) - CARD_KEYS)
                if ex:
                    errs.append("cards 第 %d 项有未知字段 %s（允许：%s）"
                                % (i, ex, sorted(CARD_KEYS)))
                img = c.get("image")
                if not isinstance(img, str) or not img.strip():
                    errs.append("cards 第 %d 项缺 image（截图路径）" % i)
                elif _resolve_asset(img, base_dir) is None:
                    errs.append("cards 第 %d 项截图文件不存在：%s" % (i, img))
                for k in ("cx", "cy"):
                    if not (_is_num(c.get(k)) and 0 <= c.get(k) <= 4000):
                        errs.append("cards 第 %d 项 %s 必填且为数字" % (i, k))
                if "width" in c and not (_is_int(c["width"]) and 120 <= c["width"] <= 1800):
                    errs.append("cards 第 %d 项 width 必须是 120–1800 的整数" % i)
                if "angle" in c and not (_is_num(c["angle"]) and -20 <= c["angle"] <= 20):
                    errs.append("cards 第 %d 项 angle 必须在 -20 到 20 度之间" % i)
                if "pad" in c and not (_is_int(c["pad"]) and 0 <= c["pad"] <= 60):
                    errs.append("cards 第 %d 项 pad 必须是 0–60 的整数" % i)
                if "radius" in c and not (_is_int(c["radius"]) and 0 <= c["radius"] <= 60):
                    errs.append("cards 第 %d 项 radius 必须是 0–60 的整数" % i)
                if "shadow" in c and not (_is_int(c["shadow"]) and 0 <= c["shadow"] <= 255):
                    errs.append("cards 第 %d 项 shadow 必须是 0–255 的整数" % i)

    pills = spec.get("pills")
    if pills is not None:
        if not isinstance(pills, list) or len(pills) > 3:
            errs.append("pills 必须是 0–3 枚胶囊说明的数组")
        else:
            for i, p in enumerate(pills, 1):
                if not isinstance(p, dict):
                    errs.append("pills 第 %d 项必须是对象" % i)
                    continue
                ex = sorted(set(p) - PILL_KEYS)
                if ex:
                    errs.append("pills 第 %d 项有未知字段 %s（允许：%s）"
                                % (i, ex, sorted(PILL_KEYS)))
                if not isinstance(p.get("text"), str) or not p.get("text", "").strip():
                    errs.append("pills 第 %d 项 text 必须是非空字符串" % i)
                if "highlight" in p and (not isinstance(p["highlight"], str) or not p["highlight"].strip()):
                    errs.append("pills 第 %d 项 highlight 必须是非空字符串" % i)
                for k in ("x", "y"):
                    if not (_is_num(p.get(k)) and 0 <= p.get(k) <= 4000):
                        errs.append("pills 第 %d 项 %s 必填且为数字" % (i, k))

    size = spec.get("size")
    if size is not None:
        if not (isinstance(size, (list, tuple)) and len(size) == 2
                and all(_is_int(v) and 600 <= v <= 3000 for v in size)):
            errs.append("size 必须是 [宽, 高] 两个 600–3000 的整数（默认 [2350, 1000]）")
    return errs


def render(spec, base_dir):
    """按 spec 渲染，返回 (RGB Image, warnings, title_widths)。"""
    size = spec.get("size") or [BASE_W, BASE_H]
    W, H = int(size[0]), int(size[1])
    warnings = []
    if (W, H) != (BASE_W, BASE_H):
        warnings.append("size 不是 2350×1000：版式坐标按 2350×1000 基准写死，不会自动缩放")

    img = build_background(W, H)
    d = ImageDraw.Draw(img)

    # 顶部品牌行：官方白字 logo + 竖线 + 栏目名；没有 logo 就画品牌绿小竖条
    header = (spec.get("header") or "").strip()
    logo_path = _resolve_asset(spec["logo"], base_dir) if spec.get("logo") else None
    if logo_path is not None:
        logo = build_logo(logo_path, 90)
        lx, ly = 100, 50
        img.alpha_composite(logo, (s(lx), s(ly)))
        nx = lx + logo.width / S + 30
        line = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0))
        ImageDraw.Draw(line).line([(s(nx), s(ly + 10)), (s(nx), s(ly + 80))],
                                  fill=(255, 255, 255, 80), width=s(1.8))
        img = Image.alpha_composite(img, line)
        d = ImageDraw.Draw(img)
        if header:
            d.text((s(nx + 28), s(ly + 45)), header, font=_font("bold", 36),
                   fill=LABEL, anchor="lm")
    elif header:
        d.rounded_rectangle((s(100), s(68), s(112), s(110)), radius=s(6), fill=GREEN)
        d.text((s(134), s(90)), header, font=_font("bold", 38), fill=LABEL, anchor="lm")

    # 两行大标题（anchor="ls" = 左基线）
    title_widths = []
    defaults = [(84, 300), (122, 456)]
    for i, ln in enumerate(spec.get("title_lines") or []):
        size_i = ln.get("size", defaults[i][0]) if i < len(defaults) else 84
        y_i = ln.get("y", defaults[i][1]) if i < len(defaults) else 300
        f = _font("bold", size_i)
        x = 100.0
        for j, sg in enumerate(ln.get("segments") or []):
            if j > 0:
                x += ln.get("gap", 0)
            col = GREEN if sg.get("accent") else CREAM
            d.text((s(x), s(y_i)), sg["text"], font=f, fill=col, anchor="ls")
            x += d.textlength(sg["text"], font=f) / S
        title_widths.append(round(x - 100, 1))
        if x > 1340:
            warnings.append("标题第 %d 行右缘 x=%.0f 超过 1340，可能压到右侧截图卡片；"
                            "减小字号或缩窄截图" % (i + 1, x))

    # 副标题（柔和暗影 + 常规字重，默认 anchor 顶部左对齐）
    subtitle = (spec.get("subtitle") or "").strip()
    if subtitle:
        sh = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0))
        ImageDraw.Draw(sh).text((s(104), s(526)), subtitle, font=_font("reg", 31),
                                fill=(0, 0, 0, 190))
        sh = sh.filter(ImageFilter.GaussianBlur(s(5)))
        img = Image.alpha_composite(img, sh)
        d = ImageDraw.Draw(img)
        d.text((s(104), s(526)), subtitle, font=_font("reg", 31), fill=SOFT)
        if 104 + _text_w(subtitle, "reg", 31) > 1340:
            warnings.append("副标题右缘超过 1340，可能压到右侧截图卡片；缩短文案或缩窄截图")

    # 细分隔线（半透明，单独 RGBA 图层）
    rule = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0))
    ImageDraw.Draw(rule).line([(s(104), s(590)), (s(980), s(590))],
                              fill=(255, 255, 255, 52), width=s(1.5))
    img = Image.alpha_composite(img, rule)
    d = ImageDraw.Draw(img)

    # 文章原话：琥珀竖条 + 宋体 + 出处
    quote = (spec.get("quote") or "").strip()
    if quote:
        d.rectangle((s(104), s(624), s(108), s(670)), fill=AMBER)
        d.text((s(128), s(628)), quote, font=_font("serif", 34), fill=QUOTE)
        quote_by = (spec.get("quote_by") or "").strip()
        if quote_by:
            d.text((s(130), s(688)), quote_by, font=_font("reg", 21), fill=MUTE)
        if 128 + _text_w(quote, "serif", 34) > 1340:
            warnings.append("引用文字右缘超过 1340，可能压到右侧截图卡片；缩短原话或缩窄截图")

    # 信息 chips
    chips = spec.get("chips") or []
    cx, cy = 104.0, 748
    for t in chips:
        f = _font("bold", 24)
        tw = d.textlength(t, font=f) / S + 52
        box = Image.new("RGBA", (s(tw), s(46)), (0, 0, 0, 0))
        bd = ImageDraw.Draw(box)
        bd.rounded_rectangle((0, 0, s(tw) - 1, s(46) - 1), radius=s(10),
                             fill=(0, 214, 147, 28),
                             outline=(0, 214, 147, 110), width=s(1.3))
        img.alpha_composite(box, (s(cx), s(cy)))
        d = ImageDraw.Draw(img)
        d.text((s(cx + 26), s(cy + 23)), t, font=f, fill=GREEN_LT, anchor="lm")
        cx += tw + 22
    if chips and cx - 22 > 1340:
        warnings.append("chips 右缘 x=%.0f 超过 1340，可能压到右侧截图卡片；删掉一个或缩短文案" % (cx - 22))

    # 署名
    sig = spec.get("signature")
    if sig is None:
        sig = {"name": "程序员晚枫", "slogan": "科技不高冷，AI很好用。"}
    name = (sig.get("name") or "").strip()
    slogan = (sig.get("slogan") or "").strip()
    if name:
        f_name = _font("bold", 30)
        d.text((s(104), s(932)), name, font=f_name, fill=CREAM, anchor="ls")
        if slogan:
            d.text((s(104 + d.textlength(name, font=f_name) / S + 22), s(932)),
                   slogan, font=_font("reg", 24), fill=DIM, anchor="ls")
    elif slogan:
        d.text((s(104), s(932)), slogan, font=_font("reg", 24), fill=DIM, anchor="ls")

    # 右侧真实截图卡片（白底圆角 + 投影 + 可旋转）
    for c in spec.get("cards") or []:
        p = _resolve_asset(c["image"], base_dir)
        layer = build_card(p, c.get("width", 520), c.get("angle", 0.0),
                           c.get("pad", 14), c.get("radius", 16),
                           c.get("shadow", 175))
        img.alpha_composite(layer, (s(c["cx"] - layer.width / S / 2),
                                    s(c["cy"] - layer.height / S / 2)))

    # 玻璃胶囊（最上层）
    for p in spec.get("pills") or []:
        layer = make_pill(p["text"], p.get("highlight"))
        img.alpha_composite(layer, (s(p["x"]), s(p["y"])))

    return img.convert("RGB").resize((W, H), Image.LANCZOS), warnings, title_widths


def main(argv=None):
    ap = argparse.ArgumentParser(
        description="晚枫写作搭子 · 文章主封面生成（2350×1000，深墨绿科技风）")
    ap.add_argument("--spec", required=True, help="封面 spec.json 路径（文字来自文章）")
    ap.add_argument("--out", required=True,
                    help="输出封面 JPG 路径（建议 素材/<YYMMDD>-<主题>-cover.jpg）")
    ap.add_argument("--archive", help="可选：归档副本路径（quality=93）")
    a = ap.parse_args(argv)

    try:
        _load_pil()
    except ImportError:
        print(json.dumps({"error": "缺少 Pillow。请改用带 Pillow 的解释器运行"
                                   "（或先执行：pip3 install pillow）"},
                         ensure_ascii=False))
        return 1

    spec_path = Path(a.spec).expanduser().resolve()
    if not spec_path.is_file():
        print(json.dumps({"error": "spec 文件不存在: %s" % spec_path}, ensure_ascii=False))
        return 1
    try:
        spec = json.loads(spec_path.read_text(encoding="utf-8"))
    except Exception as e:
        print(json.dumps({"error": "spec 不是合法 JSON: %s" % e}, ensure_ascii=False))
        return 1
    if not isinstance(spec, dict):
        print(json.dumps({"error": "spec 顶层必须是 JSON 对象"}, ensure_ascii=False))
        return 1

    base_dir = spec_path.parent
    errs = validate_spec(spec, base_dir)
    if errs:
        print(json.dumps({"error": "spec 校验失败：" + "；".join(errs),
                          "errors": errs}, ensure_ascii=False))
        return 1

    try:
        out_img, warnings, title_widths = render(spec, base_dir)
    except FileNotFoundError as e:
        print(json.dumps({"error": str(e)}, ensure_ascii=False))
        return 1

    out = Path(a.out).expanduser().resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    out_img.save(out, "JPEG", quality=94, optimize=True, subsampling=0, progressive=True)
    archived = None
    if a.archive:
        archived = Path(a.archive).expanduser().resolve()
        archived.parent.mkdir(parents=True, exist_ok=True)
        out_img.save(archived, "JPEG", quality=93, optimize=True, subsampling=0,
                     progressive=True)

    res = {
        "path": str(out),
        "size": list(out_img.size),
        "bytes": out.stat().st_size,
        "titleWidths": title_widths,
        "warnings": warnings,
        "note": "生成后必须打开成品目检：标题/副标题/引用/chips 不重叠，"
                "胶囊不压截图关键句（见 references/cover-workflow.md）",
    }
    if archived is not None:
        res["archive"] = str(archived)
        res["archiveBytes"] = archived.stat().st_size
    print(json.dumps(res, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
