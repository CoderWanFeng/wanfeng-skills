#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""晚枫写作搭子 · 公众号排版预览生成器。

把 Markdown 成稿渲染成「每个标签都带 inline style」的 HTML 片段（微信编辑器
只保留 inline style），再生成一个带主题切换和「复制到公众号」按钮的本地预览页。

用法：
  python3 typeset_preview.py <文章.md> [--theme simple|grace|modern]
                              [--color orange|blue|green|red|graphite|#RRGGBB]
                              [--out <预览.html>] [--no-cjk-fix] [--keep-title]

只用标准库，系统 python3 即可运行。全程本地，不联网、不调用公众号 API。
渲染器与主题样式为晚枫工作室独立实现，未复制第三方源码或 CSS；
设计来源与许可署名见 references/wechat-typesetting.md §7。
"""
import argparse
import html
import json
import re
import sys
from pathlib import Path

THEMES = ("simple", "grace", "modern")
PRESETS = {
    "orange": "#F07628",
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

# 主题色以 token 形式写进样式，预览页 JS 按当前主色实时还原。
P = "__PRIMARY__"
P8 = "__P8__"
P10 = "__P10__"
P35 = "__P35__"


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
    return (text.replace(P, hexcolor)
                .replace(P8, lighten(hexcolor, .08))
                .replace(P10, lighten(hexcolor, .10))
                .replace(P35, lighten(hexcolor, .35)))


# ---------------------------------------------------------------- 样式表
def build_style(theme, font_size=16):
    """所有样式都是具体 CSS 文本，生成时直接写进标签的 style 属性。"""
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

        # 分隔线
        if re.fullmatch(r"(-{3,}|\*{3,}|_{3,})", stripped):
            out.append('<hr style="%s">' % st(S, "hr"))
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
            out.append('<h%d style="%s">%s</h%d>' % (min(level, 4), st(S, key), inline(text, S), min(level, 4)))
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
            out.append('<blockquote style="%s"><p style="%s">%s</p></blockquote>'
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
            out.append('<p style="%s">%s</p>' % (st(S, "img_p"), inline(stripped, S)))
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
            out.append('<p style="%s">%s</p>' % (st(S, "caption"), inline(text, S)))
        else:
            out.append('<p style="%s">%s</p>' % (st(S, "p"), inline(text, S)))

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
  @media(max-width:600px){.paper{padding:26px 20px;}.bar{gap:8px;}}
</style>
</head>
<body>
<div class="bar">
  <span class="name" id="docName">__TITLE__</span>
  <label>主题</label>
  <select id="theme">
    <option value="simple">simple · 极简</option>
    <option value="grace">grace · 优雅</option>
    <option value="modern">modern · 现代</option>
  </select>
  <label>主色</label>
  <select id="color">
    <option value="#F07628">橙红（晚枫）</option>
    <option value="#0F4C81">经典蓝</option>
    <option value="#009874">翠绿</option>
    <option value="#A93226">中国红</option>
    <option value="#333333">石墨黑</option>
  </select>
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
  本页面不联网、不上传草稿、不调用任何公众号接口；剪贴板只在点击按钮时写入。<br/>
  __WARN__<br/>
  若内置预览面板的剪贴板受限，用系统浏览器打开本文件再点一次即可。备用文件：<code>__FRAGMENT__</code>
</div>
<script>
const TEMPLATES = __TEMPLATES__;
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
  article.innerHTML = materialize(TEMPLATES[themeSel.value], colorSel.value);
  status('', '');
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
  const htmlStr=article.innerHTML;
  const textStr=article.innerText;
  try{
    const ok=await writeRich(htmlStr, textStr);
    status(ok?'✅ 已复制，去公众号编辑器 Cmd/Ctrl+V 粘贴':'❌ 复制失败，请用系统浏览器打开本文件重试',
           ok?'ok':'err');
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
    }
    return checks, no_style


def main():
    ap = argparse.ArgumentParser(description="晚枫写作搭子 · 公众号排版预览生成器")
    ap.add_argument("article", help="Markdown 文章路径")
    ap.add_argument("--theme", choices=THEMES, default="simple", help="默认主题")
    ap.add_argument("--color", default="orange", help="预设名或 #RRGGBB")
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

    # 三套主题各渲染一份「带 token」的模板，预览页 JS 按主色实时还原
    templates, images = {}, []
    for theme in THEMES:
        S = build_style(theme, a.font_size)
        frag, imgs = render_markdown(body, S, a.keep_title)
        templates[theme] = frag
        if theme == a.theme:
            images = imgs

    frag_tpl = templates[a.theme]
    frag_real = apply_tokens(frag_tpl, color)
    checks, no_style = check_fragment(frag_real)
    warnings = []
    if no_style:
        warnings.append("有 %d 个标签缺 inline style：%s" % (len(no_style), sorted(set(no_style))))
    local_imgs = [u for u in images if not u.startswith(("http://", "https://"))]
    if local_imgs:
        warnings.append("有 %d 张图片是本地路径，粘贴到公众号会丢失：%s" % (len(local_imgs), local_imgs[0]))
    if not all(checks.values()):
        warnings.append("微信兼容自检有未通过项：%s" % [k for k, v in checks.items() if not v])

    out = Path(a.out).expanduser().resolve() if a.out else src.with_name(src.stem + "-预览.html")
    frag_path = out.with_name(out.stem.replace("-预览", "") + "-公众号正文.html")
    out.parent.mkdir(parents=True, exist_ok=True)
    frag_path.write_text(frag_real, encoding="utf-8")

    tpl_json = json.dumps(templates, ensure_ascii=False).replace("</", "<\\/")
    sub = meta.get("author") or meta.get("date") or "晚枫写作搭子 · 本地排版预览"
    warn = ("⚠️ " + "；".join(warnings)) if warnings else "✅ 微信兼容自检全部通过（全标签内联，无 style 标签 / class / id / 脚本 / CSS 变量）"
    page = (PREVIEW_HTML
            .replace("__TEMPLATES__", tpl_json)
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
        "checks": checks,
        "warnings": warnings,
        "previewBytes": out.stat().st_size,
    }, ensure_ascii=False))
    return 0 if all(checks.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
