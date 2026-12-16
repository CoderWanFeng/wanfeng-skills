#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""晚枫 AI 带货视频 · 商品信息卡 / 口播稿校验。

用法：
  python3 check_sales.py --card 商品信息卡.md [--script 口播稿.md]
  python3 check_sales.py --card 商品信息卡.md --script 口播稿.md --seconds 24.6 --rate 5

退出码：0 = 无 FAIL（可渲染 / 可交付）；1 = 有 FAIL（阻断）。
只用标准库，系统 python3 即可运行。

字数口径：
  成片 24.6s；--rate 5 是硬上限（FAIL 阈值，125 字），
  自然语速（macOS say -v Tingting 约 3.3 字/秒）在 24.6s 内只能念约 81 字，
  超过就由配音脚本自动提速，故按自然语速出 WARN，建议砍到该字数以内。
  单句推荐 ≤12 字；超过 16 字必拆。

注意：单字「最」不自动判 FAIL——「最亮那档」「最近」是客观描述，
不是广告法意义上的绝对化用语。词表只收明确的违规词组。
"""
import argparse
import re
import sys
from pathlib import Path

# ---- 词表 ----
ABSOLUTE = [
    "最好", "最佳", "最优", "最强", "最便宜", "最低价", "最划算", "全网最低",
    "史上最低", "历史最低", "最低价", "最高级", "行业第一", "销量第一",
    "全网第一", "第一名", "首选", "顶级", "极品", "绝对", "唯一", "独家",
    "国家级", "世界级", "冠军", "王牌", "史无前例", "前无古人",
    "100%", "百分百", "永久", "终身", "零风险", "无条件",
]
EFFECT = [
    "包治", "根治", "治愈", "疗效", "消炎", "降血压", "防癌", "抗癌",
    "医用", "药监认证", "医生推荐", "医院同款", "三天见效", "一夜见效",
    "立竿见影", "稳赚", "保本", "必涨", "零亏损", "躺赚",
    "保证上岸", "保证录取", "保证通过", "用了就瘦",
]
URGENCY = [
    "仅剩", "马上抢完", "再不买就没了", "错过等一年", "万人疯抢",
    "全网断货", "手慢无", "抓紧抢", "全网最低价", "史上最低价",
]
# 类目红线：只判断「类目」字段，不全文扫，避免「保险箱」这类误伤
CATEGORY_RED = [
    "药品", "处方药", "医疗器械", "保健食品", "医美", "医疗服务",
    "减肥", "壮阳", "金融理财", "投资理财", "贷款", "保险经纪",
    "法律咨询", "法律服务", "烟草", "电子烟",
]

LEVELS = {"OK": 0, "WARN": 1, "FAIL": 2}
NATURAL_RATE = 3.3      # macOS say -v Tingting 默认语速约 3.3 汉字/秒（实测）
results = []


def add(level, msg):
    results.append((level, msg))


def cn_count(s):
    return len(re.findall(r"[\u4e00-\u9fff]", s))


def clean(text):
    """剥 frontmatter / HTML 注释 / Markdown 装饰 / 表格分隔线。"""
    text = re.sub(r"^---\s*\n.*?\n---\s*\n", "", text, flags=re.S)
    text = re.sub(r"<!--[\s\S]*?-->", "", text)
    out = []
    for line in text.splitlines():
        if re.match(r"^\s*\|[\s\-:|]+\|\s*$", line):  # 表格分隔行
            continue
        if re.match(r"^\s*#{1,6}\s", line):            # 标题
            continue
        line = re.sub(r"[*_`>#]", "", line)
        out.append(line)
    return "\n".join(out)


def section(text, title):
    # 小节标题常带括号后缀（如「三、核心卖点（3 条…）」），只做前缀匹配
    m = re.search(
        r"^##\s*" + re.escape(title) + r"[^\n]*\n([\s\S]*?)(?=^##\s|\Z)",
        text, flags=re.M,
    )
    return m.group(1) if m else ""


def kv(sec):
    """取两列表格的前两列，返回 dict。"""
    out = {}
    for line in sec.splitlines():
        m = re.match(r"^\|\s*([^|]+?)\s*\|\s*([^|]*?)\s*\|", line)
        if not m:
            continue
        k, v = m.group(1).strip(), m.group(2).strip()
        if k in ("字段", "事实", "用途", "项") or set(k) <= set("-: "):
            continue
        out[k] = v
    return out


def rows3(sec):
    rows = []
    for line in sec.splitlines():
        m = re.match(r"^\|\s*([^|]*?)\s*\|\s*([^|]*?)\s*\|\s*([^|]*?)\s*\|", line)
        if not m:
            continue
        a, b, c = (x.strip() for x in m.groups())
        if a in ("事实", "") or set(a) <= set("-: "):
            continue
        rows.append((a, b, c))
    return rows


def scan_words(text, label):
    for group, words in (
        ("绝对化/极限用语", ABSOLUTE),
        ("无依据功效或结果承诺", EFFECT),
        ("虚假紧迫", URGENCY),
    ):
        hits = sorted({w for w in words if w in text})
        if hits:
            add("FAIL", f"{label}命中{group}：{'、'.join(hits)}")


def check_card(path):
    if not path.exists():
        add("FAIL", f"商品信息卡不存在：{path}")
        return
    text = path.read_text(encoding="utf-8", errors="replace")

    basic = kv(section(text, "一、基本信息"))
    crowd = kv(section(text, "五、人群"))
    facts = rows3(section(text, "二、其他事实与依据"))
    assets = kv(section(text, "四、素材清单"))

    # 必填 3 项
    for k in ("商品名", "类目"):
        v = basic.get(k, "")
        if not v:
            add("FAIL", f"商品信息卡缺必填项：{k}")
        else:
            add("OK", f"{k}：{v[:40]}")
    cat = basic.get("类目", "")
    red = [w for w in CATEGORY_RED if w in cat]
    if red:
        add("FAIL", f"类目命中红线（{'、'.join(red)}），本 Skill 不接")
    elif cat:
        add("OK", "类目未命中红线")

    # 价格与依据
    price = basic.get("当前价", "")
    if not price.strip():
        add("WARN", "当前价未填——片里不许出现任何价格数字，场景 7 需换内容")
    elif not re.search(r"\d", price):
        add("WARN", f"当前价不是数字：{price[:30]}")
    else:
        miss = [k for k in ("价格来源", "价格查看时间") if not basic.get(k, "").strip()]
        if miss:
            add("FAIL", f"片里要念价格，但缺依据：{'、'.join(miss)}")
        else:
            add("OK", f"当前价 {price[:20]} 有来源与查看时间")

    promo = basic.get("优惠条件", "")
    if promo.strip():
        miss = [k for k in ("优惠来源", "优惠查看时间") if not basic.get(k, "").strip()]
        if miss:
            add("FAIL", f"写了优惠条件，但缺依据：{'、'.join(miss)}")
        else:
            add("OK", "优惠条件有来源与查看时间")

    # 其他带数字的事实
    weak = [a for a, b, c in facts if re.search(r"\d", a) and (not b or not c)]
    if weak:
        add("WARN", f"{len(weak)} 条带数字的事实缺来源/时间，片里不要念：{weak[0][:34]}")

    # 卖点 / 素材 / 人群
    sells = [l for l in section(text, "三、核心卖点").splitlines()
             if re.match(r"^\s*\d+\.\s+\S", l)]
    if len(sells) < 3:
        add("WARN", f"核心卖点只有 {len(sells)} 条，建议 3 条（每条配一张图）")
    else:
        add("OK", f"核心卖点 {len(sells)} 条")

    n_assets = len([v for v in assets.values() if v.strip()])
    if n_assets < 3:
        add("WARN", f"素材清单只有 {n_assets} 张，建议 ≥3 张（主图/细节图/场景图）")
    else:
        add("OK", f"素材 {n_assets} 张")

    for k in ("适合谁", "不适合谁"):
        if not crowd.get(k, "").strip():
            add("FAIL", f"人群缺「{k}」——不许省，这是场景 8 的内容来源")
        else:
            add("OK", f"{k}：{crowd[k][:40]}")

    # 只扫「会进片子」的内容，不扫填写说明
    # （说明里可能出现「唯一事实源」这类词，属误报）
    content = "\n".join(
        [v for v in basic.values()]
        + [v for v in crowd.values()]
        + sells
        + [a for a, _, _ in facts]
    )
    scan_words(content, "商品信息卡")


def check_script(path, seconds, rate):
    if not path.exists():
        add("FAIL", f"口播稿不存在：{path}")
        return
    raw = path.read_text(encoding="utf-8", errors="replace")
    body = clean(raw)
    lines = [l.strip() for l in body.splitlines() if l.strip()]

    limit = int(seconds * rate)
    natural = int(seconds * NATURAL_RATE)
    n = cn_count(body)
    if n == 0:
        add("FAIL", "口播稿没有汉字，检查是否被注释或格式问题吞掉")
    elif n > limit:
        add("FAIL", f"口播稿 {n} 汉字，超过 {seconds:g}s×{rate:g}字/秒 = {limit} 字硬上限；回 S3 砍稿，别指望加速硬塞")
    else:
        add("OK", f"口播稿 {n} 汉字 ≤ {limit} 字硬上限")
        if n > natural:
            add("WARN", f"口播稿 {n} 汉字 > 自然语速 {seconds:g}s×{NATURAL_RATE:g}字/秒 = {natural} 字；"
                        f"配音会自动提速并可能串场，建议砍到 ≤{natural} 字")

    if len(lines) != 9:
        add("WARN", f"口播稿 {len(lines)} 句，标准是 9 句对应 9 场景")
    else:
        add("OK", "9 句对应 9 场景")

    long16 = [(i + 1, cn_count(l)) for i, l in enumerate(lines) if cn_count(l) > 16]
    long12 = [(i + 1, cn_count(l)) for i, l in enumerate(lines) if 12 < cn_count(l) <= 16]
    if long16:
        add("WARN", f"{len(long16)} 句超过 16 字（如第 {long16[0][0]} 句 {long16[0][1]} 字），"
                    f"场景窗口放不下，必须拆短（推荐单句 ≤12 字）")
    elif long12:
        add("WARN", f"{len(long12)} 句超过 12 字（如第 {long12[0][0]} 句 {long12[0][1]} 字），建议拆短")
    else:
        add("OK", "单句均 ≤12 字")

    scan_words(body, "口播稿")


def main():
    ap = argparse.ArgumentParser(description="晚枫 AI 带货视频 · 商品卡/口播稿校验")
    ap.add_argument("--card", required=True, help="商品信息卡 .md 路径")
    ap.add_argument("--script", help="口播稿 .md 路径（可选）")
    ap.add_argument("--seconds", type=float, default=24.6, help="成片秒数，默认 24.6")
    ap.add_argument("--rate", type=float, default=5.0, help="硬上限语速 汉字/秒，默认 5")
    a = ap.parse_args()

    card, script = Path(a.card).expanduser(), Path(a.script).expanduser() if a.script else None
    print("=== 晚枫 AI 带货视频 · 校验 ===")
    print(f"商品卡：{card}")
    print(f"口播稿：{script if script else '（未提供，只校验商品卡）'}")
    print("-" * 46)

    check_card(card)
    if script:
        check_script(script, a.seconds, a.rate)

    for lvl, msg in results:
        print(f"[{lvl}] {msg}")
    print("-" * 46)

    n_fail = sum(1 for l, _ in results if l == "FAIL")
    n_warn = sum(1 for l, _ in results if l == "WARN")
    if n_fail:
        print(f"结论：{n_fail} 项 FAIL / {n_warn} 项 WARN —— 禁止渲染与交付，逐条改完重跑")
        return 1
    if n_warn:
        print(f"结论：0 项 FAIL / {n_warn} 项 WARN —— 可继续，WARN 酌情处理")
    else:
        print("结论：全部通过 ✅ 可进入渲染（仍须按 compliance.md §4 人工逐句自检）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
