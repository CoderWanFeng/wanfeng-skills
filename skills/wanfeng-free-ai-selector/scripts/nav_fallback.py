#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
晚枫免费 AI 选择器 · 导航站兜底候选抽取

从自有 AI 导航站的 tools.js（662 条 / 15 类）里，按用途抽出**尚未被三份 catalog 收录**的
条目，自动打上「仅收录」标记与推广链接提示，供 B 层兜底使用。

设计原则：
  - 只做「抽候选」，不自动写回 catalog（新增条目必须人工补《证据》和「坑」）
  - 数据源找不到时优雅降级：不崩、退出码 0、明确提示改用内置兜底
  - 零依赖（标准库）；不联网；不写任何绝对路径到输出

用法：
  python3 nav_fallback.py --use 做视频 --limit 6
  python3 nav_fallback.py --data /path/to/tools.js --md
  python3 nav_fallback.py --json
"""

import argparse
import json
import os
import re
import sys
from pathlib import Path

# 导航站 15 类 → 本 skill 的 6 个用途
CATEGORY_MAP = {
    "AI编程": "写代码",
    "AI视频": "做视频",
    "AI音频": "做视频",      # 音频类暂归到做视频，输出里会标注需人工确认
    "AI绘画": "做图片",
    "AI设计": "做图片",
    "AI对话": "写文章",
    "AI搜索": "写文章",
    "AI营销": "写文章",
    "AI学习": "写文章",
    "AI办公": "做办公",
    "AI效率工具": "做办公",
    "AI开源项目": "本地部署",
}
SKIP_CATEGORIES = {"上新", "赞助推广"}

# 带推广/邀请参数的 URL 特征（命中就要在对话里披露）
PROMO_PAT = re.compile(
    r"cgref\.cn|inviteCode|invitation_code|referral|[?&]code=|utm=cg|"
    r"utm_source=copy_link|utm_medium=code_fission|ad_channel", re.I)

CAT_RE = re.compile(r"category:\s*'([^']+)'")
ITEM_RE = re.compile(
    r"\{\s*name:\s*'([^']*)'\s*,\s*url:\s*'([^']*)'\s*,\s*desc:\s*'([^']*)'")

DEFAULT_CANDIDATES = [
    Path.home() / "晚枫工作室/code/个人网站/ai-nav/src/data/tools.js",
    Path.home() / ".workbuddy/skills/wanfeng-free-ai-selector/data/tools.js",
    Path.cwd() / "ai-nav/src/data/tools.js",
    Path.cwd() / "tools.js",
]


def norm(s):
    return re.sub(r"[\s\-_（）()·]", "", s).lower()


def load_known_names(ref_dir):
    """读三份 catalog，收集已收录的条目名（归一化），用于差集。"""
    known = set()
    for p in sorted(Path(ref_dir).glob("catalog-*.md")):
        for line in p.read_text(encoding="utf-8").splitlines():
            if line.startswith("### "):
                # 组合条目用 / 分隔，拆开逐个登记
                for part in line[4:].split("/"):
                    known.add(norm(part.strip()))
    return known


def parse_tools(path):
    """返回 [{category, use, name, url, desc, promo}]。"""
    text = path.read_text(encoding="utf-8")
    items, current_cat = [], None
    for line in text.splitlines():
        m = CAT_RE.search(line)
        if m:
            current_cat = m.group(1).strip()
            continue
        if not current_cat or current_cat in SKIP_CATEGORIES:
            continue
        for im in ITEM_RE.finditer(line):
            name, url, desc = (x.strip() for x in im.groups())
            if not name or not url:
                continue
            items.append({
                "category": current_cat,
                "use": CATEGORY_MAP.get(current_cat, "做办公"),
                "name": name,
                "url": url,
                "desc": desc,
                "promo": bool(PROMO_PAT.search(url)),
                "need_review": current_cat == "AI音频",
            })
    return items


def find_data(explicit):
    if explicit:
        p = Path(explicit).expanduser()
        return p if p.is_file() else None
    env = os.environ.get("AI_NAV_TOOLS")
    if env and Path(env).expanduser().is_file():
        return Path(env).expanduser()
    for p in DEFAULT_CANDIDATES:
        if p.is_file():
            return p
    return None


def as_md(items):
    out = ["# 导航站兜底候选（自动生成，全部标记「仅收录」）", "",
           "> 由 `nav_fallback.py` 从 ai-nav `tools.js` 抽出，**尚未写回 catalog**。",
           "> 每条使用前必须人工补 `- 证据` / `- 坑` / `- 上手`，并保留「仅收录」标记。", ""]
    for i in items:
        out += [
            f"### {i['name']}",
            f"- 用途：{i['use']}" + ("（音频类，请人工确认用途）" if i["need_review"] else ""),
            "- 免费形态：有免费版（含付费档）",
            "- 保质期：有到期日",
            "- 实测：仅收录",
            "- 证据：导航站「" + i["category"] + "」类收录（晚枫未实测）",
            "- 推广链接：" + ("有" if i["promo"] else "无"),
            "- 坑：免费范围以官方页面当日为准，晚枫未实测",
            f"- 上手：打开 {i['url']} 先看免费档能做什么",
            "- 复核：见数据基准日",
            "",
        ]
        if i["promo"]:
            out += ["> 💡 该链接带推广参数，对话输出时必须披露「点不点价格都一样」。", ""]
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser(description="从 ai-nav tools.js 抽兜底候选")
    ap.add_argument("--data", help="tools.js 路径；不给则探测（也可用 AI_NAV_TOOLS 环境变量）")
    ap.add_argument("--dir", help="references 目录，用于排除已收录条目")
    ap.add_argument("--use", choices=sorted(set(CATEGORY_MAP.values())),
                    help="只抽这个用途")
    ap.add_argument("--limit", type=int, default=10)
    ap.add_argument("--no-exclude-known", action="store_true", help="不做已收录差集")
    ap.add_argument("--md", action="store_true", help="输出可粘进 catalog 的 Markdown 片段")
    ap.add_argument("--json", action="store_true", help="输出 JSON（默认）")
    args = ap.parse_args()

    ref = args.dir or str(Path(__file__).resolve().parent.parent / "references")
    data = find_data(args.data)

    if not data:
        msg = {
            "ok": False,
            "reason": "未找到 ai-nav tools.js",
            "hint": "用 --data 指定路径，或设置 AI_NAV_TOOLS 环境变量；"
                    "找不到时请直接使用 references/catalog-*.md 里的内置兜底条目，不要硬编候选。",
            "items": [],
        }
        print(json.dumps(msg, ensure_ascii=False, indent=2) if not args.md
              else "> ⚠️ " + msg["reason"] + "。" + msg["hint"])
        return 0  # 优雅降级：不崩、不算失败

    items = parse_tools(data)
    known = set() if args.no_exclude_known else load_known_names(ref)
    if known:
        items = [i for i in items if norm(i["name"]) not in known]
    if args.use:
        items = [i for i in items if i["use"] == args.use]
    items = items[: args.limit]

    if args.md:
        print(as_md(items))
    else:
        # 输出里不写真实用户主目录的绝对路径（隐私红线），只留文件名 + ~ 相对提示
        home = str(Path.home())
        safe_dir = str(data.parent).replace(home, "~")
        print(json.dumps({
            "ok": True,
            "source": str(data.name),
            "source_dir": safe_dir,
            "total_after_filter": len(items),
            "excluded_known": len(known) > 0,
            "items": items,
        }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
