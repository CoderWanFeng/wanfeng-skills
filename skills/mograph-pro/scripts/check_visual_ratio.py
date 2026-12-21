#!/usr/bin/env python3
"""自绘动画占比检查（W29）：画面主体为自绘动画的时长不能超过全片的 50%。

用法：
  python3 scripts/check_visual_ratio.py --ledger assets/visual-ratio.json
  python3 scripts/check_visual_ratio.py --ledger assets/visual-ratio.json --limit 50

ledger（assets/visual-ratio.json）格式：
{
  "total_duration": 81.3,
  "scenes": [
    {"id": 1, "start": 0.0, "end": 8.4, "kind": "material", "source": "用户原片"},
    {"id": 2, "start": 8.4, "end": 12.0, "kind": "animation", "effect": "odometer"},
    {"id": 3, "start": 12.0, "end": 20.0, "kind": "material", "source": "pexels",
     "file": "assets/pexels/pexels-1234567.jpg"}
  ]
}

kind 按画面主体判定，不按有没有动效判定：
  material  用户原片 / 用户截图 / 网页截图 / 照片 / Pexels 素材 / 数字人出镜画面
  animation 纯自绘动画：动效卡、数字卡、文字弹卡、自绘示意图、纯自绘效果

判定：Σ(animation 场次时长) ÷ 成片总时长 ≤ limit%（默认 50%）。
退出码：0 达标 / 2 参数或账本非法 / 3 超过上限
"""

from __future__ import annotations

import argparse
import json
import sys

KINDS = ("material", "animation")


def die(message: str, code: int = 2) -> None:
    print(f"错误：{message}", file=sys.stderr)
    sys.exit(code)


def is_num(value) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def load_ledger(path: str) -> tuple[float, list[dict]]:
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except FileNotFoundError:
        die(f"找不到账本文件：{path}")
    except json.JSONDecodeError as e:
        die(f"账本不是合法 JSON：{e}")
    if not isinstance(data, dict):
        die("账本顶层必须是 JSON 对象")
    scenes = data.get("scenes")
    if not isinstance(scenes, list) or not scenes:
        die("账本缺少非空的 scenes 列表")
    total = data.get("total_duration")
    if total is not None and (not is_num(total) or total <= 0):
        die("total_duration 必须是大于 0 的数字")

    out = []
    for i, sc in enumerate(scenes, 1):
        if not isinstance(sc, dict):
            die(f"第 {i} 场不是对象")
        kind = sc.get("kind")
        if kind not in KINDS:
            die(f"第 {i} 场 kind 必须是 material 或 animation，实际：{kind!r}")
        start, end = sc.get("start"), sc.get("end")
        if not (is_num(start) and is_num(end)):
            die(f"第 {i} 场缺少数字 start / end")
        if end <= start:
            die(f"第 {i} 场 end 必须大于 start（{start} → {end}）")
        out.append({"id": sc.get("id", i), "start": float(start),
                    "end": float(end), "kind": kind})

    out.sort(key=lambda s: (s["start"], s["end"]))
    for prev, cur in zip(out, out[1:]):
        if cur["start"] < prev["end"] - 1e-6:
            die(f"场次时间重叠：第 {prev['id']} 场与第 {cur['id']} 场")

    max_end = max(s["end"] for s in out)
    if total is None:
        total = max_end
    elif total < max_end - 1e-6:
        die(f"total_duration={total} 小于最后一场结束时间 {max_end}")
    return float(total), out


def main() -> int:
    ap = argparse.ArgumentParser(description="自绘动画占比检查（W29）")
    ap.add_argument("--ledger", required=True, help="assets/visual-ratio.json 路径")
    ap.add_argument("--limit", type=float, default=50.0,
                    help="自绘动画时长占比上限，默认 50（%%）")
    args = ap.parse_args()
    if not (0 < args.limit <= 100):
        die("--limit 必须在 (0, 100] 之间")

    total, scenes = load_ledger(args.ledger)
    anim = [s for s in scenes if s["kind"] == "animation"]
    mat = [s for s in scenes if s["kind"] == "material"]
    a_dur = sum(s["end"] - s["start"] for s in anim)
    m_dur = sum(s["end"] - s["start"] for s in mat)
    ratio = a_dur / total * 100

    print(f"成片总时长：{total:.2f}s（{len(scenes)} 场，真实素材 {m_dur:.2f}s / 自绘动画 {a_dur:.2f}s）")
    print(f"自绘动画占比：{ratio:.1f}%（上限 {args.limit:g}%）")
    if ratio <= args.limit + 1e-9:
        print("PASS：动画占比在上限内（W29）")
        return 0

    allowed = total * args.limit / 100
    need = a_dur - allowed
    print(f"FAIL：自绘动画占比 {ratio:.1f}% > {args.limit:g}%（W29）")
    print(f"至少要把 {need:.2f}s 的自绘动画场换成真实素材（优先从 Pexels 找主题相关素材）")
    print("超标场次：" + "、".join(f"#{s['id']} {s['end'] - s['start']:.2f}s" for s in anim))
    print("补完素材后重记 assets/visual-ratio.json 再跑一次")
    return 3


if __name__ == "__main__":
    sys.exit(main())
