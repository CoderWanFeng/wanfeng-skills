#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
晚枫免费 AI 选择器 · 资料包（返佣 → 文章 → 视频 → 官方）

只读 references/resource-pack.md，按工具名把四级资料挂到推荐卡上。
零依赖（只用标准库）。设计要点：

- 资料库自包含：只存公开 https?:// 绝对链接；src 是维护者短代号，输出层一律丢弃。
- 「备查（不输出）」区整体跳过，永不进对话。
- 匹配只走「块名精确 → 别名精确 → 规范化精确」，禁止子串包含匹配。
- 返佣级每条自带「这条是晚枫的推广链接，你点不点价格都一样」披露。
- 资料库缺失 / 解析失败优雅降级：返回空资料包，pick.py 照常出卡不崩。

用法：
  python3 resources.py --check                 # 自检 + 四级覆盖统计
  python3 resources.py --check --json
  python3 resources.py --tool "白日梦 AI"      # 单查四级分组
  python3 resources.py --tool "白日梦 AI" --json
  python3 resources.py --dir ../references --check
"""

import argparse
import json
import re
import sys
import unicodedata
from collections import Counter
from pathlib import Path

LEVELS = ("返佣", "文章", "视频", "官方")
PACK_NAME = "resource-pack.md"
PACK_VERSION = "1.4.0"
RESOURCE_DATE = "2026-12-20"
DISCLOSE_LINE = "这条是晚枫的推广链接，你点不点价格都一样"
BACKUP_HEADING = "备查（不输出）"
META_FIELDS = ("主键", "别名", "复核", "src")

# 与 check_catalog.py 保持一致的隐私红线
# /Users/ /home/ 前面必须不是域名或路径字符，否则 https://www.scnet.cn/home/subject/... 这类正常网址会被误判成本地路径
PRIVATE_PATH_PAT = re.compile(
    r"(?<![A-Za-z0-9.\-])/Users/|(?<![A-Za-z0-9.\-])/home/|C:\\|file://", re.I
)
INTERNAL_REF_PAT = re.compile(r"台账|总索引|口播稿|选题台账|\d-免费AI|\d-AI工具|视频台账")
URL_PAT = re.compile(r"^https?://\S+$")
# 官方级 URL 不许夹带任何推广 / 邀请 / 渠道参数
PROMO_PARAM_PAT = re.compile(
    r"cgref|invite|inviteCode|utm=cg|cps_key|userCode|shareCode|channel=", re.I
)
# 占位符 / 站内相对链接零容忍
PLACEHOLDER_PAT = re.compile(r"<[^>]*>|\bTODO\b|待补|示例\.com|example\.com", re.I)
FIELD_LINE = re.compile(r"^-\s*([^：:]+)[：:]\s*(.*)$")
RESOURCE_KEY = re.compile(r"^(返佣|文章|视频|官方)-(\d+)$")
DATE_PAT = re.compile(r"^20\d{2}-\d{2}-\d{2}")


def norm(s):
    """规范化：NFKC 全角转半角 → 小写 → 去掉空白与常见分隔符。
    刻意不做「按 / 取首段」，避免复合工具名被截短后误命中别的块。
    """
    s = unicodedata.normalize("NFKC", s or "")
    s = s.strip().lower()
    s = re.sub(r"[\s·\-_()\[\]{}【】`'\"、,，/:;；|]+", "", s)
    return s


def _parts(val):
    return [p.strip() for p in val.split("|")]


def parse_pack(path):
    """解析资料库，返回 (blocks, errors)。

    - 「备查（不输出）」区整体跳过，其资料行不参与格式校验。
    - src 是维护者短代号，读到即丢弃，绝不写入输出结构。
    """
    blocks, errors = [], []
    text = path.read_text(encoding="utf-8")
    in_backup = False
    cur = None

    for lineno, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if line.startswith("## "):
            in_backup = BACKUP_HEADING in line
            continue
        if in_backup:
            continue
        if line.startswith("### "):
            if cur:
                blocks.append(cur)
            cur = {
                "name": line[4:].strip(),
                "lineno": lineno,
                "key": "",
                "aliases": [],
                "recheck": "",
                "meta": set(),
                "resources": {lv: [] for lv in LEVELS},
            }
            continue
        if cur is None:
            continue
        m = FIELD_LINE.match(line)
        if not m:
            continue
        k, v = m.group(1).strip(), m.group(2).strip()

        if k in META_FIELDS:
            cur["meta"].add(k)
            if k == "主键":
                cur["key"] = v
            elif k == "别名":
                cur["aliases"] = [a.strip() for a in v.split("|") if a.strip()]
            elif k == "复核":
                cur["recheck"] = v
            # src：维护者短代号，直接丢弃
            continue

        rm = RESOURCE_KEY.match(k)
        if not rm:
            errors.append(f"{path.name}:{lineno} 资料行键非法：{k}")
            continue
        lv, num = rm.group(1), rm.group(2)
        parts = _parts(v)
        if len(parts) < 2 or not parts[0] or not parts[1]:
            errors.append(f"{path.name}:{lineno} 资料行缺标题或 URL：{v}")
            continue
        cur["resources"][lv].append({
            "title": parts[0],
            "url": parts[1],
            "num": num,
            "flags": parts[2:],
            "main": "主推" in parts[2:],
            "lineno": lineno,
        })

    if cur:
        blocks.append(cur)
    return blocks, errors


def build_index(blocks):
    """规范化名 → 块序号集合。跨块重复即冲突（由 check_pack 报错）。"""
    index = {}
    for i, b in enumerate(blocks):
        names = [b["name"], b["key"]] + b["aliases"]
        for n in names:
            nk = norm(n)
            if not nk:
                continue
            index.setdefault(nk, set()).add(i)
    return index


def match_tool(name, blocks, index):
    """块名精确 → 别名精确 → 规范化精确。冲突时返回 None（安全降级）。"""
    raw = (name or "").strip()
    for b in blocks:
        if raw == b["name"] or raw == b["key"] or raw in b["aliases"]:
            return b
    nk = norm(raw)
    if nk and nk in index and len(index[nk]) == 1:
        return blocks[next(iter(index[nk]))]
    return None


def public_entry(item, level):
    """对外渲染结构：只留 title/url；返佣级额外给 main + 逐链接披露。
    src / flags / num / lineno 一律不进输出。
    """
    out = {"title": item["title"], "url": item["url"]}
    if level == "返佣":
        out["main"] = bool(item["main"])
        out["disclosure"] = DISCLOSE_LINE
    return out


def empty_pack(reason=""):
    """资料库缺失 / 解析失败时的降级包：四级全空，pick.py 不崩。"""
    return {
        "version": PACK_VERSION,
        "date": RESOURCE_DATE,
        "levels": list(LEVELS),
        "blocks": [],
        "index": {},
        "reason": reason,   # 仅维护者终端可见，不进对话
    }


def load_resources(ref):
    path = Path(ref) / PACK_NAME
    if not path.is_file():
        return empty_pack("resource-pack.md 不存在，资料包降级为空")
    try:
        blocks, errs = parse_pack(path)
    except Exception as exc:            # noqa: BLE001 - 降级不崩优先
        return empty_pack(f"资料库解析失败：{exc}")
    if errs:
        return empty_pack("资料库有格式错误，先跑 resources.py --check 修复")
    return {
        "version": PACK_VERSION,
        "date": RESOURCE_DATE,
        "levels": list(LEVELS),
        "blocks": blocks,
        "index": build_index(blocks),
        "reason": "",
    }


def attach(result, pack):
    """把资料包挂到 pick() 的结果上（不修改 pick() 函数体）。

    - 每卡加 resources（四级固定键）/ resource_disclosure
    - 顶层加 resource_pack
    - 覆写 disclosure：promo_indices 改为「catalog 布尔 or 资料库返佣级非空」并集，
      新增 per_card（逐链接披露）/ link_level，文案改逐链接版
    """
    blocks, index = pack["blocks"], pack["index"]
    per_card = []
    promo_indices = []

    for i, c in enumerate(result.get("cards", []), 1):
        block = match_tool(c.get("name", ""), blocks, index)
        res = {lv: [] for lv in LEVELS}
        if block:
            for lv in LEVELS:
                items = block["resources"].get(lv, [])
                if lv == "返佣":
                    # 主推置顶；同工具只可能有一条主推（check_pack 保证）
                    items = sorted(items, key=lambda x: 0 if x["main"] else 1)
                res[lv] = [public_entry(it, lv) for it in items]
        c["resources"] = res

        if res["返佣"]:
            c["resource_disclosure"] = (
                "📦 资料包里带邀请参数的链接是晚枫的推广链接，你点不点价格都一样"
            )
            for e in res["返佣"]:
                per_card.append({
                    "card_index": i,
                    "card_name": c.get("name", ""),
                    "title": e["title"],
                    "url": e["url"],
                    "disclosure": e["disclosure"],
                })
        else:
            c["resource_disclosure"] = ""

        # 披露口径修正（红线）：catalog 标「无」但资料库给了返佣链接，也必须披露
        if c.get("promo") or res["返佣"]:
            promo_indices.append(i)

    result["resource_pack"] = {
        "version": pack["version"],
        "date": pack["date"],
        "levels": list(LEVELS),
    }
    d = result.setdefault("disclosure", {})
    d["promo_indices"] = promo_indices
    d["text"] = (
        "上面第 %s 条里带邀请参数的链接是晚枫的推广链接，你点不点价格都一样，"
        "直接去官网搜名字也行；每条推广链接旁边我都标了。"
        % "、".join(map(str, promo_indices))
    ) if promo_indices else ""
    d["per_card"] = per_card
    d["link_level"] = True
    return result


def catalog_names(ref):
    out = []
    for p in sorted(Path(ref).glob("catalog-*.md")):
        for line in p.read_text(encoding="utf-8").splitlines():
            if line.startswith("### "):
                out.append(line[4:].strip())
    return out


def check_pack(path, names=()):
    """硬规则自检 + 四级覆盖率。返回 (errors, warns, stats)。"""
    errors, warns = [], []
    text = path.read_text(encoding="utf-8")

    # 隐私红线：全文扫描（含备查区），零容忍
    for i, line in enumerate(text.splitlines(), 1):
        if PRIVATE_PATH_PAT.search(line):
            errors.append(f"第 {i} 行出现本地绝对路径（隐私红线）")
        if INTERNAL_REF_PAT.search(line):
            errors.append(f"第 {i} 行出现内部资料编号（隐私红线）")

    blocks, perrs = parse_pack(path)
    errors.extend(perrs)

    level_blocks = Counter()
    level_rows = Counter()
    total_rows = 0

    for b in blocks:
        loc = f"{path.name}:{b['lineno']} [{b['name']}]"
        missing = [k for k in META_FIELDS if k not in b["meta"]]
        if missing:
            errors.append(f"{loc} 缺元字段：{'、'.join(missing)}")
        if not b["key"]:
            errors.append(f"{loc} 主键为空")
        if not DATE_PAT.match(b["recheck"]):
            errors.append(f"{loc} 复核须以 YYYY-MM-DD 开头：{b['recheck']}")

        main_count = 0
        for lv in LEVELS:
            items = b["resources"][lv]
            if items:
                level_blocks[lv] += 1
            for it in items:
                total_rows += 1
                level_rows[lv] += 1
                iloc = f"{loc} {lv}-{it['num']}"
                title, url, flags = it["title"], it["url"], it["flags"]
                if "|" in title:
                    errors.append(f"{iloc} 标题含管道符")
                if not URL_PAT.match(url) or PLACEHOLDER_PAT.search(url):
                    errors.append(f"{iloc} URL 不是完整公开绝对地址：{url}")
                if PRIVATE_PATH_PAT.search(url) or INTERNAL_REF_PAT.search(url):
                    errors.append(f"{iloc} URL 命中隐私红线：{url}")
                if PRIVATE_PATH_PAT.search(title) or INTERNAL_REF_PAT.search(title):
                    errors.append(f"{iloc} 标题命中隐私红线：{title}")
                if "主推" in flags:
                    main_count += 1
                    if lv != "返佣":
                        errors.append(f"{iloc} 主推只允许出现在返佣级")
                if "备查" in flags:
                    errors.append(f"{iloc} 备查标记只允许出现在文末备查区")
                if lv == "返佣" and "披露" not in flags:
                    errors.append(f"{iloc} 返佣级每条必须带「披露」")
                if lv == "官方" and PROMO_PARAM_PAT.search(url):
                    errors.append(f"{iloc} 官方级 URL 夹带推广 / 邀请参数：{url}")
        if main_count > 1:
            errors.append(f"{loc} 主推标记 {main_count} 条，一工具只留 1 条")
        for lv in LEVELS:
            nums = [int(it["num"]) for it in b["resources"][lv]]
            if nums and nums != list(range(1, len(nums) + 1)):
                warns.append(f"{loc} {lv} 级编号不连续：{nums}")

    # 别名 / 块名全局唯一：跨块冲突才报错（禁止子串包含匹配）
    index = build_index(blocks)
    for nk, owners in index.items():
        if len(owners) > 1:
            names_str = "、".join(blocks[i]["name"] for i in sorted(owners))
            errors.append(f"别名 / 块名冲突：规范化「{nk}」同时属于 {names_str}")

    # catalog 覆盖率（只进维护者终端，不进对话）
    # total 保留跨 catalog 重复（与 check_catalog.py 的 101 条口径一致），
    # 命中统计按去重后的名字算，避免同名重复计数。
    cat_all = list(names)
    cat = sorted(set(cat_all))
    hit = miss = 0
    hit_filled = 0
    hit_empty = []
    miss_sample = []
    for n in cat:
        b = match_tool(n, blocks, index)
        if b is None:
            miss += 1
            if len(miss_sample) < 8:
                miss_sample.append(n)
        else:
            hit += 1
            if any(b["resources"][lv] for lv in LEVELS):
                hit_filled += 1
            else:
                # 命中了块但块里一条资料都没有：卡片上资料包整段不显示，等于挂了空块
                hit_empty.append(n)

    stats = {
        "file": path.name,
        "blocks": len(blocks),
        "rows": total_rows,
        "level_blocks": {lv: level_blocks[lv] for lv in LEVELS},
        "level_rows": {lv: level_rows[lv] for lv in LEVELS},
        "catalog_total": len(cat_all),
        "catalog_unique": len(cat),
        "catalog_hit": hit,
        "catalog_hit_filled": hit_filled,
        "catalog_hit_empty": hit_empty,
        "catalog_miss": miss,
        "catalog_miss_sample": miss_sample,
        "errors": errors,
        "warnings": warns,
    }
    # 双向对账：catalog 声明与实际返佣资料必须一致，不能靠渲染层补披露掩盖数据错误。
    from pick import load_all
    for entry in load_all(path.parent):
        block = match_tool(entry["name"], blocks, index)
        has_promo = bool(block and block["resources"]["返佣"])
        declared = entry["fields"].get("推广链接") == "有"
        if has_promo != declared:
            errors.append(f"{entry['name']}：推广链接字段与资料包返佣级不一致")
    return errors, warns, stats


def main():
    ap = argparse.ArgumentParser(description="免费 AI 资料包（返佣 → 文章 → 视频 → 官方）")
    default_ref = Path(__file__).resolve().parent.parent / "references"
    ap.add_argument("--dir", default=str(default_ref), help="references 目录")
    ap.add_argument("--tool", help="单查某工具的四级资料")
    ap.add_argument("--check", action="store_true", help="自检 + 四级覆盖率")
    ap.add_argument("--json", action="store_true", help="输出 JSON")
    args = ap.parse_args()

    if not args.tool and not args.check:
        ap.print_help()
        return 2

    ref = Path(args.dir)
    path = ref / PACK_NAME
    if not path.is_file():
        msg = f"找不到资料库：{path}"
        if args.json:
            print(json.dumps({"ok": False, "error": msg}, ensure_ascii=False, indent=2))
        else:
            print(msg, file=sys.stderr)
        return 2

    if args.check:
        errors, warns, stats = check_pack(path, catalog_names(ref))
        if args.json:
            out = dict(stats)
            out["ok"] = not errors
            print(json.dumps(out, ensure_ascii=False, indent=2))
        else:
            print("=== 晚枫免费 AI 选择器 · 资料包自检 ===")
            print(f"  {stats['file']}")
            print(f"\n工具块 {stats['blocks']} 个 | 资料行 {stats['rows']} 条")
            print("四级覆盖（有资料的块数 / 条数）：")
            for lv in LEVELS:
                print(f"  {lv}  {stats['level_blocks'][lv]:>2} / {stats['level_rows'][lv]:>2}")
            print(f"\ncatalog {stats['catalog_total']} 条（去重后 {stats['catalog_unique']} 个名字）："
                  f"命中资料块 {stats['catalog_hit']} 条"
                  f"（四级非空 {stats['catalog_hit_filled']}），"
                  f"未命中 {stats['catalog_miss']} 条（四级全空，不显示资料包）")
            if stats["catalog_miss_sample"]:
                print("  未命中示例：" + "、".join(stats["catalog_miss_sample"]))
            if stats["catalog_hit_empty"]:
                print(f"  ⚠️ 命中了资料块但块里四级全空（卡片不显示资料包）："
                      f"{len(stats['catalog_hit_empty'])} 条 —— "
                      + "、".join(stats["catalog_hit_empty"]))
            if warns:
                print(f"\n⚠️ 警告 {len(warns)} 条：")
                for w in warns:
                    print("  -", w)
            if errors:
                print(f"\n❌ 错误 {len(errors)} 条：")
                for e in errors:
                    print("  -", e)
                print("\nFAIL：改完资料库必须全绿。")
            else:
                print("\n✅ PASS：格式、四级优先级、主推唯一、别名唯一、隐私红线全部通过。")
        return 1 if errors else 0

    # --tool 单查
    blocks, _ = parse_pack(path)
    index = build_index(blocks)
    b = match_tool(args.tool, blocks, index)
    if b is None:
        payload = {"ok": False, "tool": args.tool,
                   "reason": "没匹配到资料块（四级全空，对话里不显示资料包）"}
        if args.json:
            print(json.dumps(payload, ensure_ascii=False, indent=2))
        else:
            print(f"=== 资料包 · {args.tool} ===")
            print("没匹配到资料块，四级全空，对话里不显示资料包。")
        return 0

    payload = {
        "ok": True,
        "tool": args.tool,
        "block": b["name"],
        "version": PACK_VERSION,
        "date": RESOURCE_DATE,
        "resources": {
            lv: [public_entry(it, lv) for it in
                 sorted(b["resources"][lv], key=lambda x: 0 if x["main"] else 1)]
            for lv in LEVELS
        },
    }
    if args.json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print(f"=== 资料包 · {args.tool} → {b['name']} ===")
        for lv in LEVELS:
            items = payload["resources"][lv]
            if not items:
                continue
            print(f"\n【{lv}】")
            for e in items:
                print(f"  - [{e['title']}]({e['url']})")
                if lv == "返佣":
                    print(f"    {e['disclosure']}")
        if not any(payload["resources"][lv] for lv in LEVELS):
            print("四级全空，对话里不显示资料包。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
