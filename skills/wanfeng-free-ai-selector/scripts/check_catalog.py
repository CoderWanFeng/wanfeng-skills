#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
晚枫免费 AI 选择器 · 推荐池自检

逐条校验 references/catalog-*.md 的字段完整性、枚举合法性、标注一致性与隐私红线。
零依赖（只用标准库）。改完 catalog 跑一次，全绿才算改完。

用法：
  python3 check_catalog.py                     # 检查默认 references/
  python3 check_catalog.py --dir ../references
  python3 check_catalog.py --json             # 机器可读输出
"""

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path
from pick import ELIGIBILITY_TAGS, parse_date

FIELDS = ("用途", "免费形态", "保质期", "实测", "证据", "推广链接", "坑", "上手")

ENUM = {
    "用途": {"写代码", "做视频", "做图片", "写文章", "做办公", "本地部署"},
    "免费形态": {
        "打开就用", "软件内置免费层", "签到领额度", "领 API 额度",
        "开源权重本地跑", "有免费版（含付费档）", "付费为主（有试用）",
    },
    "保质期": {"长期", "有到期日", "已下线（不推）"},
    "实测": {"实测", "仅收录"},
    "推广链接": {"有", "无"},
}

# 对话里绝不能出现的本地路径特征（隐私红线）
# /Users/ /home/ 前面必须不是域名或路径字符，否则 https://www.scnet.cn/home/subject/... 这类正常网址会被误判成本地路径
PRIVATE_PATH_PAT = re.compile(
    r"(?<![A-Za-z0-9.\-])/Users/|(?<![A-Za-z0-9.\-])/home/|C:\\|file://", re.I
)
# 「仅收录」条目里不许出现暗示自己测过的措辞
TESTED_WORDS = ("实测过", "亲测", "我测过", "实测验证")
# 证据里不许夹带内部资料编号（隐私红线）：给外人看的东西只能是公开《标题》或链接
# 「导航站收录」这种来源说明可以留，但「视频台账 1-免费AI 32」「总索引 007」不行
INTERNAL_REF_PAT = re.compile(r"台账|总索引|口播稿|选题台账|\d-免费AI|\d-AI工具|视频台账")

FIELD_LINE = re.compile(r"^-\s*([^：:]+)[：:]\s*(.*)$")


def parse_file(path):
    """返回 (entries, errors)。entries 每项含 name/headding/fields。"""
    errors = []
    entries = []
    h2 = ""
    cur = None

    for lineno, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        line = raw.strip()
        if line.startswith("## "):
            h2 = line[3:].strip()
            continue
        if line.startswith("### "):
            if cur:
                entries.append(cur)
            cur = {"name": line[4:].strip(), "h2": h2,
                   "lineno": lineno, "fields": {}, "file": path.name}
            continue
        if cur is None:
            continue
        m = FIELD_LINE.match(line)
        if m:
            key, val = m.group(1).strip(), m.group(2).strip()
            if key in cur["fields"]:
                errors.append(f"{path.name}:{lineno} 字段重复：{key}")
            cur["fields"][key] = val

    if cur:
        entries.append(cur)
    return entries, errors


def check(entries):
    errors, warns = [], []

    for e in entries:
        loc = f"{e['file']}:{e['lineno']} [{e['name']}]"
        f = e["fields"]

        # 1) 必填字段
        for k in FIELDS:
            if k not in f or not f[k]:
                errors.append(f"{loc} 缺字段「{k}」")
        if "用途" in f and f["用途"] not in ENUM["用途"]:
            errors.append(f"{loc} 用途值非法：{f['用途']}")
        for k in ("免费形态", "保质期", "实测", "推广链接"):
            if k in f and f[k] not in ENUM[k]:
                errors.append(f"{loc} {k} 值非法：{f[k]}")

        # 2) 有到期日必须给复核日期（允许日期后跟一句说明）
        if f.get("保质期") == "有到期日":
            if not f.get("复核"):
                errors.append(f"{loc} 保质期=有到期日，必须写「- 复核：」")
            elif f["复核"] != "无" and parse_date(f["复核"]) is None:
                errors.append(f"{loc} 复核须以 YYYY-MM-DD 开头（可跟说明），或写「无」：{f['复核']}")

        # 扩展字段仅在相关活动中使用；复核日、截止日、资格不是同一个概念。
        for key in ("开始", "截止", "更新"):
            if key in f and parse_date(f[key]) is None:
                errors.append(f"{loc} {key}须为有效 YYYY-MM-DD（可跟说明）")
        start, end = parse_date(f.get("开始")), parse_date(f.get("截止"))
        if start and end and start > end:
            errors.append(f"{loc} 开始晚于截止")
        if "推荐状态" in f and f["推荐状态"] not in {"正常", "待复核"}:
            errors.append(f"{loc} 推荐状态非法")
        if f.get("资格标签"):
            tags = set(f["资格标签"].split("|"))
            if not tags.issubset(ELIGIBILITY_TAGS) or not f.get("适用条件"):
                errors.append(f"{loc} 资格标签非法或缺适用条件")
        if "适用方式" in f and not set(f["适用方式"].split("|")).issubset({"1", "2", "3", "4"}):
            errors.append(f"{loc} 适用方式须为 1–4，以 | 分隔")
        for key in ("适用条件", "免费说明", "计费提醒"):
            if PRIVATE_PATH_PAT.search(f.get(key, "")) or INTERNAL_REF_PAT.search(f.get(key, "")):
                errors.append(f"{loc} {key}命中隐私红线")

        # 3) 已下线只准落在避坑区，且不能作为推荐项
        if f.get("保质期") == "已下线（不推）":
            if "避坑" not in e["h2"]:
                errors.append(f"{loc} 已下线条目必须放在「避坑区」，当前在「{e['h2']}」")

        # 4) 仅收录不许暗示实测过
        if f.get("实测") == "仅收录":
            blob = " ".join(f.get(k, "") for k in ("证据", "上手", "坑"))
            for w in TESTED_WORDS:
                if w in blob:
                    errors.append(f"{loc} 标了「仅收录」却出现「{w}」")

        # 5) 证据必须存在、且不含本地绝对路径 / 内部资料编号
        #    实测层必须能指到一篇公开文章/视频；仅收录层允许「导航站收录」这类来源说明，
        #    但「视频台账 X-免费AI YY」「总索引 007 口播稿」这类内部编号一律不许出现在证据里
        #    ——证据是要念给外人听的，只能给公开《标题》或链接
        ev = f.get("证据", "")
        if ev:
            if PRIVATE_PATH_PAT.search(ev):
                errors.append(f"{loc} 证据里出现本地绝对路径（隐私红线）：{ev}")
            if INTERNAL_REF_PAT.search(ev):
                errors.append(f"{loc} 证据里夹带内部资料编号（隐私红线），只留《公开标题》或链接：{ev}")
            public = ("《" in ev) or ("http" in ev)
            source_note = any(k in ev for k in ("导航站", "比价站", "收录"))
            if f.get("实测") == "实测" and not public:
                errors.append(f"{loc} 标了「实测」，证据必须含《公开标题》或链接：{ev}")
            elif f.get("实测") == "仅收录" and not (public or source_note):
                warns.append(f"{loc} 证据既不是公开来源也不是收录说明：{ev}")

        # 6) 坑 / 上手不许写成占位
        for k in ("坑", "上手"):
            v = f.get(k, "")
            if v and (v in {"无", "-", "待补", "TODO"} or len(v) < 6):
                warns.append(f"{loc} 「{k}」太短或像占位：{v}")

    # 7) 同一份 catalog 内同名重复才告警；跨 catalog 重叠（①/② 池本来就会重叠）是设计允许的
    names = Counter((e["file"], e["name"]) for e in entries)
    for (fname, name), n in names.items():
        if n > 1:
            warns.append(f"{fname} 内条目名重复 {n} 次：{name}（跨用途重复请确认是否有必要）")

    return errors, warns


def main():
    ap = argparse.ArgumentParser(description="推荐池 catalog 自检")
    default_dir = Path(__file__).resolve().parent.parent / "references"
    ap.add_argument("--dir", default=str(default_dir), help="references 目录")
    ap.add_argument("--json", action="store_true", help="输出 JSON")
    args = ap.parse_args()

    ref = Path(args.dir)
    files = sorted(ref.glob("catalog-*.md"))
    if not files:
        print(f"没找到 catalog-*.md：{ref}", file=sys.stderr)
        return 2

    all_entries, parse_errors = [], []
    for p in files:
        entries, errs = parse_file(p)
        all_entries.extend(entries)
        parse_errors.extend(errs)

    errors, warns = check(all_entries)
    errors = parse_errors + errors

    stats = {
        "files": [p.name for p in files],
        "entries": len(all_entries),
        "tested": sum(1 for e in all_entries if e["fields"].get("实测") == "实测"),
        "catalogued_only": sum(1 for e in all_entries if e["fields"].get("实测") == "仅收录"),
        "expired": sum(1 for e in all_entries if e["fields"].get("保质期") == "已下线（不推）"),
        "by_use": dict(Counter(e["fields"].get("用途", "?") for e in all_entries)),
        "errors": errors,
        "warnings": warns,
    }

    if args.json:
        print(json.dumps(stats, ensure_ascii=False, indent=2))
    else:
        print("=== 晚枫免费 AI 选择器 · 推荐池自检 ===")
        for p in files:
            print(f"  {p.name}")
        print(f"\n条目 {stats['entries']} 条 | 实测 {stats['tested']} | 仅收录 {stats['catalogued_only']}"
              f" | 已下线(避坑) {stats['expired']}")
        print("按用途：", " / ".join(f"{k} {v}" for k, v in sorted(stats["by_use"].items())))
        if warns:
            print(f"\n⚠️ 警告 {len(warns)} 条：")
            for w in warns:
                print("  -", w)
        if errors:
            print(f"\n❌ 错误 {len(errors)} 条：")
            for e in errors:
                print("  -", e)
            print("\nFAIL：改完 catalog 必须全绿。")
            return 1
        print("\n✅ PASS：字段、枚举、标注、隐私红线全部通过。")
        return 0

    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
