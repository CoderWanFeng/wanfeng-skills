# -*- coding: utf-8 -*-
"""晚枫AI贴图 · 小绿书全目录标题字数校验（工作室 src/check_titles.py 的 --root 版）。

公众号小绿书的标题栏最多 20 个字，超了发不出去。本脚本扫 --root 指定的
小绿书根目录（默认当前目录），检查三类标题：

1. 每份发布文案（`发布文案*.txt` / `发布文案.md`）的首行标题
2. 各期 `README.md` 末尾「备选标题」小节里的条目
3. 留档 md 里的「标题（三选一）」/「标题（任选其一）」小节

字数口径：汉字、字母、数字各算 1 字，标点算 1 字，空格不算；
统一按「去掉空格后的字符数」算，>20 即超限。
`【标题】` 这类给人看的文档标记前缀不算字数。
全库口径：任一别处条目超限即整体 exit 1，排查先看失败项属于哪个目录。

跑法：/usr/bin/python3 check_titles.py --root <小绿书根>
"""
import argparse
import io
import json
import os
import re

LIMIT = 20

SKIP_DIRS = {"__pycache__", ".git", ".opencode-index", ".assets", "node_modules"}
# 归档留档，明确不发的小绿书
SKIP_PATHS = ("旧版-v130",)

TITLE_MARKER = "【标题】"
TITLE_SECTIONS = ("## 标题（三选一）", "## 标题（任选其一）", "## 备选标题")
LIST_RE = re.compile(r"^\d+\.\s+(.*)$")


def list_title(line):
    """从 `1. **标题**（注）` / `2. 标题` 里取出标题本身。

    加粗的取 `**` 中间那段，不加粗的整条取（旁边的「（推荐）」「← 已用于纯文本版」这类备注不算标题）。
    """
    m = LIST_RE.match(line.strip())
    if not m:
        return None
    raw = m.group(1).strip()
    if raw.startswith("**"):
        end = raw.find("**", 2)
        if end > 0:
            return raw[2:end].strip()
    return raw


def strip_mark(text):
    """去掉纯文本版首行的 `【标题】` 标记前缀。"""
    if text.startswith(TITLE_MARKER):
        return text[len(TITLE_MARKER):].strip()
    return text.strip()


def char_count(text):
    return len(re.sub(r"\s", "", text))


def read(path):
    return io.open(path, encoding="utf-8").read()


def walk_files(base):
    for dp, dn, fn in os.walk(base):
        dn[:] = [d for d in dn if d not in SKIP_DIRS]
        if any(s in dp for s in SKIP_PATHS):
            continue
        for f in fn:
            yield os.path.join(dp, f)


def check_copy_file(path, base, issues):
    """纯文本版：首行必须是标题。"""
    rel = os.path.relpath(path, base)
    lines = read(path).split("\n")
    first = strip_mark(lines[0] if lines else "")
    if not first:
        issues.append({"file": rel, "where": "首行", "chars": 0,
                       "title": "", "note": "首行没有标题"})
        return
    n = char_count(first)
    if n > LIMIT:
        issues.append({"file": rel, "where": "首行", "chars": n, "title": first})


def check_md_file(path, base, issues):
    """留档 md：抽「标题（三选一）」小节里的每一条。"""
    rel = os.path.relpath(path, base)
    lines = read(path).split("\n")
    in_sec = False
    for l in lines:
        if l.startswith("## "):
            in_sec = l.strip() in TITLE_SECTIONS
            continue
        if not in_sec:
            continue
        m = list_title(l)
        if not m:
            continue
        n = char_count(m)
        if n > LIMIT:
            issues.append({"file": rel, "where": l.strip()[:6], "chars": n, "title": m})


def check_readme(path, base, issues):
    """同期 README：抽「备选标题」小节里的每一条。"""
    rel = os.path.relpath(path, base)
    lines = read(path).split("\n")
    in_sec = False
    for l in lines:
        if l.startswith("## "):
            in_sec = l.strip() == "## 备选标题"
            continue
        if not in_sec:
            continue
        m = list_title(l)
        if not m:
            continue
        n = char_count(m)
        if n > LIMIT:
            issues.append({"file": rel, "where": l.strip()[:6], "chars": n, "title": m})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=os.getcwd(),
                        help="小绿书根目录（内容更新/公众号小绿书/），默认当前目录")
    args = parser.parse_args()
    base = os.path.abspath(args.root)
    assert os.path.isdir(base), "目录不存在：%s" % base

    issues = []
    checked = {"copy": 0, "md": 0, "readme": 0}
    for path in walk_files(base):
        name = os.path.basename(path)
        if name.startswith("发布文案") and name.endswith(".txt"):
            checked["copy"] += 1
            check_copy_file(path, base, issues)
        elif name.startswith("发布文案") and name.endswith(".md"):
            checked["md"] += 1
            check_md_file(path, base, issues)
        elif name == "README.md":
            if "## 备选标题" in read(path):
                checked["readme"] += 1
                check_readme(path, base, issues)

    result = {
        "limit": LIMIT,
        "checked": checked,
        "titles_checked": checked["copy"] + checked["md"] * 3 + checked["readme"] * 3,
        "failed": len(issues),
        "issues": issues,
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))
    if issues:
        raise SystemExit(1)


if __name__ == "__main__":
    main()