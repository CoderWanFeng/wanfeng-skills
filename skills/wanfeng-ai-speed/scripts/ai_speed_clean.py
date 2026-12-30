#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""晚枫AI加速器 · 分级清理

默认只预演，不删任何东西。加 --apply 才真动手，且必须显式点名要清哪一类。

只碰三类目标，全部来自 app_profiles.py 的登记：
    旧轮转日志     <日志目录>/**/*.old.log
    旧日期日志     <日志目录>/<YYYY-MM-DD>/（超过 --days 天）
    进程残留       <数据目录>/epoch-marker-*.json 等
    缓存与旧日志   ~/Library/Caches/<应用>*、~/Library/Logs/<应用>*

以下永远不碰：任何 .db / .wal / .shm、skills、plugins、binaries、blobs、
projects、sessions、file-history、配置文件、账号与密钥。

**任何删除都必须先得到人的确认**：
    不加 --apply 只预演；加了 --apply 也会在删除前逐项列出并当场问一次，
    回答 yes 才动手。--yes 只用于「已经把清单给用户看过并拿到明确同意」的场景。

用法：
    python3 ai_speed_clean.py --all --old-logs --residue --caches          # 预演
    python3 ai_speed_clean.py --all --apply --old-logs --residue --caches  # 会再确认一次
    python3 ai_speed_clean.py --app workbuddy --old-logs                   # 只清一个
"""

from __future__ import annotations

import argparse
import datetime as dt
import glob
import os
import re
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import app_profiles as ap  # noqa: E402

FORBIDDEN_NAMES = (
    "workbuddy.db",
    "skills",
    "plugins",
    "binaries",
    "blobs",
    "projects",
    "sessions",
    "file-history",
    "mcp.json",
    "argv.json",
    "failover.json",
    "settings.json",
    "credentials",
    "key",
)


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


def is_running(app: dict) -> bool:
    procs = ap.all_processes()
    return any(any(m in r[2] for m in app.get("match", [])) for r in procs)


def collect_old_logs(app: dict, days: int) -> list[Path]:
    out: list[Path] = []
    cutoff = dt.date.today() - dt.timedelta(days=days)
    for lp in app["log_paths"]:
        out.extend(Path(p) for p in glob.glob(str(lp / "**" / "*.old.log"), recursive=True))
        try:
            for e in lp.iterdir():
                if not e.is_dir() or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", e.name):
                    continue
                try:
                    if dt.date.fromisoformat(e.name) < cutoff:
                        out.append(e)
                except ValueError:
                    continue
        except OSError:
            pass
    return out


def guard(targets: list[Path]) -> list[Path]:
    safe = []
    for t in targets:
        name = t.name.lower()
        if any(bad in name for bad in FORBIDDEN_NAMES):
            print(f"  [跳过] 命中禁区名单：{t}", file=sys.stderr)
            continue
        if t.suffix.lower() in (".db", ".wal", ".shm", ".sqlite", ".sqlite3"):
            print(f"  [跳过] 数据库文件：{t}", file=sys.stderr)
            continue
        safe.append(t)
    return safe


def confirm(items: list, total: int) -> bool:
    """删除前的人工确认。拿不到明确同意就不许删。"""
    print("\n" + "!" * 60)
    print("  即将永久删除，无法恢复：")
    for _label, x in items:
        print(f"    {ap.short(x)}")
    print(f"  共 {len(items)} 项，{ap.human(total)}")
    print("!" * 60)

    if not sys.stdin.isatty():
        print(
            "\n当前不是交互终端，已中止，什么都没有删。\n"
            "请在终端里直接运行以便逐项确认；确认无误后再加 --yes。",
            file=sys.stderr,
        )
        return False

    try:
        ans = input("\n确认删除以上全部内容？输入 yes 继续，其他任意键取消：")
    except (EOFError, KeyboardInterrupt):
        print("\n已取消，什么都没有删。")
        return False

    if ans.strip().lower() in ("yes", "y"):
        return True
    print("已取消，什么都没有删。")
    return False


def main():
    p = argparse.ArgumentParser(description="晚枫AI加速器 · 分级清理")
    p.add_argument("--apply", action="store_true", help="真的删除；不加只预演")
    p.add_argument(
        "--yes",
        action="store_true",
        help="跳过交互确认（仅在你已经把清单给用户看过、并拿到明确同意后才用）",
    )
    p.add_argument("--old-logs", action="store_true", help="清旧轮转日志与旧日期日志")
    p.add_argument("--residue", action="store_true", help="清进程残留文件")
    p.add_argument("--caches", action="store_true", help="清浏览器缓存目录")
    p.add_argument("--app", help="只处理某个客户端，如 workbuddy / qoder / trae")
    p.add_argument("--all", action="store_true", help="处理全部已发现的客户端")
    p.add_argument("--days", type=int, default=14, help="日期日志保留天数，默认 14")
    args = p.parse_args()

    if not any([args.old_logs, args.residue, args.caches]):
        print("没指定要清哪一类。可用：--old-logs --residue --caches")
        print("（先不加 --apply 跑一遍预演，看清楚再动）")
        return 1

    if not args.all and not args.app:
        print("要指定范围：--all（全部）或 --app workbuddy（单个）")
        return 1

    apps = ap.discover(None if args.all else args.app)
    if not apps:
        print("没发现匹配的客户端。", file=sys.stderr)
        return 2

    print("=" * 60)
    print("  晚枫AI加速器 · 清理" + ("" if args.apply else "（预演，不删）"))
    print("=" * 60)

    plan: list[tuple[str, Path]] = []
    total = 0
    running_any = []

    for app in apps:
        name = app["name"]
        groups: list[tuple[str, list[Path]]] = []
        if args.old_logs:
            groups.append(("旧日志", collect_old_logs(app, args.days)))
        if args.residue:
            groups.append(("进程残留", app["residue_paths"]))
        if args.caches:
            groups.append(("缓存目录", app["cache_paths"]))

        groups = [(label, guard(items)) for label, items in groups]
        if not any(items for _l, items in groups):
            continue

        if is_running(app):
            running_any.append(name)
        print(f"\n▸ {name}")
        for label, items in groups:
            if not items:
                continue
            size = sum(path_size(x) for x in items)
            total += size
            print(f"  [{label}] {len(items)} 项，{ap.human(size)}")
            for x in items[:8]:
                print(f"    {ap.human(path_size(x)):>9}  {ap.short(x)}")
            if len(items) > 8:
                print(f"    …… 另有 {len(items) - 8} 项")
            plan.extend((label, x) for x in items)

    print("\n" + "-" * 60)
    print(f"  合计可回收 {ap.human(total)}")
    print("-" * 60)

    if not plan:
        print("\n没有可清理的目标。")
        return 0

    if not args.apply:
        print("\n这是预演，什么都没有删。")
        print("确认无误后加 --apply 重跑；脚本还会再问一次，拿到你的明确同意才动手。")
        if running_any:
            print(f"提醒：{'、'.join(running_any)} 正在运行，真正清理前请先退出。")
        return 0

    if running_any:
        print(f"\n{'、'.join(running_any)} 还在运行，文件可能被占用。请先退出再执行。", file=sys.stderr)
        return 3

    # 删除前的人工确认：没有 --yes 就必须当场回答 yes
    if not args.yes and not confirm(plan, total):
        return 1

    freed = 0
    failed = 0
    for _label, x in plan:
        try:
            s = path_size(x)
            shutil.rmtree(x) if x.is_dir() else x.unlink()
            freed += s
        except OSError as e:
            failed += 1
            print(f"  [失败] {x}: {e}", file=sys.stderr)

    print(f"\n已回收 {ap.human(freed)}" + (f"，{failed} 项失败" if failed else "，全部成功"))
    print("建议重启对应客户端，并用 ai_speed_doctor.py 复检一次。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
