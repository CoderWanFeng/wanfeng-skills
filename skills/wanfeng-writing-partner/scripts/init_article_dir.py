#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""晚枫写作搭子 · 新建「一篇文章一个子目录」。

用户只指定一个根目录 A；脚本在 A 下面为每篇文章建一个子目录。文章、
图片、GIF、下载图、参考资料、排版预览，全部放在这篇文章自己的子目录里，
互不串味，也不需要图床这种额外概念。

用法：
  python3 init_article_dir.py --root <A目录> --title "文章短标题"
  python3 init_article_dir.py --root <A目录> --title "..." --date 261201 --slug my-post

产出：
  <A>/<YYMMDD>-<slug>/
    ├── article.md                  （仅当不存在时写入；优先从
    │                                templates/article-template.md 复制完整骨架，
    │                                填好 title/date；模板缺失时退回内置最小骨架）
    └── 素材/
        └── README.md               （图片 / GIF / 下载图 / 参考资料都放这里）
  第 8 步会在 article.md 同级生成 article-预览.html 与
  article-预览-公众号正文.html（脚本不预建，按实际文件名输出）。

安全：不覆盖任何已有文件，不删除、不扫描、不联网、不上传。
只用标准库，系统 python3 即可运行。
"""
import argparse
import json
import os
import re
import sys
from datetime import datetime
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parents[1]
ARTICLE_TEMPLATE = SKILL_ROOT / "templates" / "article-template.md"

ARTICLE_SKELETON = """---
title: {title}
date: {now}
tags: [公众号文章]
categories: [公众号文章]
cover: 素材/封面图.jpg
---

（在这里写正文。图片用相对路径引用本文 素材/ 目录里的文件，例如：）

![这段在解释什么](素材/261201-xxx.jpg)

*图：说明文字 · 晚枫自制插图*
"""


def build_article(title, now):
    """优先用完整模板（含小节结构、两种链接格式、Slogan 与参考链接位置）。

    返回 (正文, 模板路径或 None)。模板里 title/date 行替换为实际值，其余原样保留。"""
    if ARTICLE_TEMPLATE.is_file():
        tpl = ARTICLE_TEMPLATE.read_text(encoding="utf-8")
        tpl = re.sub(r"^title:.*$", "title: %s" % title, tpl, count=1,
                     flags=re.MULTILINE)
        tpl = re.sub(r"^date:.*$", "date: %s" % now, tpl, count=1,
                     flags=re.MULTILINE)
        return tpl, ARTICLE_TEMPLATE
    return ARTICLE_SKELETON.format(title=title, now=now), None

ASSET_README = """# 本文素材目录

这篇文章用到的**所有素材都放这里**：代码生成的插图、从网上下载的图、
网页截图、GIF 动图、参考资料（txt / md / pdf / 链接清单）等。

## 文章里怎么引用

用相对路径，不要写绝对路径，也不需要图床 URL：

```markdown
![这段在解释什么](素材/261201-xxx.jpg)

*图：说明文字 · 晚枫自制插图*
```

- 预览页直接读这个目录里的本地文件，能显示出来
- 点「复制到公众号」时，本地图会自动压缩成内嵌图片，随正文一起粘过去
- 外链 http(s) 图片也能用，微信编辑器会自行转存；但本地文件更好管理

## 命名规范

`<YYMMDD>-<主题>-<用途>.jpg`，只用英文中横线，不用中文标点、空格、`% ? # &`。
例：`261201-digital-human-3steps.jpg`

## 注意

- 单张图建议 ≤ 100KB、宽 ≤ 1000px；太大时微信编辑器粘贴可能丢图
- 压不到阈值的图，排版脚本会告警并列出文件名，需要你在公众号编辑器手动拖入
- 封面图（frontmatter 的 `cover`）也放这里；公众号封面要在后台单独上传
- GIF 粘贴后会被拍成首帧静态图，要保留动效请手动插入原 GIF
"""


def make_dir(p):
    try:
        p.mkdir(parents=True)
        return True
    except FileExistsError:
        return False


def main():
    ap = argparse.ArgumentParser(
        description="晚枫写作搭子 · 新建一篇文章的子目录（含 素材/）")
    ap.add_argument("--root", required=True, help="用户指定的根目录 A")
    ap.add_argument("--title", required=True, help="文章短标题，用于目录名")
    ap.add_argument("--date", help="日期前缀 YYMMDD，默认今天")
    ap.add_argument("--slug", help="目录名后半段，默认从标题提取")
    a = ap.parse_args()

    root = Path(a.root).expanduser().resolve()
    date = a.date or datetime.now().strftime("%y%m%d")
    if not re.fullmatch(r"\d{6}", date):
        print(json.dumps({"error": "--date 必须是 6 位 YYMMDD"}, ensure_ascii=False))
        return 1
    slug = a.slug or re.sub(r"[^\w\u4e00-\u9fff-]", "",
                            a.title.replace(" ", "-"))[:24].strip("-")
    slug = slug or "article"

    d = root / ("%s-%s" % (date, slug))
    make_dir(d)
    make_dir(d / "素材")

    created, skipped = [], []

    def put(path, text):
        if path.exists():
            skipped.append(str(path))
            return
        path.write_text(text, encoding="utf-8")
        created.append(str(path))

    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    article_text, tpl_used = build_article(a.title, now)
    put(d / "article.md", article_text)
    put(d / "素材" / "README.md", ASSET_README)

    print(json.dumps({
        "root": str(root),
        "articleDir": str(d),
        "article": str(d / "article.md"),
        "articleTemplate": str(tpl_used) if tpl_used else "builtin-minimal",
        "assetDir": str(d / "素材"),
        "created": created,
        "skipped": skipped,
        "note": "已有文件一律保留，未覆盖任何内容",
    }, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
