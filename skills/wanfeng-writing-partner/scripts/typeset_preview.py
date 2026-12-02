#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""晚枫写作搭子 · 公众号排版预览生成器。

把 Markdown 成稿渲染成「每个标签都带 inline style」的 HTML 片段（微信编辑器
只保留 inline style），再生成一个带主题切换和「复制到公众号」按钮的本地预览页。

用法：
  python3 typeset_preview.py <文章.md> [--theme simple|grace|modern|mograph]
                              [--color orange|brand|blue|green|red|graphite|#RRGGBB]
                              [--out <预览.html>] [--no-cjk-fix] [--keep-title]

主题 mograph =「剪视频（晚枫）」：与 mograph-pro 自动剪视频同一套视觉令牌
（冷深墨底 + 品牌绿 + 白字 + 琥珀利益点），排版、引用、配图整体成套。
配色是设计令牌，固定不随 --color 改动（对应 mograph-pro W7「令牌勿改」）。

图片按「一篇文章一个子目录」的约定组织：文章.md 与 素材/ 同级，文章里用
相对路径 `素材/xxx.jpg` 引用图片。预览页直接用该相对路径显示本地图；复制按钮
把本地图压成 base64 data URI 内嵌进剪贴板的 text/html，让图片随富文本一起
粘进公众号（外链图保持原 URL，微信编辑器会自动转存）。

核心渲染只用标准库，系统 python3 即可运行；图片压缩内嵌为可选增强，检测到
Pillow 才启用，没有 Pillow 时预览照常显示、复制时图片需手动插入并给出清单。
全程本地，不联网、不上传图床、不调用公众号 API。
渲染器与主题样式为晚枫工作室独立实现，未复制第三方源码或 CSS；
设计来源与许可署名见 references/wechat-typesetting.md §7。
"""
import argparse
import base64
import html
import io
import json
import os
import re
import sys
from pathlib import Path

try:  # 可选增强：有 Pillow 才能把本地图压成 data URI 随复制带走
    from PIL import Image
except ImportError:
    Image = None

THEMES = ("simple", "grace", "modern", "mograph")
PRESETS = {
    "orange": "#F07628",
    "brand": "#00D693",   # 晚枫剪视频品牌绿（mograph-pro §4.1 ACCENT）
    "blue": "#0F4C81",
    "green": "#009874",
    "red": "#A93226",
    "graphite": "#333333",
}
TEXT = "#2f2f2f"
MUTED = "#888888"
LINK = "#576b95"
BORDER = "#e8e4dc"
CODE_BG = "#f6f4ef"

# 「剪视频（晚枫）」深色主题：与 mograph-pro 自动剪视频同一套设计令牌（§4.1）。
# 全部写死具体色值、不用 token —— 预览页切主色对它无效，对应 W7「设计令牌勿改」。
# 来源：mograph-pro/references/wanfeng-path.md §4.1 配色 / §5.7 胶囊配色铁律。
MG = {
    "bg_top": "#0A0E13",     # INK 渐变起
    "bg_bottom": "#101720",  # 渐变止
    "ink": "#F3F6F8",        # TEXT 正文白
    "dim": "#A8B2BC",        # DIM 次要说明
    "accent": "#00D693",     # ACCENT 品牌绿（主强调）
    "amber": "#FFC24B",      # AMBER 利益点（仅 em 用）
    "mint": "#9BF0D4",       # 描边强调亮青 (155,240,212)
    "card": "#121B26",       # 卡片：rgba(10,13,18,.96) 的不透明近似
    "card_quote": "#182633", # 引用块：比卡片再亮一档，避免深底糊成一团
    "line": "#2A3A47",       # 网格线 / 分隔线
    "code_bg": "#060A0E",    # 代码块最深底
    "code_fg": "#9BF0D4",
    "chip_bg": "#0F2A24",    # 深绿底（行内代码 / 表头）
}

# 微信编辑器粘贴富文本时，内嵌图片（base64 data URI）有实测硬阈值：
# 单张 >100KB 或宽度过大，编辑器会把 data URI 当纯字符串吐出来导致整页乱码。
MAX_EMBED_KB = 100
MAX_EMBED_W = 1000
EMBED_WIDTHS = (1000, 820, 680, 560, 460)

# 主题色以 token 形式写进样式，预览页 JS 按当前主色实时还原。
# 注意：JS 端按 token 名里的数字反推提亮比例（__P90__ → lighten .90），
# 所以 token 名必须与 Python 端 apply_tokens 的比例保持一致。
P = "__PRIMARY__"
P8 = "__P90__"   # 文字背景用，≈主色 10% 深度
P10 = "__P85__"  # 表头背景用，≈主色 15% 深度
P35 = "__P35__"  # 边框线用，中等深度


# ---------------------------------------------------------------- 颜色工具
def normalize_hex(value):
    v = PRESETS.get(value.lower(), value).strip()
    if not re.fullmatch(r"#[0-9a-fA-F]{6}", v):
        if re.fullmatch(r"#[0-9a-fA-F]{3}", v):
            v = "#" + "".join(c * 2 for c in v[1:])
        else:
            raise ValueError(f"主色不认识：{value}（用预设名或 #RRGGBB）")
    return v.upper()


def lighten(hexcolor, ratio):
    r, g, b = (int(hexcolor[i:i + 2], 16) for i in (1, 3, 5))
    return "#%02X%02X%02X" % tuple(int(v + (255 - v) * ratio) for v in (r, g, b))


def apply_tokens(text, hexcolor):
    # P8/P10 用在文字背景上，必须足够浅（≈主色 10%），否则文字看不清；
    # P35 只用于边框线，保持中等深度。
    return (text.replace(P, hexcolor)
                .replace(P8, lighten(hexcolor, .90))
                .replace(P10, lighten(hexcolor, .85))
                .replace(P35, lighten(hexcolor, .35)))


# ---------------------------------------------------------------- 样式表
def build_mograph_style(font_size=16):
    """「剪视频（晚枫）」深色主题：与 mograph-pro 自动剪视频同一套视觉语言。

    整篇正文是一块冷深墨卡片（§4.1 背景渐变的不透明近似），白字 + 品牌绿强调；
    标题/引用/卡片左侧一道绿色刻度条；利益点走琥珀、描边强调走亮青；
    关键词（strong）走 ACCENT —— 与视频字幕 `split_parts()` 染色同源。
    所有色值写死，不使用 token：这是「设计令牌」，切主色不改变它。
    """
    m = MG
    outer = ("background-color:%s;background-image:linear-gradient(180deg,%s 0%%,%s 100%%);"
             "color:%s;padding:22px 18px;border-radius:14px;"
             "font-size:%dpx;line-height:1.8;letter-spacing:0.02em;word-break:break-word;"
             % (m["bg_top"], m["bg_top"], m["bg_bottom"], m["ink"], font_size))
    return {
        "section": outer,
        "p": "margin:0 0 1em 0;line-height:1.8;color:%s;" % m["ink"],
        "h2": ("font-size:%dpx;font-weight:700;color:%s;line-height:1.5;"
               "background:%s;border-left:6px solid %s;border-radius:0 10px 10px 0;"
               "padding:11px 16px;margin:1.8em 0 0.8em 0;"
               % (font_size + 4, m["ink"], m["card"], m["accent"])),
        "h3": ("font-size:%dpx;font-weight:700;color:%s;line-height:1.5;"
               "border-left:4px solid %s;padding-left:12px;margin:1.5em 0 0.6em 0;"
               % (font_size + 2, m["accent"], m["accent"])),
        "h4": ("font-size:%dpx;font-weight:700;color:%s;line-height:1.5;"
               "margin:1.2em 0 0.5em 0;" % (font_size, m["ink"])),
        "blockquote": ("background:%s;border-left:5px solid %s;border-radius:0 10px 10px 0;"
                       "padding:13px 16px;margin:1.2em 0;color:%s;"
                       % (m["card_quote"], m["accent"], m["ink"])),
        "quote_p": "margin:0;color:%s;line-height:1.8;font-size:%dpx;" % (m["ink"], font_size),
        "ul": "margin:0 0 1em 0;padding-left:1.4em;color:%s;" % m["ink"],
        "ol": "margin:0 0 1em 0;padding-left:1.4em;color:%s;" % m["ink"],
        "li": "margin:0.35em 0;line-height:1.8;color:%s;" % m["ink"],
        "table": ("border-collapse:collapse;width:100%%;margin:1.2em 0;font-size:%dpx;"
                  "color:%s;" % (font_size - 1, m["ink"])),
        "th": ("border:1px solid %s;background:%s;color:%s;"
               "padding:8px 10px;text-align:left;font-weight:700;"
               % (m["line"], m["chip_bg"], m["mint"])),
        "td": ("border:1px solid %s;padding:8px 10px;color:%s;text-align:left;"
               % (m["line"], m["ink"])),
        "pre": ("background:%s;border:1px solid %s;border-radius:10px;"
                "padding:14px 16px;margin:1.2em 0;overflow-x:auto;"
                "white-space:pre-wrap;word-break:break-word;line-height:1.6;"
                % (m["code_bg"], m["line"])),
        "pre_code": ("font-family:Menlo,Consolas,Monaco,monospace;font-size:%dpx;"
                     "color:%s;white-space:pre-wrap;" % (font_size - 2, m["code_fg"])),
        "code_inline": ("background:%s;color:%s;padding:2px 5px;border-radius:3px;"
                        "font-family:Menlo,Consolas,monospace;font-size:%dpx;"
                        % (m["chip_bg"], m["mint"], font_size - 2)),
        "img": ("max-width:100%%;height:auto;display:block;margin:0 auto;border-radius:10px;"
                "border:1px solid %s;" % m["line"]),
        "img_p": "text-align:center;margin:1.2em 0 0.4em 0;",
        "caption": ("text-align:center;color:%s;font-size:%dpx;"
                    "margin:0 0 1.4em 0;line-height:1.6;" % (m["dim"], font_size - 3)),
        "hr": ("border:none;border-top:1px dashed %s;margin:2em 0;height:1px;"
               % m["line"]),
        "a": "color:%s;text-decoration:none;" % m["mint"],
        "strong": "color:%s;font-weight:700;" % m["accent"],
        "em": "font-style:italic;color:%s;" % m["amber"],
        "del": "color:%s;text-decoration:line-through;" % m["dim"],
    }


def build_style(theme, font_size=16):
    """所有样式都是具体 CSS 文本，生成时直接写进标签的 style 属性。"""
    if theme == "mograph":
        return build_mograph_style(font_size)
    s = {
        "section": (f"font-size:{font_size}px;color:{TEXT};line-height:1.75;"
                    "letter-spacing:0.02em;word-break:break-word;"),
        "p": "margin:0 0 1em 0;line-height:1.75;",
        "h2": (f"font-size:{font_size + 4}px;font-weight:700;color:{TEXT};"
               "margin:1.8em 0 0.8em 0;line-height:1.5;"),
        "h3": (f"font-size:{font_size + 2}px;font-weight:700;color:{P};"
               "margin:1.5em 0 0.6em 0;line-height:1.5;"),
        "h4": (f"font-size:{font_size}px;font-weight:700;color:{TEXT};"
               "margin:1.2em 0 0.5em 0;line-height:1.5;"),
        "blockquote": (f"border-left:4px solid {P};background:{P8};"
                       "padding:12px 16px;margin:1.2em 0;border-radius:0 6px 6px 0;"),
        "quote_p": f"margin:0;color:{TEXT};line-height:1.75;font-size:{font_size}px;",
        "ul": "margin:0 0 1em 0;padding-left:1.4em;",
        "ol": "margin:0 0 1em 0;padding-left:1.4em;",
        "li": "margin:0.35em 0;line-height:1.75;",
        "table": ("border-collapse:collapse;width:100%;margin:1.2em 0;"
                  f"font-size:{font_size - 1}px;"),
        "th": (f"border:1px solid {BORDER};background:{P10};color:{TEXT};"
               "padding:8px 10px;text-align:left;font-weight:700;"),
        "td": f"border:1px solid {BORDER};padding:8px 10px;color:{TEXT};text-align:left;",
        "pre": (f"background:{CODE_BG};border:1px solid {BORDER};border-radius:6px;"
                "padding:14px 16px;margin:1.2em 0;overflow-x:auto;"
                "white-space:pre-wrap;word-break:break-word;line-height:1.6;"),
        "pre_code": ("font-family:Menlo,Consolas,Monaco,monospace;"
                     f"font-size:{font_size - 2}px;color:{TEXT};white-space:pre-wrap;"),
        "code_inline": (f"background:{CODE_BG};color:{P};padding:2px 5px;"
                        "border-radius:3px;font-family:Menlo,Consolas,monospace;"
                        f"font-size:{font_size - 2}px;"),
        "img": "max-width:100%;height:auto;display:block;margin:0 auto;border-radius:4px;",
        "img_p": "text-align:center;margin:1.2em 0 0.4em 0;",
        "caption": (f"text-align:center;color:{MUTED};font-size:{font_size - 3}px;"
                    "margin:0 0 1.4em 0;line-height:1.6;"),
        "hr": (f"border:none;border-top:1px solid {BORDER};margin:2em 0;height:1px;"),
        "a": f"color:{LINK};text-decoration:none;",
        "strong": f"color:{P};font-weight:700;",
        "em": "font-style:italic;",
        "del": f"color:{MUTED};text-decoration:line-through;",
    }
    if theme == "grace":
        s["h2"] = (f"font-size:{font_size + 4}px;font-weight:700;color:{TEXT};"
                   f"background:{P8};border-radius:8px;padding:10px 16px;"
                   "margin:1.8em 0 0.8em 0;line-height:1.5;")
        s["blockquote"] = (f"border-left:4px solid {P};background:{P8};"
                           "padding:14px 18px;margin:1.2em 0;border-radius:8px;")
        s["hr"] = f"border:none;border-top:2px dashed {P35};margin:2em 0;height:1px;"
    elif theme == "modern":
        s["h2"] = (f"font-size:{font_size + 4}px;font-weight:700;color:#FFFFFF;"
                   f"background:{P};border-radius:999px;padding:9px 22px;"
                   "display:inline-block;margin:1.8em 0 0.8em 0;line-height:1.5;")
        s["h3"] = (f"font-size:{font_size + 2}px;font-weight:700;color:{P};"
                   f"border-left:5px solid {P};padding-left:12px;"
                   "margin:1.5em 0 0.6em 0;line-height:1.5;")
        s["blockquote"] = (f"border:1px solid {P35};background:{P8};"
                           "padding:14px 18px;margin:1.2em 0;border-radius:12px;")
    return s


def st(d, key):
    return d[key]


# ---------------------------------------------------------------- 行内渲染
def esc(s):
    return html.escape(s, quote=False)


def esc_attr(s):
    return html.escape(s, quote=True)


def inline(text, S):
    holders = []

    def hold(fragment):
        holders.append(fragment)
        return "\x00%d\x00" % (len(holders) - 1)

    # 先保护：行内代码 → 图片 → 链接（顺序不能倒）
    text = re.sub(r"`([^`]+)`",
                  lambda m: hold('<code style="%s">%s</code>' % (st(S, "code_inline"), esc(m.group(1)))),
                  text)
    text = re.sub(r"!\[([^\]]*)\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)",
                  lambda m: hold('<img src="%s" alt="%s" style="%s">' % (
                      esc_attr(m.group(2)), esc_attr(m.group(1)), st(S, "img"))),
                  text)
    text = re.sub(r"\[([^\]]+)\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)",
                  lambda m: hold('<a href="%s" style="%s">%s</a>' % (
                      esc_attr(m.group(2)), st(S, "a"), esc(m.group(1)))),
                  text)

    text = esc(text)
    text = re.sub(r"\*\*([^*]+)\*\*",
                  lambda m: '<strong style="%s">%s</strong>' % (st(S, "strong"), m.group(1)), text)
    text = re.sub(r"(?<!\*)\*([^*]+)\*(?!\*)",
                  lambda m: '<em style="%s">%s</em>' % (st(S, "em"), m.group(1)), text)
    text = re.sub(r"~~([^~]+)~~",
                  lambda m: '<del style="%s">%s</del>' % (st(S, "del"), m.group(1)), text)
    return re.sub(r"\x00(\d+)\x00", lambda m: holders[int(m.group(1))], text)


# ---------------------------------------------------------------- 块级渲染
def is_table_sep(line):
    s = line.strip()
    return bool(re.match(r"^\|?[\s:|-]*-[\s:|-]*\|?$", s)) and "-" in s and "|" in s


def split_row(line):
    s = line.strip()
    if s.startswith("|"):
        s = s[1:]
    if s.endswith("|"):
        s = s[:-1]
    return [c.strip() for c in s.split("|")]


def render_table(header, sep_line, rows, S):
    aligns = []
    for cell in split_row(sep_line):
        if cell.startswith(":") and cell.endswith(":"):
            aligns.append("center")
        elif cell.endswith(":"):
            aligns.append("right")
        else:
            aligns.append("left")
    wrap = "border-collapse:collapse;"
    out = ['<table style="%s">' % st(S, "table"),
           '<thead style="%s"><tr style="%s">' % (wrap, wrap)]
    for i, cell in enumerate(header):
        a = aligns[i] if i < len(aligns) else "left"
        out.append('<th style="%s;text-align:%s;">%s</th>' % (st(S, "th"), a, inline(cell, S)))
    out.append('</tr></thead><tbody style="%s">' % wrap)
    for row in rows:
        out.append('<tr style="%s">' % wrap)
        for i, cell in enumerate(row):
            a = aligns[i] if i < len(aligns) else "left"
            out.append('<td style="%s;text-align:%s;">%s</td>' % (st(S, "td"), a, inline(cell, S)))
        out.append("</tr>")
    out.append("</tbody></table>")
    return "".join(out)


def is_block_start(lines, i):
    if i >= len(lines):
        return True
    s = lines[i].strip()
    if not s:
        return True
    if s.startswith("```") or s.startswith(">"):
        return True
    if re.match(r"^#{1,6}\s", s) or re.match(r"^([-*+]|\d+\.)\s+", s):
        return True
    if re.fullmatch(r"(-{3,}|\*{3,}|_{3,})", s):
        return True
    if re.match(r"^!\[", s):
        return True
    if "|" in s and i + 1 < len(lines) and is_table_sep(lines[i + 1]):
        return True
    return False


def render_markdown(body, S, keep_title=False):
    lines = body.replace("\r\n", "\n").split("\n")
    out, images = [], []
    i, n = 0, len(lines)
    first_h1_dropped = False

    while i < n:
        stripped = lines[i].strip()

        # 代码块
        if stripped.startswith("```"):
            i += 1
            buf = []
            while i < n and not lines[i].strip().startswith("```"):
                buf.append(lines[i])
                i += 1
            i += 1  # 跳过结束围栏
            code = esc("\n".join(buf))
            out.append('<pre style="%s"><code style="%s">%s</code></pre>'
                       % (st(S, "pre"), st(S, "pre_code"), code))
            continue

        if not stripped:
            i += 1
            continue

        # 分隔线（微信对 hr 标签套默认样式，改用空 section 画线）
        if re.fullmatch(r"(-{3,}|\*{3,}|_{3,})", stripped):
            out.append('<section style="%s">&nbsp;</section>' % st(S, "hr"))
            i += 1
            continue

        # 标题（公众号标题单独填，默认丢弃正文第一个 H1）
        m = re.match(r"^(#{1,6})\s+(.*)$", stripped)
        if m:
            level, text = len(m.group(1)), m.group(2).strip()
            if level == 1 and not keep_title and not first_h1_dropped:
                first_h1_dropped = True
                i += 1
                continue
            key = {1: "h2", 2: "h2", 3: "h3"}.get(level, "h4")
            # 微信会剥掉 p/h1-h6/blockquote 的内联边距并套用默认主题样式
            # （截图里凭空出现的米色背景块就是它干的），所以全部用 section。
            out.append('<section style="%s">%s</section>' % (st(S, key), inline(text, S)))
            i += 1
            continue

        # 表格
        if "|" in stripped and i + 1 < n and is_table_sep(lines[i + 1]):
            header = split_row(stripped)
            sep = lines[i + 1].strip()
            i += 2
            rows = []
            while i < n and lines[i].strip() and "|" in lines[i]:
                rows.append(split_row(lines[i].strip()))
                i += 1
            out.append(render_table(header, sep, rows, S))
            continue

        # 引用块
        if stripped.startswith(">"):
            buf = []
            while i < n and lines[i].strip().startswith(">"):
                buf.append(re.sub(r"^\s*>\s?", "", lines[i].strip()))
                i += 1
            inner = '<br style="line-height:1.75;">'.join(inline(x, S) for x in buf if x.strip())
            out.append('<section style="%s"><section style="%s">%s</section></section>'
                       % (st(S, "blockquote"), st(S, "quote_p"), inner))
            continue

        # 列表
        if re.match(r"^([-*+]|\d+\.)\s+", stripped):
            ordered = bool(re.match(r"^\d+\.", stripped))
            items = []
            while i < n and re.match(r"^\s*([-*+]|\d+\.)\s+", lines[i]):
                items.append(re.sub(r"^\s*(?:[-*+]|\d+\.)\s+", "", lines[i].strip()))
                i += 1
            tag = "ol" if ordered else "ul"
            lis = "".join('<li style="%s">%s</li>' % (st(S, "li"), inline(x, S)) for x in items)
            out.append('<%s style="%s">%s</%s>' % (tag, st(S, tag), lis, tag))
            continue

        # 图片单独成段
        if re.match(r"^!\[", stripped):
            for u in re.findall(r"!\[[^\]]*\]\(([^)\s]+)", stripped):
                images.append(u)
                out.append('<section style="%s">%s</section>' % (st(S, "img_p"), inline(stripped, S)))
            i += 1
            continue

        # 段落（连续普通行）
        para = [stripped]
        i += 1
        while i < n and lines[i].strip() and not is_block_start(lines, i):
            para.append(lines[i].strip())
            i += 1
        text = " ".join(para)
        for u in re.findall(r"!\[[^\]]*\]\(([^)\s]+)", text):
            images.append(u)
        if re.match(r"^\*(?:图|图片来源|来源|表)", text):
            out.append('<section style="%s">%s</section>' % (st(S, "caption"), inline(text, S)))
        else:
            out.append('<section style="%s">%s</section>' % (st(S, "p"), inline(text, S)))

    return '<section style="%s">%s</section>' % (st(S, "section"), "".join(out)), images


# ---------------------------------------------------------------- 中文排版
def cjk_fix(body):
    """只加中英/中数之间的空格，不改任何一个字；跳过代码块、URL、代码、链接目标。"""
    out, in_code = [], False
    for line in body.replace("\r\n", "\n").split("\n"):
        if line.lstrip().startswith("```"):
            in_code = not in_code
            out.append(line)
            continue
        if in_code:
            out.append(line)
            continue
        holds = []

        def hold(s):
            holds.append(s)
            return "\x01%d\x01" % (len(holds) - 1)

        tmp = re.sub(r"`[^`]*`|https?://[^\s)\]]+|\]\([^)]*\)|<[^>]+>",
                     lambda m: hold(m.group(0)), line)
        tmp = re.sub(r"([\u4e00-\u9fff])([A-Za-z0-9])", r"\1 \2", tmp)
        tmp = re.sub(r"([A-Za-z0-9])([\u4e00-\u9fff])", r"\1 \2", tmp)
        tmp = re.sub(r"\x01(\d+)\x01", lambda m: holds[int(m.group(1))], tmp)
        out.append(tmp)
    return "\n".join(out)


def parse_frontmatter(text):
    m = re.match(r"^---\s*\n(.*?)\n---\s*\n?", text, re.S)
    if not m:
        return {}, text
    meta = {}
    for line in m.group(1).splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            meta[k.strip()] = v.strip().strip("\"'")
    return meta, text[m.end():]


# ---------------------------------------------------------------- 本地素材
def resolve_images(images, src_dir, out_dir):
    """把文章里的图片引用解析成 {原始引用: {abs, display, local, exists}}。

    display 是相对「预览页所在目录」的路径：预览页用它显示本地图，复制按钮
    用它作 key 换成 data URI。外链 http(s) 保持原样（微信编辑器会自动转存）。
    """
    info = {}
    for u in images:
        if u.startswith(("http://", "https://", "data:")):
            info[u] = {"abs": None, "display": u, "local": False, "exists": True}
            continue
        p = (src_dir / u).resolve()
        rel = os.path.relpath(p, out_dir).replace(os.sep, "/")
        info[u] = {"abs": p, "display": esc_attr(rel), "local": True,
                   "exists": p.is_file()}
    return info


def rewrite_src(tpl, info):
    """把模板里 img 的 src 改成相对预览页的路径（外链不动）。"""
    def repl(m):
        u = m.group(1)
        return 'src="%s"' % info[u]["display"] if u in info else m.group(0)
    return re.sub(r'src="([^"]+)"', repl, tpl)


def _flat(img):
    """透明图拍白底；GIF 等动图取首帧（会额外告警）。"""
    if getattr(img, "is_animated", False):
        img.seek(0)
    if img.mode in ("RGBA", "LA", "P"):
        rgba = img.convert("RGBA")
        bg = Image.new("RGBA", rgba.size, (255, 255, 255, 255))
        bg.alpha_composite(rgba)
        return bg.convert("RGB")
    return img.convert("RGB")


def _encode_image(img):
    """压到 MAX_EMBED_KB 以内，返回 (bytes, mime)；压不动返回 (None, None)。"""
    limit = MAX_EMBED_KB * 1024
    base = _flat(img)
    for w in EMBED_WIDTHS:
        w = min(w, base.width)
        im = (base if w == base.width
              else base.resize((w, max(1, round(base.height * w / base.width))),
                               Image.LANCZOS))
        # PNG 优先（线框图 / 界面截图文字边缘更清晰），必要时调色板量化
        for colors in (0, 256, 128, 64, 32):
            try:
                b = io.BytesIO()
                if colors:
                    im.convert("P", palette=Image.ADAPTIVE, colors=colors).save(
                        b, format="PNG", optimize=True)
                else:
                    im.save(b, format="PNG", optimize=True)
                if b.tell() <= limit:
                    return b.getvalue(), "image/png"
            except Exception:
                continue
        # 再退 JPEG，逐级降质量
        for q in (88, 80, 72, 64, 56, 48, 40):
            try:
                b = io.BytesIO()
                im.save(b, format="JPEG", quality=q, optimize=True)
                if b.tell() <= limit:
                    return b.getvalue(), "image/jpeg"
            except Exception:
                continue
    return None, None


def build_embeds(info):
    """返回 (embeds, notes)。embeds: {display: dataURI}，notes 为需告知用户的情况。"""
    embeds, notes = {}, []
    local = [(u, d) for u, d in info.items() if d["local"]]
    if not local:
        return embeds, notes
    if Image is None:
        notes.append("未检测到 Pillow：本地图片不会随复制内嵌，请到 素材/ 目录手动拖入公众号"
                     "（或改用带 Pillow 的解释器重跑本脚本）")
        return embeds, notes
    for u, d in local:
        if not d["exists"]:
            notes.append("找不到图片文件：%s" % u)
            continue
        suffix = d["abs"].suffix.lower()
        try:
            im = Image.open(d["abs"])
            animated = bool(getattr(im, "is_animated", False)) or suffix in (".gif", ".webp")
            raw, mime = _encode_image(im)
        except Exception as e:
            notes.append("图片读取失败：%s（%s）" % (u, e))
            continue
        if raw is None:
            notes.append("图片压不到 100KB 以内、为避免公众号乱码未内嵌：%s"
                         " —— 请在编辑器手动插入原图" % u)
            continue
        embeds[d["display"]] = "data:%s;base64,%s" % (
            mime, base64.b64encode(raw).decode("ascii"))
        if animated:
            notes.append("动图已取首帧内嵌（粘贴后是静态图）：%s —— 要动效请手动插入原图" % u)
    return embeds, notes


def embed_html(frag, embeds):
    """把 HTML 片段里的本地图片 src 换成 data URI（备用片段文件用）。"""
    for k, v in embeds.items():
        frag = frag.replace('src="%s"' % k, 'src="%s"' % v)
    return frag


def img_info_html(info, embeds, notes):
    """预览页底部关于图片的说明：几张、内嵌几张、剩下怎么手动插。"""
    if not info:
        return "本文暂无图片。"
    local = [d for d in info.values() if d["local"]]
    remote = [d for d in info.values() if not d["local"]]
    parts = ["本文图片 %d 张：本地 %d 张 / 外链 %d 张。" % (len(info), len(local), len(remote))]
    if embeds:
        parts.append("已压缩内嵌 %d 张，点「复制到公众号」时图片会随正文一起过去。" % len(embeds))
    if len(embeds) < len(local):
        miss = [os.path.basename(str(d["abs"])) for d in local
                if d["display"] not in embeds]
        parts.append("未内嵌 %d 张（%s），粘贴后请在公众号编辑器里从 <code>素材/</code> "
                     "目录手动拖入。" % (len(miss), "、".join(miss[:4])))
    if remote:
        parts.append("外链图保持原 URL，微信编辑器粘贴时会自动转存。")
    if notes:
        parts.append("<br/>".join(html.escape(n) for n in notes))
    return "<br/>".join(parts)


# ---------------------------------------------------------------- 预览页
PREVIEW_HTML = r"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8"/>
<meta name="viewport" content="width=device-width,initial-scale=1"/>
<title>__TITLE__ · 公众号排版预览</title>
<style>
  :root{ --bar:#ffffff; --line:#e8e4dc; --ink:#2f2f2f; --muted:#888; --brand:#F07628; }
  *{box-sizing:border-box;}
  body{margin:0;background:#F5F2EC;color:var(--ink);
       font-family:-apple-system,BlinkMacSystemFont,"PingFang SC","Helvetica Neue",Arial,sans-serif;}
  .bar{position:sticky;top:0;z-index:10;background:var(--bar);border-bottom:1px solid var(--line);
       padding:12px 20px;display:flex;align-items:center;gap:12px;flex-wrap:wrap;}
  .bar .name{font-size:14px;font-weight:700;margin-right:6px;max-width:340px;
             overflow:hidden;text-overflow:ellipsis;white-space:nowrap;}
  .bar label{font-size:12px;color:var(--muted);}
  /* 标签与它的下拉绑成一组：工具栏折行时不会被拆到两行，避免看起来像两个排版下拉 */
  .bar .group{display:inline-flex;align-items:center;gap:6px;flex-shrink:0;white-space:nowrap;}
  /* 剪视频（晚枫）是固定设计令牌，深色主题下主色这一组整体不出现 */
  body.mg #colorGroup{display:none;}
  select{font-size:13px;padding:6px 9px;border:1px solid var(--line);border-radius:6px;
         background:#fff;color:var(--ink);outline:none;}
  button{font-size:13px;padding:8px 16px;border:0;border-radius:6px;cursor:pointer;
         background:var(--brand);color:#fff;font-weight:700;}
  button.ghost{background:#fff;color:var(--muted);border:1px solid var(--line);font-weight:400;}
  button:active{transform:translateY(1px);}
  #status{font-size:12px;color:var(--muted);}
  #status.ok{color:#1a8a4a;}
  #status.err{color:#c0392b;}
  .wrap{padding:28px 16px 60px;display:flex;justify-content:center;}
  .paper{width:100%;max-width:720px;background:#fff;border:1px solid var(--line);
         border-radius:10px;padding:44px 40px;box-shadow:0 6px 28px rgba(0,0,0,.06);}
  .paper .meta{border-bottom:1px solid var(--line);padding-bottom:16px;margin-bottom:26px;}
  .paper .meta h1{font-size:24px;line-height:1.45;margin:0 0 8px 0;}
  .paper .meta .sub{font-size:12px;color:var(--muted);}
  #article img{max-width:100%;}
  .tip{max-width:720px;margin:0 auto;padding:0 20px 40px;font-size:12px;color:var(--muted);line-height:1.9;}
  .tip code{background:#fff;padding:1px 5px;border-radius:3px;}
  /* 剪视频（晚枫）深色主题：整页一起切到冷深墨，预览与粘贴后效果一致 */
  body.mg{background:#0A0E13;color:#F3F6F8;}
  body.mg .bar{background:#101720;border-bottom-color:#2A3A47;}
  body.mg .bar .name,body.mg .bar label,body.mg #status{color:#A8B2BC;}
  body.mg select{background:#121B26;color:#F3F6F8;border-color:#2A3A47;}
  body.mg button.ghost{background:#121B26;color:#A8B2BC;border-color:#2A3A47;}
  /* 纸张内边距交给正文 section 自己带（粘贴到公众号后它就是唯一留白），
     预览与粘贴效果一致，不会出现深色块外再套一圈白边 */
  body.mg .paper{background:#0A0E13;border-color:#2A3A47;box-shadow:none;padding:0;overflow:hidden;}
  body.mg .paper .meta{border:0;padding:26px 22px 0;margin:0 0 18px;}
  body.mg .paper .meta h1{color:#F3F6F8;}
  body.mg .paper .meta .sub{color:#A8B2BC;}
  body.mg .tip{color:#A8B2BC;}
  body.mg .tip code{background:#121B26;color:#9BF0D4;}
  body.mg .bar button:not(.ghost){background:#00D693;color:#08140F;}
  @media(max-width:600px){.paper{padding:26px 20px;}.bar{gap:8px;}}
</style>
</head>
<body>
<div class="bar">
  <span class="name" id="docName">__TITLE__</span>
  <span class="group"><label>主题</label>
  <select id="theme">
    <option value="simple">simple · 极简</option>
    <option value="grace">grace · 优雅</option>
    <option value="modern">modern · 现代</option>
    <option value="mograph">剪视频（晚枫）· 冷深墨品牌绿</option>
  </select></span>
  <span class="group" id="colorGroup"><label>主色</label>
  <select id="color">
    <option value="#F07628">橙红（晚枫）</option>
    <option value="#00D693">品牌绿</option>
    <option value="#0F4C81">经典蓝</option>
    <option value="#009874">翠绿</option>
    <option value="#A93226">中国红</option>
    <option value="#333333">石墨黑</option>
  </select></span>
  <label style="display:flex;align-items:center;gap:5px;cursor:pointer;">
    <input type="checkbox" id="embedImgs" checked style="accent-color:var(--brand);"/>图片随复制内嵌
  </label>
  <button id="copyBtn">📋 复制到公众号</button>
  <button id="textBtn" class="ghost">仅复制文字</button>
  <span id="status"></span>
</div>
<div class="wrap">
  <div class="paper">
    <div class="meta">
      <h1>__TITLE__</h1>
      <div class="sub">__SUB__ · 下方正文即粘贴到公众号后的效果（标题请在公众号编辑器单独填写）</div>
    </div>
    <div id="article"></div>
  </div>
</div>
<div class="tip">
  点「复制到公众号」后，直接到公众号编辑器 <code>Cmd/Ctrl + V</code> 粘贴，排版会跟着过去。<br/>
  图片、GIF、参考资料都放在本文的 <code>素材/</code> 子目录里，预览直接引用本地文件。<br/>
  本页面不联网、不上传图床、不上传草稿、不调用任何公众号接口；剪贴板只在点击按钮时写入。<br/>
  主题「剪视频（晚枫）」与 mograph-pro 自动剪视频共用一套设计令牌（冷深墨 #0A0E13 + 品牌绿 #00D693）；<br/>
  配图用 <code>illustrate.py --style mograph</code> 生成，排版与插图即整体成套。<br/>
  __IMG_INFO__<br/>
  __WARN__<br/>
  若内置预览面板的剪贴板受限，用系统浏览器打开本文件再点一次即可。备用文件：<code>__FRAGMENT__</code>
</div>
<script>
const TEMPLATES = __TEMPLATES__;
const IMG_EMBED = __IMG_EMBED__;
const themeSel = document.getElementById('theme');
const colorSel = document.getElementById('color');
const article  = document.getElementById('article');
const statusEl = document.getElementById('status');
themeSel.value = '__DEFAULT_THEME__';
colorSel.value = '__DEFAULT_COLOR__';

function lighten(hex, ratio){
  const r=parseInt(hex.slice(1,3),16), g=parseInt(hex.slice(3,5),16), b=parseInt(hex.slice(5,7),16);
  const f=v=>Math.round(v+(255-v)*ratio).toString(16).padStart(2,'0').toUpperCase();
  return '#'+f(r)+f(g)+f(b);
}
function materialize(tpl, hex){
  return tpl.replace(/__PRIMARY__/g, hex)
            .replace(/__P(\d+)__/g, (m,d)=>lighten(hex, Number(d)/100));
}
function paint(){
  const mg = themeSel.value === 'mograph';
  document.body.classList.toggle('mg', mg);
  colorSel.disabled = mg;
  article.innerHTML = materialize(TEMPLATES[themeSel.value], colorSel.value);
  if(mg){
    status('剪视频（晚枫）：固定冷深墨 + 品牌绿设计令牌，主色不参与换色', 'ok');
  }else{
    status('', '');
  }
}
function status(msg, cls){ statusEl.textContent=msg; statusEl.className=cls||''; }
themeSel.addEventListener('change', paint);
colorSel.addEventListener('change', paint);
paint();

async function writeRich(htmlStr, textStr){
  try{
    if(window.ClipboardItem && navigator.clipboard && navigator.clipboard.write){
      await navigator.clipboard.write([new ClipboardItem({
        'text/html' : new Blob([htmlStr],  {type:'text/html'}),
        'text/plain': new Blob([textStr], {type:'text/plain'})
      })]);
      return true;
    }
  }catch(e){ /* 降级到 execCommand */ }
  const box=document.createElement('div');
  box.contentEditable='true';
  box.innerHTML=htmlStr;
  box.style.cssText='position:fixed;left:-99999px;top:0;opacity:0;';
  document.body.appendChild(box);
  const sel=window.getSelection(), range=document.createRange();
  range.selectNodeContents(box); sel.removeAllRanges(); sel.addRange(range);
  let ok=false;
  try{ ok=document.execCommand('copy'); }catch(e){ ok=false; }
  sel.removeAllRanges(); box.remove();
  return ok;
}
document.getElementById('copyBtn').addEventListener('click', async ()=>{
  // 用模板重新物化，而不是 article.innerHTML：后者会被浏览器改写 src 编码，
  // 导致本地图片的 data URI 替换对不上 key。
  let htmlStr=materialize(TEMPLATES[themeSel.value], colorSel.value);
  let embedded=0;
  if(document.getElementById('embedImgs').checked){
    for(const [k,v] of Object.entries(IMG_EMBED)){
      const needle='src="'+k+'"';
      if(htmlStr.includes(needle)){
        htmlStr=htmlStr.split(needle).join('src="'+v+'"'); embedded++;
      }
    }
  }
  const textStr=article.innerText;
  try{
    const ok=await writeRich(htmlStr, textStr);
    const tail=embedded?('，含 '+embedded+' 张内嵌图片'):'';
    status(ok?('✅ 已复制'+tail+'，去公众号编辑器 Cmd/Ctrl+V 粘贴')
             :'❌ 复制失败，请用系统浏览器打开本文件重试', ok?'ok':'err');
  }catch(e){ status('❌ 复制失败：'+e.message,'err'); }
});
document.getElementById('textBtn').addEventListener('click', async ()=>{
  try{ await navigator.clipboard.writeText(article.innerText); status('✅ 纯文字已复制','ok'); }
  catch(e){ status('❌ 复制失败，请用系统浏览器打开本文件重试','err'); }
});
</script>
</body>
</html>
"""


# ---------------------------------------------------------------- 主流程
def check_fragment(frag):
    low = frag.lower()
    open_tags = list(re.finditer(r"<([a-zA-Z][a-zA-Z0-9]*)(?:\s[^>]*?)?>", frag))
    no_style = [m.group(1) for m in open_tags if "style=" not in m.group(0)]
    checks = {
        "no_style_tag": "<style" not in low,
        "no_class": not re.search(r"\sclass\s*=", frag, re.I),
        "no_id": not re.search(r"\sid\s*=", frag, re.I),
        "no_script": "<script" not in low,
        "no_css_var": "var(" not in low,
        "no_token": ("__PRIMARY__" not in frag and "__P" not in frag),
        "all_inline": len(no_style) == 0,
        # 微信会剥 p/h1-h6/blockquote/hr 的内联边距并套默认主题样式（米色背景块），
        # 块级元素必须全部用 section 输出。
        "no_bare_block_tags": not re.search(r"<(p|h[1-6]|blockquote|hr)\b", low),
    }
    return checks, no_style


def main():
    ap = argparse.ArgumentParser(description="晚枫写作搭子 · 公众号排版预览生成器")
    ap.add_argument("article", help="Markdown 文章路径")
    ap.add_argument("--theme", choices=THEMES, default="simple",
                    help="默认主题；mograph = 剪视频（晚枫）冷深墨品牌绿，固定配色")
    ap.add_argument("--color", default="orange",
                    help="预设名 orange|brand|blue|green|red|graphite 或 #RRGGBB；"
                         "对 mograph 主题无效（设计令牌固定）")
    ap.add_argument("--out", help="预览页输出路径（默认与文章同目录）")
    ap.add_argument("--no-cjk-fix", action="store_true", help="关闭中英空格修正")
    ap.add_argument("--keep-title", action="store_true", help="保留正文第一个 H1")
    ap.add_argument("--font-size", type=int, default=16, help="正文字号，默认 16")
    a = ap.parse_args()

    src = Path(a.article).expanduser().resolve()
    if not src.exists():
        print(json.dumps({"error": "文章不存在: %s" % src}, ensure_ascii=False))
        return 1
    try:
        color = normalize_hex(a.color)
    except ValueError as e:
        print(json.dumps({"error": str(e)}, ensure_ascii=False))
        return 1

    raw = src.read_text(encoding="utf-8", errors="replace")
    meta, body = parse_frontmatter(raw)
    if not a.no_cjk_fix:
        body = cjk_fix(body)
    title = meta.get("title") or src.stem

    # 先定输出位置，图片 src 才能改写成「相对预览页」的路径
    out = Path(a.out).expanduser().resolve() if a.out else src.with_name(src.stem + "-预览.html")
    frag_path = out.with_name(out.stem + "-公众号正文.html")
    src_dir, out_dir = src.parent, out.parent

    # 四套主题各渲染一份模板；前三套带 token 由预览页 JS 按主色实时还原，
    # mograph 为固定设计令牌（无 token），切主色不影响它
    templates, images = {}, []
    for theme in THEMES:
        S = build_style(theme, a.font_size)
        frag, imgs = render_markdown(body, S, a.keep_title)
        templates[theme] = frag
        if theme == a.theme:
            images = imgs

    # 本地素材：改写 src → 相对预览页；压缩成 data URI 供复制时内嵌
    info = resolve_images(images, src_dir, out_dir)
    templates = {k: rewrite_src(v, info) for k, v in templates.items()}
    embeds, embed_notes = build_embeds(info)
    img_info = img_info_html(info, embeds, embed_notes)

    frag_real = apply_tokens(templates[a.theme], color)
    checks, no_style = check_fragment(frag_real)
    warnings = []
    if no_style:
        warnings.append("有 %d 个标签缺 inline style：%s" % (len(no_style), sorted(set(no_style))))
    local_total = sum(1 for d in info.values() if d["local"])
    if len(embeds) < local_total:
        skip = [u for u, d in info.items() if d["local"] and d["display"] not in embeds]
        warnings.append("%d 张本地图未内嵌，需在公众号编辑器从 素材/ 手动插入：%s"
                        % (len(skip), "、".join(skip[:3])))
    if not all(checks.values()):
        warnings.append("微信兼容自检有未通过项：%s" % [k for k, v in checks.items() if not v])

    out.parent.mkdir(parents=True, exist_ok=True)
    # 备用片段写入「已内嵌图片」版本：用文本编辑器全选复制也能带图
    frag_path.write_text(embed_html(frag_real, embeds), encoding="utf-8")

    tpl_json = json.dumps(templates, ensure_ascii=False).replace("</", "<\\/")
    embed_json = json.dumps(embeds, ensure_ascii=False).replace("</", "<\\/")
    sub = meta.get("author") or meta.get("date") or "晚枫写作搭子 · 本地排版预览"
    warn = ("⚠️ " + "；".join(warnings)) if warnings else "✅ 微信兼容自检全部通过（全标签内联，无 style 标签 / class / id / 脚本 / CSS 变量）"
    page = (PREVIEW_HTML
            .replace("__TEMPLATES__", tpl_json)
            .replace("__IMG_EMBED__", embed_json)
            .replace("__IMG_INFO__", img_info)
            .replace("__TITLE__", html.escape(title))
            .replace("__SUB__", html.escape(str(sub)))
            .replace("__DEFAULT_THEME__", a.theme)
            .replace("__DEFAULT_COLOR__", color)
            .replace("__FRAGMENT__", html.escape(frag_path.name))
            .replace("__WARN__", html.escape(warn)))
    out.write_text(page, encoding="utf-8")

    print(json.dumps({
        "previewPath": str(out),
        "fragmentPath": str(frag_path),
        "theme": a.theme,
        "color": color,
        "cjkFix": not a.no_cjk_fix,
        "keepTitle": a.keep_title,
        "images": len(images),
        "localImages": local_total,
        "remoteImages": len(images) - local_total,
        "embedded": len(embeds),
        "embedSkipped": local_total - len(embeds),
        "assetDir": str(src_dir / "素材"),
        "checks": checks,
        "warnings": warnings,
        "embedNotes": embed_notes,
        "previewBytes": out.stat().st_size,
    }, ensure_ascii=False))
    return 0 if all(checks.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
