# -*- coding: utf-8 -*-
"""晚枫AI贴图 · 小绿书封面模板（深墨绿终端风，1080×1440）。

用法：复制本文件为该期 `src/cover_xiaolvshu.py`，只改下方常量区，不改骨架函数。
首次运行带 --source 把官方截图字节原样归档到本期 素材/；之后直接重跑。
截图整张入画：横版（宽/高>1）按满行宽 936 缩；竖版按 SHOT_H 定高、宽度倒推居中。
RGBA 透明底先拍平白底再按非白像素裁四周白边，帖子内容一个像素不改。
text() 超宽自动降字号并打印「字号/实宽/下沿」，安全区 x36–1044、y≤1410 断言。
本脚本只本地排版，不发布、不联网、不调付费生图。
"""
import argparse
import os
from pathlib import Path
import shutil

from PIL import Image, ImageDraw, ImageFilter, ImageFont

S = 2
W, H = 1080, 1440
BASE = Path(__file__).resolve().parent.parent

# ---- 常量区：每期只改这里 ----
SHOT = BASE / "素材" / "官方帖-原图.png"          # 改成该期原图文件名
OUT = BASE / "封面.jpg"
TITLE1 = "第一行大字（白）"                        # 必带品牌/产品名，96px 不降字号为目标
TITLE2 = "第二行大字（薄荷绿）"                    # 与文案标题两套话，不互相复述
SUB_LINE = "副标：一句口语化解释"
CAPTION = "# 图注：信源机构名（页面为机翻中文时注明）"
FOOTER = "页脚：立刻补一刀的兜底句"
ACCOUNT = "晚枫AI学习笔记 · 公众号"                # 署名跟主发号，查 发布账号分配.md
SHOT_H, CARD_TOP, CARD_RADIUS = 820, 410, 26      # 竖版定高；放大入画时圆角须大于原图半径×缩放比
BLUR_BOXES = []                                   # 第三方隐私局部模糊框（原图坐标，裁边后自动减原点）

# ---- 设计令牌（全栏目统一，不随期改）----
BG = (13, 21, 18)
INK = (234, 242, 237)
SUB = (147, 168, 155)
ACC = (61, 220, 151)
LINE = (46, 74, 59)
GRID = (20, 31, 26)
LEFT, RIGHT = 72, 1008


def _font_path():
    for p in ("~/Library/Fonts/TencentSans-W7.ttf",
              "/System/Library/Fonts/PingFang.ttc",
              "/System/Library/Fonts/STHeiti Light.ttc"):
        q = os.path.expanduser(p)
        if os.path.isfile(q):
            return q
    raise SystemExit("找不到中文字体：请安装 TencentSans-W7 或改用系统 PingFang")


F_CN = _font_path()


def font(size):
    return ImageFont.truetype(F_CN, round(size * S))


def text(d, xy, value, size, color, anchor="lm", maxw=None):
    limit = (maxw if maxw is not None else (RIGHT - LEFT)) * S
    while size > 20 and d.textlength(value, font=font(size)) > limit:
        size -= 2
    xy = (round(xy[0] * S), round(xy[1] * S))
    bounds = d.textbbox(xy, value, font=font(size), anchor=anchor)
    assert bounds[0] >= 36 * S and bounds[2] <= (W - 36) * S, (value, bounds)
    assert bounds[1] >= 0 and bounds[3] <= 1410 * S, (value, bounds)
    d.text(xy, value, font=font(size), fill=color + (255,), anchor=anchor)
    print("文字：%s，字号：%d，实宽：%.0f，下沿：%.1f"
          % (value, size, (bounds[2] - bounds[0]) / S, bounds[3] / S))


def blob(canvas, mask, pos, blur, color, strength, dy):
    shape = Image.new("L", canvas.size, 0)
    shape.paste(mask, (pos[0], pos[1] + dy * S))
    shape = shape.filter(ImageFilter.GaussianBlur(blur * S))
    layer = Image.new("RGBA", canvas.size, color + (0,))
    layer.putalpha(shape.point(lambda v: round(v * strength)))
    canvas.alpha_composite(layer)


def paste_shot(canvas):
    raw = Image.open(SHOT)
    if raw.mode == "RGBA":
        # 透明像素的 RGB 是 (0,0,0)，先拍平到白色再裁，否则圆角外会露黑边。
        flat = Image.new("RGB", raw.size, "white")
        flat.paste(raw, (0, 0), raw)
        im = flat
    else:
        im = raw.convert("RGB")
    # 按非白像素裁掉四周白边，帖子内容一个像素不改。
    crop = im.convert("L").point(lambda v: 255 if v < 250 else 0).getbbox()
    assert crop is not None, "截图没有内容区域"
    im = im.crop(crop)
    ox, oy = crop[0], crop[1]
    for b in BLUR_BOXES:
        box = (b[0] - ox, b[1] - oy, b[2] - ox, b[3] - oy)
        assert 0 <= box[0] < box[2] <= im.width and 0 <= box[1] < box[3] <= im.height, box
        im.paste(im.crop(box).filter(ImageFilter.GaussianBlur(14)), box)
    im = im.convert("RGBA")
    cw, ch = im.size
    if cw / ch > 1:                      # 横版：按满行宽缩
        tw = (RIGHT - LEFT) * S
        th = round(ch * tw / cw)
    else:                                # 竖版：按高度定卡，宽度倒推居中
        th = SHOT_H * S
        tw = round(cw * th / ch)
    im = im.resize((tw, th), Image.LANCZOS)
    mask = Image.new("L", im.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, tw - 1, th - 1],
                                           radius=CARD_RADIUS * S, fill=255)
    im.putalpha(mask)
    pos = ((W * S - tw) // 2, CARD_TOP * S)
    blob(canvas, mask, pos, 26, ACC, 0.20, 6)
    blob(canvas, mask, pos, 18, (0, 0, 0), 0.55, 16)
    canvas.alpha_composite(im, pos)
    ImageDraw.Draw(canvas).rounded_rectangle(
        [pos[0], pos[1], pos[0] + tw - 1, pos[1] + th - 1],
        radius=CARD_RADIUS * S, outline=LINE + (255,), width=2 * S)
    bottom = CARD_TOP + th / S
    print("原图：%s，裁切：%s，卡片 %d×%.0f，x %d–%d，y %d–%.0f"
          % (raw.size, crop, tw / S, th / S, pos[0] // S, (pos[0] + tw) // S,
             CARD_TOP, bottom))
    return bottom


def build():
    canvas = Image.new("RGBA", (W * S, H * S), BG + (255,))
    d = ImageDraw.Draw(canvas)
    for x in range(0, W * S, 44 * S):
        d.line([(x, 0), (x, H * S)], fill=GRID + (255,), width=1)
    for y in range(0, H * S, 44 * S):
        d.line([(0, y), (W * S, y)], fill=GRID + (255,), width=1)
    text(d, (RIGHT, 96), ACCOUNT, 24, SUB, "rm")
    text(d, (LEFT, 164), TITLE1, 96, INK)
    text(d, (LEFT, 258), TITLE2, 96, ACC)
    text(d, (LEFT, 346), SUB_LINE, 28, SUB)
    d.line([(LEFT * S, 380 * S), (RIGHT * S, 380 * S)], fill=LINE + (255,), width=S)
    bottom = paste_shot(canvas)
    d = ImageDraw.Draw(canvas)
    text(d, (LEFT, bottom + 38), CAPTION, 26, SUB)
    d.line([(LEFT * S, round((bottom + 82) * S)), (RIGHT * S, round((bottom + 82) * S))],
           fill=LINE + (255,), width=S)
    text(d, (W / 2, bottom + 138), FOOTER, 26, ACC, "mm")
    return canvas.convert("RGB").resize((W, H), Image.LANCZOS)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, help="首次归档的官方截图路径（字节原样拷贝）")
    args = parser.parse_args()
    if args.source:
        SHOT.parent.mkdir(parents=True, exist_ok=True)
        if SHOT.exists():
            assert SHOT.read_bytes() == args.source.read_bytes(), "已有不同原图，请先确认素材"
        else:
            shutil.copy2(args.source, SHOT)
    assert SHOT.is_file(), "请先用 --source 归档官方截图"
    build().save(OUT, "JPEG", quality=94, optimize=True)
    print("OK -> %s，%.1f KB" % (OUT, OUT.stat().st_size / 1024))