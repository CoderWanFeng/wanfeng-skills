#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
晚枫免费 AI 选择器 · 两问分流引擎

新结构（v1.1.0）：两问正交，杜绝「免费工具 / AI 工具」重复
  第 1 问 = 做什么（用途）  use
  第 2 问 = 怎么用（拿法）  way
  分流只看条目字段「用途」+「免费形态」，不按 catalog 文件名理解。
  （三份 catalog 文件名是历史分类，保留不动，避免动数据。）

零依赖（只用标准库）。设计上让 AI 不必脑内记映射表，直接跑脚本拿候选。

资料包（独立于 skill 版本号）：
  main() 出结果后由 resources.attach() 按工具名补「返佣 → 文章 → 视频 → 官方」四级资料，
  pick() 的筛选 / 排序 / 空白组合分支零改动；资料库缺失时优雅降级为空资料包、不崩。

用法：
  python3 pick.py --use 做视频 --way 1
  python3 pick.py --use 写代码 --way 2 --limit 3
  python3 pick.py --use 做视频 --way 3          # 装本机：不限用途，同用途优先
  python3 pick.py --use 随便看看 --way 4
  python3 pick.py --use 做视频 --way 1 --json
"""

import argparse
import json
import re
import sys
from pathlib import Path

# 资料包：同目录 import（安装副本中间态若缺 resources.py，降级为空资料包、不崩）
_SCRIPT_DIR = Path(__file__).resolve().parent
if str(_SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPT_DIR))
try:
    import resources as _res
except Exception:            # noqa: BLE001 - 资料包缺失 / 损坏时照常出卡
    _res = None

# ---------- 第 1 问：做什么（用途）----------
USES = {
    "1": "做视频", "2": "写代码", "3": "写文章",
    "4": "做图片", "5": "做办公", "6": "随便看看",
}
USE_ALIASES = {
    "做视频": ["视频", "剪视频", "短片", "数字人", "口播", "短剧", "生成视频"],
    "写代码": ["代码", "编程", "开发", "写网站", "小程序", "改 bug", "写代码",
               "编辑器", "ide", "cursor", "vscode", "跑批量", "写脚本"],
    "写文章": ["文章", "公众号", "写稿", "文档", "ppt", "简历", "总结", "写文档"],
    "做图片": ["图片", "画图", "出图", "封面", "海报", "抠图", "设计"],
    "做办公": ["办公", "效率", "会议纪要", "表格", "自动化", "agent", "工作流"],
    "随便看看": ["随便", "看看", "不知道", "你推荐", "都行", "有啥"],
}

# ---------- 第 2 问：怎么用（拿法，互斥）----------
WAYS = {
    "1": {"key": "tool", "label": "免费 AI 工具（打开就能用）",
          "forms": {"打开就用", "软件内置免费层", "有免费版（含付费档）", "签到领额度"}},
    "2": {"key": "token", "label": "免费 Token / API（领额度接进自己工具）",
          "forms": {"领 API 额度"}},
    "3": {"key": "local", "label": "免费开源模型（装自己电脑，资料不外传）",
          "forms": {"开源权重本地跑"}},
    "4": {"key": "any", "label": "不限方式，挑好用的就行（可有付费版）",
          "forms": None},
}
WAY_ALIASES = {
    "1": ["打开就用", "打开就能用", "不用配", "不配 key", "不配key", "网页版", "网页",
          "app", "软件", "现成的", "免费工具", "免费 ai 工具", "白嫖", "tool"],
    "2": ["token", "额度", "api", "key", "接进", "编辑器", "脚本", "接口"],
    "3": ["本地", "开源", "装电脑", "断网", "不外传", "隐私", "权重", "local"],
    "4": ["不限", "随便", "好用就行", "付费也行", "你看着办", "any", "都行"],
}

DATA_DATE = "2026-12-07"
EXCLUDE_LIFE = {"已下线（不推）"}
FIELD_LINE = re.compile(r"^-\s*([^：:]+)[：:]\s*(.*)$")
# 晚枫自己写过、并且带本人推广链接的那一档（返佣工具池）
CASHBACK_CATALOG = "catalog-cashback.md"


def parse_file(path):
    entries, h2 = [], ""
    cur = None
    for lineno, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        line = raw.strip()
        if line.startswith("## "):
            h2 = line[3:].strip()
            continue
        if line.startswith("### "):
            if cur:
                entries.append(cur)
            cur = {"name": line[4:].strip(), "h2": h2, "file": path.name,
                   "lineno": lineno, "fields": {}}
            continue
        if cur is None:
            continue
        m = FIELD_LINE.match(line)
        if m:
            cur["fields"][m.group(1).strip()] = m.group(2).strip()
    if cur:
        entries.append(cur)
    return entries


def normalize_use(text, way=None):
    """识别「做什么」。way 已识别时用于兜底：领额度/接编辑器默认归写代码。"""
    t = (text or "").strip()
    if t in USES:
        return USES[t]
    if t in USES.values():
        return t
    low = t.lower()
    for use, words in USE_ALIASES.items():
        if any(w in low for w in words):
            return use
    # 兜底：说了「领额度 / 接进工具」但没说用途，按最成熟的写代码处理
    if way == "2" and any(w in low for w in ("额度", "token", "api", "key", "接进", "白嫖")):
        return "写代码"
    if way == "3" and any(w in low for w in ("本地", "断网", "不外传", "开源")):
        return "本地部署"
    return None


def normalize_way(text):
    t = (text or "").strip().lower()
    if t in WAYS:
        return t
    for k, w in WAYS.items():
        if t in (w["key"], w["label"].lower()):
            return k
    for k, words in WAY_ALIASES.items():
        if any(x in t for x in words):
            return k
    return None


def load_all(ref):
    out = []
    for p in sorted(ref.glob("catalog-*.md")):
        out.extend(parse_file(p))
    return out


def rank(e):
    f = e["fields"]
    return (
        0 if f.get("实测") == "实测" else 1,          # A 层实测优先
        0 if e.get("file") == CASHBACK_CATALOG else 1,  # 晚枫自己写过的返佣工具池排在泛收录之前
        0 if f.get("保质期") == "长期" else 1,        # 能长期用的优先
        0 if f.get("推广链接") != "有" else 1,        # 同档下无推广链接优先
    )


def pick(entries, use, way, limit=3):
    w = WAYS[way]
    forms = w["forms"]
    pool = [e for e in entries if e["fields"].get("保质期") not in EXCLUDE_LIFE]

    # 第 3 类「装自己电脑」是独立诉求，不限第一问用途；同用途的排前面
    if way == "3":
        local = [e for e in pool
                 if e["fields"].get("免费形态") in forms
                 or e["fields"].get("用途") == "本地部署"]
        same = [e for e in local if e["fields"].get("用途") == use]
        rest = [e for e in local if e["fields"].get("用途") != use]
        cand = sorted(same, key=rank) + sorted(rest, key=rank)
        if use == "随便看看":
            note = ""
        elif not same:
            note = (f"「{use}」这个活儿，晚枫没攒下本地跑的专门实测；"
                    "下面是不挑用途的通用本地方案，能不能用你自己判断，我不硬说它适配")
        else:
            note = "装本机的方案不挑用途，同用途的排前面、其余是通用本地方案"
    else:
        cand = [e for e in pool if e["fields"].get("用途") == use]
        if forms is not None:
            cand = [e for e in cand if e["fields"].get("免费形态") in forms]
        cand.sort(key=rank)
        note = ""

    # 「随便看看」：不限用途，2 个长期实测兜底 + 1 个晚枫自己写过的返佣工具（卡数与话术保持 2–3 张）
    if use == "随便看看" and way != "3":
        best = {}
        for e in sorted(pool, key=rank):
            if e["fields"].get("实测") == "实测" and e["fields"].get("保质期") == "长期":
                best.setdefault(e["file"], e)
        # 返佣工具池没有逐个实测记录，按「长期」单独挑 1 个，不跟实测条目抢位置
        cb = [e for e in sorted(pool, key=rank)
              if e["file"] == CASHBACK_CATALOG and e["fields"].get("保质期") == "长期"]
        cand = list(best.values())[:2] + cb[:1]
        note = ("「随便看看」给你 2 个能长期依赖的实测兜底，"
                "外加 1 个晚枫自己写过的返佣工具——那档只写过介绍、没逐个实测")

    # 跨历史池去重：同一工具可能同时收在两份 catalog（如 LiblibAI 在 A/B 池各一条），
    # 「不限方式」这一档会同时露出两张几乎同名的卡。按主名比对，只留 rank 靠前的一条。
    seen, deduped = set(), []
    for e in cand:
        key = re.split(r"[/（(]", e["name"])[0].strip().lower()
        key = re.sub(r"[\s·\-_]+", "", key)
        if key in seen:
            continue
        seen.add(key)
        deduped.append(e)
    cand = deduped

    picked = cand[:limit]
    # 返佣工具池至少露 1 个：这一档全是晚枫自己写过的，不占名额就等于没加进来
    if not any(e["file"] == CASHBACK_CATALOG for e in picked):
        extra = next((e for e in cand if e["file"] == CASHBACK_CATALOG), None)
        if extra is not None and limit >= 2:
            picked = picked[:limit - 1] + [extra]
    cards = [{
        "name": e["name"],
        "source": "✅ 晚枫实测" if e["fields"].get("实测") == "实测" else "📋 导航站收录（未实测）",
        "life": e["fields"].get("保质期", ""),
        "form": e["fields"].get("免费形态", ""),
        "use": e["fields"].get("用途", ""),
        "evidence": e["fields"].get("证据", ""),
        "promo": e["fields"].get("推广链接", "无") == "有",
        "pitfall": e["fields"].get("坑", ""),
        "first_step": e["fields"].get("上手", ""),
        "recheck": e["fields"].get("复核", ""),
        "catalog": e["file"],
    } for e in picked]

    has_expiring = any(c["life"] == "有到期日" for c in cards)
    promo_idx = [i + 1 for i, c in enumerate(cards) if c["promo"]]

    # 空白组合：不硬凑，给换路建议
    alternatives = []
    if not cards:
        if way in ("2", "3"):
            alternatives.append(f"换第 2 问的「1 免费 AI 工具」：{use} 这一档晚枫攒得最多")
        if way == "2" and use in ("写文章", "做办公"):
            alternatives.append("换第 2 问的「4 不限方式」：不挑拿法，按用途给能长期用的")
        if way == "3" and use in ("做视频", "写文章"):
            alternatives.append("换第 2 问的「4 不限方式」：本地跑这个活儿晚枫没攒下实测记录")
        alternatives.append("或换第 1 问：写代码 / 做视频 这两类晚枫攒得最多（想装本机直接选第 2 问的 3）")
        note = "这个组合晚枫没攒下实测记录，不硬凑、不编；给你两条换路"

    return {
        "ok": True,
        "data_date": DATA_DATE,
        "question1": {"label": "做什么", "value": use},
        "question2": {"label": "怎么用", "value": w["label"], "key": w["key"]},
        "total_candidates": len(cand),
        "cards": cards,
        "note": note,
        "disclosure": {
            "promo_indices": promo_idx,
            "text": ("上面第 %s 条是晚枫的推广链接，带邀请参数；你点不点价格都一样，"
                     "直接去官网搜名字也行。" % "、".join(map(str, promo_idx))) if promo_idx else "",
        },
        "expiry_warning": {
            "hit": has_expiring,
            "text": ("带「有到期日」的那几条是赠品 / 限免，随时可能停，数据基准日 %s，"
                     "领之前以官方页面当日显示为准。" % DATA_DATE) if has_expiring else "",
        },
        "alternatives": alternatives,
    }


def main():
    ap = argparse.ArgumentParser(description="两问分流引擎（做什么 × 怎么用）")
    default_ref = Path(__file__).resolve().parent.parent / "references"
    ap.add_argument("--dir", default=str(default_ref), help="references 目录")
    ap.add_argument("--use", required=True, help="做什么：1-6 / 用途名 / 人话")
    ap.add_argument("--way", required=True, help="怎么用：1-4 / 名称 / 人话")
    ap.add_argument("--limit", type=int, default=3, help="给几张卡，默认 3")
    ap.add_argument("--json", action="store_true", help="输出 JSON")
    args = ap.parse_args()

    way = normalize_way(args.way)
    if not way:
        print("无法识别「怎么用」，请用 1-4 或直接说拿法", file=sys.stderr)
        return 2
    use = normalize_use(args.use, way)
    if not use:
        print("无法识别「做什么」，请用 1-6 或直接说用途", file=sys.stderr)
        return 2

    ref = Path(args.dir)
    if not ref.is_dir():
        print(f"找不到 references：{ref}", file=sys.stderr)
        return 2
    result = pick(load_all(ref), use, way, args.limit)

    # 资料包在推荐结果出来后附加，不改变 pick() 的入选顺序与空白组合分支
    if _res is not None:
        result = _res.attach(result, _res.load_resources(ref))

    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0

    print(f"=== {result['question1']['value']} × {result['question2']['value']} ===")
    print(f"候选 {result['total_candidates']} 条，给 {len(result['cards'])} 张卡"
          f"（数据基准日 {result['data_date']}）")
    if result["note"]:
        print("说明：", result["note"])
    for i, c in enumerate(result["cards"], 1):
        star = "⭐ " if i == 1 else ""
        print(f"\n【{i}】{star}{c['name']} · {c['source']} · {c['life']}")
        print(f"    免费形态：{c['form']}")
        print(f"    上手：{c['first_step']}")
        print(f"    ⚠️ 短板：{c['pitfall']}")
        print(f"    📖 {c['evidence']}")
        if c["promo"]:
            print("    💡 含推广参数（需披露）")
        # 📦 资料包：四级分组、返佣置顶、空的级整段不显示、四级全空跳过整段
        res = c.get("resources") or {}
        if any(res.get(lv) for lv in ("返佣", "文章", "视频", "官方")):
            print("    📦 资料包（返佣 → 文章 → 视频 → 官方）：")
            for lv in ("返佣", "文章", "视频", "官方"):
                items = res.get(lv) or []
                if not items:
                    continue
                print(f"      · {lv}：")
                for e in items:
                    line = f"        - [{e['title']}]({e['url']})"
                    if lv == "返佣":
                        line += f" —— {e['disclosure']}"
                    print(line)
    if result["disclosure"]["text"]:
        print("\n" + result["disclosure"]["text"])
    if result["expiry_warning"]["hit"]:
        print(result["expiry_warning"]["text"])
    if result["alternatives"]:
        print("\n这个组合没候选，换路建议：")
        for a in result["alternatives"]:
            print("  -", a)
    return 0


if __name__ == "__main__":
    sys.exit(main())
