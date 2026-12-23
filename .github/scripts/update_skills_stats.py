#!/usr/bin/env python3
"""刷新 docs/skills-stats.json：抓取 skills.sh 仓库页的 total installs。

背景：wanfeng-skills 不在 PyPI / npm，没有现成的 shields.io 下载量端点。
口径取 skills.sh 的安装量（README 推荐 `npx skills add` 安装，skills.sh 页面自带
`N total installs`）。脚本由 GitHub Action 每天跑一次，README 用 shields.io 的
dynamic/json 徽章读本文件。
"""
import datetime
import json
import re
import sys
import urllib.request
from pathlib import Path

PAGE = "https://www.skills.sh/coderwanfeng/wanfeng-skills"
OUT = Path(__file__).resolve().parents[2] / "docs" / "skills-stats.json"
# 页面 HTML 形如：<span ...>55<!-- --> total installs</span>
PATTERN = re.compile(r"(\d[\d,]*)\s*(?:<!--\s*-->)?\s*total installs")


def fetch_total() -> int:
    req = urllib.request.Request(
        PAGE, headers={"User-Agent": "Mozilla/5.0 (compatible; wanfeng-skills stats bot)"}
    )
    html = urllib.request.urlopen(req, timeout=30).read().decode("utf-8", "ignore")
    m = PATTERN.search(html)
    if not m:
        raise ValueError(f"未在 {PAGE} 找到 total installs")
    return int(m.group(1).replace(",", ""))


def main() -> int:
    try:
        total = fetch_total()
    except Exception as e:
        print(f"[FAIL] {e}", file=sys.stderr)
        return 1
    data = {
        "total": total,
        "updated_at": datetime.date.today().isoformat(),
        "source": PAGE,
    }
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(OUT.read_text(encoding="utf-8"), end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
