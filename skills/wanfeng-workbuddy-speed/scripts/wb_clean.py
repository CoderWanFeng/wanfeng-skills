#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""晚枫 WorkBuddy 加速器 · 分级清理

默认只预演，不删任何东西。加 --apply 才真动手，且必须显式点名要清哪一类。

可清理的只有四类，全部在下面的白名单里：
    旧轮转日志    ~/.workbuddy/logs/**/*.old.log
    旧日期日志    ~/.workbuddy/logs/<YYYY-MM-DD>/（超过 --days 天）
    进程残留      ~/.workbuddy/epoch-marker-*.json
    浏览器缓存    ~/Library/Caches/WorkBuddy*

以下永远不碰：workbuddy.db 及 -wal/-shm、skills、plugins、binaries、projects、
workspace/sessions、file-history、mcp.json、账号与密钥文件。

用法：
    python3 wb_clean.py                                  # 预演，看看能清多少
    python3 wb_clean.py --apply --old-logs --epoch-markers
    python3 wb_clean.py --apply --caches --days 14
"""

from __future__ import annotations

import argparse
import datetime as dt
import glob
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

HOME = Path.home()
WB = HOME / ".workbuddy"
IS_MAC = sys.platform == "darwin"

# 白名单之外一律不删。这里列出来是为了让人一眼看清边界。
FORBIDDEN = (
    "workbuddy.db",
    "skills",
    "plugins",
    "binaries",
    "projects",
    "sessions",
    "file-history",
    "mcp.json",
    "argv.json",
    "failover.json",
    "last-launch.json",
)


def human(n) -> str:
    n = float(n)
    for unit in ("B", "KB", "MB", "GB"):
        if abs(n) < 1024:
            return f"{n:.0f} {unit}" if unit == "B" else f"{n:.1f} {unit}"
        n /= 1024
    return f"{n:.1f} TB"


def path_size(p: Path) -> int:
    if p.is_file():
        try:
            return p.stat().st_size
        except OSError:
            return 0
    total = 0
    for root, _dirs, files in os.walk(p):
        for f in files:
            try:
                total += os.path.getsize(os.path.join(root, f))
            except OSError:
                pass
    return total


def wb_running() -> bool:
    try:
        out = subprocess.run(
            ["ps", "-Ao", "comm"], capture_output=True, text=True, timeout=10
        ).stdout
        return "WorkBuddy" in out
    except Exception:
        return False


def collect_old_logs(days: int) -> list[Path]:
    out = []
    logs = WB / "logs"
    if not logs.is_dir():
        return out
    out.extend(Path(p) for p in glob.glob(str(logs / "**" / "*.old.log"), recursive=True))

    cutoff = dt.date.today() - dt.timedelta(days=days)
    for e in logs.iterdir():
        if not e.is_dir():
            continue
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", e.name):
            continue
        try:
            d = dt.date.fromisoformat(e.name)
        except ValueError:
            continue
        if d < cutoff:
            out.append(e)
    return out


def collect_epoch() -> list[Path]:
    return [Path(p) for p in glob.glob(str(WB / "epoch-marker-*.json"))]


def collect_caches() -> list[Path]:
    if not IS_MAC:
        return []
    found = []
    for pat in ("Library/Caches/WorkBuddy*", "Library/Logs/WorkBuddy*"):
        for p in glob.glob(str(HOME / pat)):
            pp = Path(p)
            if pp.is_dir():
                found.append(pp)
    return found


def guard(targets: list[Path]) -> list[Path]:
    """二次校验，确保没有任何白名单禁区混进来。"""
    safe = []
    for t in targets:
        name = t.name
        if any(bad in name for bad in FORBIDDEN):
            print(f"  [跳过] 命中禁区名单：{t}", file=sys.stderr)
            continue
        if t.suffix == ".db" or t.suffix in (".wal", ".shm"):
            print(f"  [跳过] 数据库文件：{t}", file=sys.stderr)
            continue
        safe.append(t)
    return safe


def main():
    ap = argparse.ArgumentParser(description="晚枫 WorkBuddy 加速器 · 分级清理")
    ap.add_argument("--apply", action="store_true", help="真的删除；不加只预演")
    ap.add_argument("--old-logs", action="store_true", help="清旧轮转日志与旧日期日志")
    ap.add_argument("--epoch-markers", action="store_true", help="清 epoch-marker 残留")
    ap.add_argument("--caches", action="store_true", help="清浏览器缓存目录")
    ap.add_argument("--days", type=int, default=14, help="日期日志保留天数，默认 14")
    args = ap.parse_args()

    if not WB.is_dir():
        print(f"没找到 {WB}", file=sys.stderr)
        return 2

    if not any([args.old_logs, args.epoch_markers, args.caches]):
        print("没指定要清哪一类。可用：--old-logs --epoch-markers --caches")
        print("（先不加 --apply 跑一遍预演，看清楚再动）")
        return 1

    groups: list[tuple[str, list[Path]]] = []
    if args.old_logs:
        groups.append(("旧日志", collect_old_logs(args.days)))
    if args.epoch_markers:
        groups.append(("进程残留", collect_epoch()))
    if args.caches:
        groups.append(("浏览器缓存", collect_caches()))

    running = wb_running()
    total = 0
    plan: list[Path] = []

    print("=" * 58)
    print("  晚枫 WorkBuddy 加速器 · 清理" + ("" if args.apply else "（预演，不删）"))
    print("=" * 58)

    for label, items in groups:
        items = guard(items)
        size = sum(path_size(p) for p in items)
        total += size
        print(f"\n[{label}] {len(items)} 项，共 {human(size)}")
        for p in items[:15]:
            print(f"  {human(path_size(p)):>9}  {str(p).replace(str(HOME), '~')}")
        if len(items) > 15:
            print(f"  …… 另有 {len(items) - 15} 项")
        plan.extend(items)

    print("\n" + "-" * 58)
    print(f"  合计可回收 {human(total)}")
    print("-" * 58)

    if not args.apply:
        print("\n这是预演。确认无误后加 --apply 重跑同一条命令。")
        if running:
            print("提醒：WorkBuddy 正在运行，真正清理前请先退出客户端。")
        return 0

    if running and (args.caches or args.old_logs):
        print("\nWorkBuddy 还在运行，文件可能被占用。请先退出客户端再执行。", file=sys.stderr)
        return 3

    freed = 0
    failed = 0
    for p in plan:
        try:
            s = path_size(p)
            if p.is_dir():
                shutil.rmtree(p)
            else:
                p.unlink()
            freed += s
        except OSError as e:
            failed += 1
            print(f"  [失败] {p}: {e}", file=sys.stderr)

    print(f"\n已回收 {human(freed)}" + (f"，{failed} 项失败" if failed else "，全部成功"))
    print("建议重启 WorkBuddy，并用 wb_doctor.py 复检一次。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
