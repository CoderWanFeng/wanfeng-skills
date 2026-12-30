#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""晚枫 WorkBuddy 加速器 · 只读体检

只统计、只读取，不写、不删、不改任何文件。

用法：
    python3 wb_doctor.py                      # 标准体检
    python3 wb_doctor.py --deep               # 额外统计工作区文件数（较慢）
    python3 wb_doctor.py --workspace ~/某目录  # 指定要体检的工作区
    python3 wb_doctor.py --json               # 机器可读输出
"""

from __future__ import annotations

import argparse
import glob
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

HOME = Path.home()
WB = HOME / ".workbuddy"
IS_MAC = sys.platform == "darwin"

SEV_ORDER = {"critical": 0, "warn": 1, "ok": 2}
SEV_ICON = {"critical": "[!]", "warn": "[~]", "ok": "[ok]"}


# ---------------------------------------------------------------- 基础工具


def run(cmd: str, timeout: int = 15) -> str:
    try:
        p = subprocess.run(
            cmd, shell=True, capture_output=True, text=True, timeout=timeout
        )
        return p.stdout.strip()
    except Exception:
        return ""


def human(n) -> str:
    if n is None:
        return "-"
    n = float(n)
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if abs(n) < 1024:
            return f"{n:.0f} {unit}" if unit == "B" else f"{n:.1f} {unit}"
        n /= 1024
    return f"{n:.1f} PB"


def dir_size(path: Path, budget: float | None = None) -> tuple[int, int, bool]:
    """返回 (总字节, 文件数, 是否因超时被截断)。"""
    total = 0
    files = 0
    truncated = False
    start = time.time()
    stack = [str(path)]
    while stack:
        cur = stack.pop()
        try:
            with os.scandir(cur) as it:
                for e in it:
                    if budget is not None and time.time() - start > budget:
                        truncated = True
                        break
                    try:
                        if e.is_dir(follow_symlinks=False):
                            stack.append(e.path)
                        elif e.is_file(follow_symlinks=False):
                            total += e.stat(follow_symlinks=False).st_size
                            files += 1
                    except OSError:
                        pass
        except OSError:
            pass
        if truncated:
            break
    return total, files, truncated


def count_dirs(p: Path) -> int:
    if not p.is_dir():
        return 0
    try:
        return sum(1 for e in os.scandir(p) if e.is_dir())
    except OSError:
        return 0


def count_files(p: Path) -> int:
    if not p.is_dir():
        return 0
    try:
        return sum(1 for e in os.scandir(p) if e.is_file())
    except OSError:
        return 0


def count_files_deep(p: Path) -> int:
    if not p.is_dir():
        return 0
    n = 0
    for _root, _dirs, files in os.walk(p):
        n += len(files)
    return n


# ---------------------------------------------------------------- 采集


def mem_info():
    total = swap_total = swap_used = None
    if IS_MAC:
        v = run("sysctl -n hw.memsize")
        if v.isdigit():
            total = int(v)
        s = run("sysctl -n vm.swapusage")
        m = re.search(r"total = ([\d.]+)M\s+used = ([\d.]+)M", s)
        if m:
            swap_total = float(m.group(1)) * 1024 * 1024
            swap_used = float(m.group(2)) * 1024 * 1024
    else:
        try:
            kv = {}
            with open("/proc/meminfo") as f:
                for line in f:
                    k, _, rest = line.partition(":")
                    kv[k.strip()] = rest.strip().split()[0]
            total = int(kv.get("MemTotal", 0)) * 1024
            st = int(kv.get("SwapTotal", 0)) * 1024
            sf = int(kv.get("SwapFree", 0)) * 1024
            swap_total, swap_used = st, st - sf
        except OSError:
            pass
    return total, swap_total, swap_used


def procs():
    rows = []
    for line in run("ps -Ao rss,pid,comm").splitlines()[1:]:
        parts = line.split(None, 2)
        if len(parts) < 3:
            continue
        try:
            rss = int(parts[0])
        except ValueError:
            continue
        rows.append((rss, parts[1], parts[2]))
    return rows


def log_stats(path: Path) -> dict:
    """统计一条日志。注意 timeout 只在 error 行里算，否则会被 perf 指标污染。"""
    res = {
        "name": path.name,
        "size": path.stat().st_size,
        "error": 0,
        "timeout_error": 0,
        "is_error_true": 0,
        "perf_tick": 0,
    }
    try:
        with open(path, "r", encoding="utf-8", errors="ignore") as f:
            for line in f:
                if '"level":"error"' in line:
                    res["error"] += 1
                    if "timeout" in line:
                        res["timeout_error"] += 1
                if '"isError":true' in line:
                    res["is_error_true"] += 1
                if "[perf] [tick]" in line:
                    res["perf_tick"] += 1
    except OSError:
        pass
    return res


def installed_apps():
    out = []
    for p in sorted(glob.glob("/Applications/WorkBuddy*.app")):
        ver = run(f'defaults read "{p}/Contents/Info.plist" CFBundleShortVersionString')
        size, _, _ = dir_size(Path(p))
        out.append({"path": p, "version": ver or "?", "size": size})
    return out


def lib_dirs():
    names = [
        "Library/Application Support/WorkBuddy",
        "Library/Application Support/WorkBuddyExtension",
        "Library/Application Support/WorkBuddy AI",
        "Library/Caches/WorkBuddy",
        "Library/Caches/WorkBuddy AI",
        "Library/Logs/WorkBuddy",
    ]
    out = []
    for n in names:
        p = HOME / n
        if p.exists():
            size, files, _ = dir_size(p)
            out.append({"path": str(p), "size": size, "files": files})
    for pat in ("Library/Caches/WorkBuddy*", "Library/Logs/WorkBuddy*"):
        for extra in glob.glob(str(HOME / pat)):
            ep = Path(extra)
            if any(o["path"] == str(ep) for o in out):
                continue
            if ep.is_dir():
                size, files, _ = dir_size(ep)
                out.append({"path": str(ep), "size": size, "files": files})
    return out


def wb_top_dirs(limit: int = 12):
    out = []
    if not WB.is_dir():
        return out
    try:
        entries = [e for e in os.scandir(WB) if e.is_dir(follow_symlinks=False)]
    except OSError:
        return out
    for e in entries:
        size, files, _ = dir_size(Path(e.path))
        out.append({"name": e.name, "size": size, "files": files})
    out.sort(key=lambda x: x["size"], reverse=True)
    return out[:limit]


def mcp_info():
    servers, tool_entries = [], 0
    p = WB / "mcp.json"
    try:
        d = json.loads(p.read_text(encoding="utf-8"))
        s = d.get("mcpServers", d)
        if isinstance(s, dict):
            servers = list(s.keys())
    except Exception:
        pass
    p2 = WB / "mcp-tool-list.json"
    try:
        d2 = json.loads(p2.read_text(encoding="utf-8"))
        ent = d2.get("entries")
        if isinstance(ent, list):
            tool_entries = len(ent)
        elif isinstance(ent, dict):
            tool_entries = len(ent)
    except Exception:
        pass
    return servers, tool_entries


# ---------------------------------------------------------------- 判定


def findings(ctx: dict) -> list[dict]:
    f = []

    def add(sev, topic, msg, fix):
        f.append({"severity": sev, "topic": topic, "message": msg, "fix": fix})

    mem_total = ctx["mem_total"]
    swap_total = ctx["swap_total"]
    swap_used = ctx["swap_used"]
    load = ctx["load1"]
    cores = ctx["cores"]

    # 系统层
    if swap_total and swap_used and swap_used / swap_total >= 0.7:
        add(
            "critical",
            "系统层·内存",
            f"交换空间已用 {human(swap_used)} / {human(swap_total)}"
            f"（{swap_used / swap_total * 100:.0f}%），机器正在换页",
            "先关掉不用的吃内存程序（其他 AI 客户端、浏览器标签），把 swap 压到 30% 以下再评估",
        )
    elif swap_total and swap_used and swap_used / swap_total >= 0.4:
        add(
            "warn",
            "系统层·内存",
            f"交换空间已用 {human(swap_used)} / {human(swap_total)}",
            "还有余量，但同时开多个 AI 客户端会很快吃满",
        )
    else:
        add("ok", "系统层·内存", "交换空间占用正常", "—")

    if cores and load and load > cores * 0.8:
        add(
            "critical",
            "系统层·负载",
            f"Load Average {load:.2f}，接近或超过 {cores} 个核心",
            "有进程在持续占 CPU 或等 I/O，先看下方进程榜",
        )
    elif cores and load and load > cores * 0.4:
        add("warn", "系统层·负载", f"Load Average {load:.2f}（{cores} 核）", "偏高但不致命")
    else:
        add("ok", "系统层·负载", f"Load Average {load:.2f}（{cores} 核）", "—")

    # 数据层
    if ctx["wb_size"] > 8 * 1024**3:
        add(
            "warn",
            "数据层·体积",
            f"~/.workbuddy 已堆到 {human(ctx['wb_size'])}",
            "用设置里的「存储 → 清理缓存」，别手动删目录",
        )
    else:
        add("ok", "数据层·体积", f"~/.workbuddy {human(ctx['wb_size'])}", "—")

    sessions = ctx["sessions_size"]
    biggest = ctx["biggest_session"]
    if biggest and biggest["size"] > 300 * 1024**2:
        add(
            "warn",
            "数据层·会话",
            f"单个会话产物 {human(biggest['size'])}，workspace/sessions 合计 {human(sessions)}",
            "老会话在设置里设「任务保留期限」，或只留最近几个",
        )
    else:
        add("ok", "数据层·会话", f"workspace/sessions {human(sessions)}", "—")

    # 索引层
    if ctx["manifests_size"] > 30 * 1024**2:
        add(
            "warn",
            "索引层",
            f"file-tree-manifests {human(ctx['manifests_size'])}"
            f"（{ctx['manifests_files']} 个文件），每次对话都要比对",
            "把工作区换成更小的目录；别把几十万文件的大目录当项目根",
        )
    if ctx["ws_files"] is not None:
        if ctx["ws_files"] > 100000:
            add(
                "critical",
                "索引层·工作区",
                f"当前工作区 {ctx['ws_files']} 个文件 / {human(ctx['ws_size'])}",
                "换一个空目录或只放当前项目的目录当工作区，这是最有效的一刀",
            )
        elif ctx["ws_files"] > 20000:
            add(
                "warn",
                "索引层·工作区",
                f"当前工作区 {ctx['ws_files']} 个文件 / {human(ctx['ws_size'])}",
                "文件偏多，索引与变更检测会变慢",
            )
        else:
            add(
                "ok",
                "索引层·工作区",
                f"当前工作区 {ctx['ws_files']} 个文件 / {human(ctx['ws_size'])}",
                "—",
            )

    # 日志层
    if ctx["logs_size"] > 80 * 1024**2:
        add(
            "warn",
            "日志层",
            f"logs 目录 {human(ctx['logs_size'])}",
            "清掉 *.old.log 与两周前的日期目录（脚本可代劳）",
        )
    errs = sum(x["error"] for x in ctx["log_stats"])
    ticks = sum(x["perf_tick"] for x in ctx["log_stats"])
    if errs > 500:
        add(
            "warn",
            "日志层·报错",
            f"主日志里累计 {errs} 条 error，其中 {sum(x['timeout_error'] for x in ctx['log_stats'])} 条含 timeout",
            "反复重试会白烧时间，具体错误见 references/diagnosis.md 的排查表",
        )
    if ticks > 1000:
        add(
            "warn",
            "日志层·性能诊断",
            f"渲染进程累计写了 {ticks} 条 perf tick（约每秒一条）",
            "性能诊断日志常开会持续吃 CPU 与磁盘写入",
        )

    # 会话层
    if ctx["skills_count"] > 25:
        add(
            "warn",
            "会话层·技能",
            f"已装 {ctx['skills_count']} 个技能",
            "只留当前任务要用的，其余关掉（不用卸载）",
        )
    if ctx["mcp_tools"] > 80:
        add(
            "critical",
            "会话层·工具",
            f"启用的工具 / 连接器条目 {ctx['mcp_tools']} 个，超过官方建议的 80",
            "关掉不用的连接器，工具太多既慢又容易选错",
        )
    elif ctx["mcp_tools"] > 0:
        add("ok", "会话层·工具", f"工具条目 {ctx['mcp_tools']} 个（建议 <80）", "—")

    # 冗余
    if len(ctx["apps"]) > 1:
        vers = "、".join(f"{Path(a['path']).name} {a['version']}" for a in ctx["apps"])
        add(
            "warn",
            "冗余·安装",
            f"/Applications 下有多份 WorkBuddy：{vers}",
            "旧版连同它的 Library 数据可以删，别两个都留",
        )
    if ctx["epoch_count"] > 6:
        add(
            "warn",
            "冗余·残留",
            f"{ctx['epoch_count']} 个 epoch-marker-*.json 残留",
            "都是历史进程留下的标记文件，可安全清掉",
        )

    f.sort(key=lambda x: SEV_ORDER[x["severity"]])
    return f


# ---------------------------------------------------------------- 输出


def render(ctx: dict, fs: list[dict]) -> str:
    L = []
    a = L.append
    a("=" * 62)
    a("  晚枫 WorkBuddy 加速器 · 体检报告")
    a("=" * 62)

    a("\n[系统层]")
    a(f"  物理内存      {human(ctx['mem_total'])}")
    if ctx["swap_total"]:
        a(
            f"  Swap          {human(ctx['swap_used'])} / {human(ctx['swap_total'])}"
            f"（{ctx['swap_used'] / ctx['swap_total'] * 100:.0f}%）"
        )
    a(f"  Load Average  {ctx['load1']:.2f}（{ctx['cores']} 核）")
    a(f"  磁盘剩余      {human(ctx['disk_free'])}")
    a(f"  WorkBuddy     {ctx['wb_proc_count']} 个进程，常驻 {human(ctx['wb_proc_mem'])}")
    a("  内存占用 TOP5：")
    for rss, pid, comm in ctx["top_procs"][:5]:
        a(f"    {human(rss):>9}  pid={pid:<7} {comm[:52]}")

    a("\n[数据层]")
    a(f"  ~/.workbuddy                 {human(ctx['wb_size'])}")
    for d in ctx["wb_top"]:
        a(f"    {d['name']:<26} {human(d['size']):>9}  {d['files']} files")
    if ctx["lib"]:
        a("  系统数据目录：")
        for d in ctx["lib"]:
            a(f"    {d['path'].replace(str(HOME), '~'):<52} {human(d['size']):>9}")

    a("\n[索引层]")
    a(
        f"  file-tree-manifests          {human(ctx['manifests_size'])}"
        f"（{ctx['manifests_files']} 个文件）"
    )
    for k, label in (
        ("file_history_size", "file-history"),
        ("changes_size", "changes-detail"),
        ("artifact_size", "artifact-index"),
    ):
        a(f"  {label:<28} {human(ctx[k])}")
    if ctx["ws_files"] is not None:
        a(f"  当前工作区 {ctx['ws_path']}")
        a(f"    {ctx['ws_files']} 个文件 / {human(ctx['ws_size'])}")
    else:
        a("  当前工作区文件数：未统计（加 --deep 开启）")

    a("\n[日志层]")
    a(f"  logs 合计 {human(ctx['logs_size'])}")
    for s in sorted(ctx["log_stats"], key=lambda x: x["size"], reverse=True)[:6]:
        extra = []
        if s["error"]:
            extra.append(f"error={s['error']}")
        if s["perf_tick"]:
            extra.append(f"tick={s['perf_tick']}")
        a(f"    {s['name']:<26} {human(s['size']):>9}  {' '.join(extra)}")

    a("\n[会话层]")
    a(f"  已装技能         {ctx['skills_count']} 个")
    a(f"  插件文件         {ctx['plugin_files']} 个")
    a(f"MCP 服务器       {len(ctx['mcp_servers'])} 个 {ctx['mcp_servers']}")
    a(f"  工具/连接器条目  {ctx['mcp_tools']} 个（官方建议 <80）")

    a("\n[冗余]")
    for app in ctx["apps"]:
        a(f"  {Path(app['path']).name:<22} v{app['version']:<10} {human(app['size'])}")
    a(f"  epoch-marker 残留 {ctx['epoch_count']} 个")

    a("\n" + "=" * 62)
    a("  结论（按严重度排序）")
    a("=" * 62)
    for x in fs:
        a(f"\n{SEV_ICON[x['severity']]} {x['topic']}")
        a(f"   现象：{x['message']}")
        if x["fix"] != "—":
            a(f"   建议：{x['fix']}")

    bad = sum(1 for x in fs if x["severity"] == "critical")
    warn = sum(1 for x in fs if x["severity"] == "warn")
    a("\n" + "-" * 62)
    a(f"  严重 {bad} 项 / 注意 {warn} 项")
    if bad:
        a("  先把 critical 处理完再看别的，避免在错误的方向上做优化。")
    a("-" * 62)
    return "\n".join(L)


# ---------------------------------------------------------------- 主流程


def collect(ws_path: Path | None, deep: bool) -> dict:
    mem_total, swap_total, swap_used = mem_info()
    try:
        load1 = os.getloadavg()[0]
    except OSError:
        load1 = 0.0
    cores = os.cpu_count() or 1

    all_procs = procs()
    wb_procs = [r for r in all_procs if "workbuddy" in r[2].lower()]
    wb_mem = sum(r[0] for r in wb_procs) * 1024

    disk = run("df -k / | tail -1").split()
    disk_free = int(disk[3]) * 1024 if len(disk) >= 4 and disk[3].isdigit() else None

    wb_size, _, _ = dir_size(WB) if WB.is_dir() else (0, 0, False)
    top = wb_top_dirs()

    sessions = WB / "workspace" / "sessions"
    sess_size, _, _ = dir_size(sessions) if sessions.is_dir() else (0, 0, False)
    biggest = None
    if sessions.is_dir():
        cands = []
        for e in sessions.iterdir():
            if e.is_dir():
                s, _, _ = dir_size(e)
                cands.append({"name": e.name, "size": s})
        cands.sort(key=lambda x: x["size"], reverse=True)
        biggest = cands[0] if cands else None

    man = WB / "file-tree-manifests"
    man_size, man_files, _ = dir_size(man) if man.is_dir() else (0, 0, False)

    def one(sub):
        p = WB / sub
        if not p.exists():
            return 0
        return dir_size(p)[0]

    logs_dir = WB / "logs"
    logs_size, _, _ = dir_size(logs_dir) if logs_dir.is_dir() else (0, 0, False)
    stats = []
    if logs_dir.is_dir():
        for name in (
            "renderer.log",
            "renderer.old.log",
            "main.log",
            "main.old.log",
            "daemon.log",
            "daemon.old.log",
            "mcp-apps-diag.log",
            "file-service.log",
        ):
            p = logs_dir / name
            if p.is_file():
                stats.append(log_stats(p))

    servers, tools = mcp_info()

    ws_files = ws_size = None
    if deep:
        target = ws_path or Path.cwd()
        ws_size, ws_files, trunc = dir_size(target, budget=45)
        if trunc:
            ws_files = None  # 没数完就不报，避免误导
        ws_path = target

    return {
        "mem_total": mem_total,
        "swap_total": swap_total,
        "swap_used": swap_used,
        "load1": load1,
        "cores": cores,
        "disk_free": disk_free,
        "wb_proc_count": len(wb_procs),
        "wb_proc_mem": wb_mem,
        "top_procs": sorted(((r[0] * 1024, r[1], r[2]) for r in all_procs), reverse=True),
        "wb_size": wb_size,
        "wb_top": top,
        "lib": lib_dirs(),
        "sessions_size": sess_size,
        "biggest_session": biggest,
        "manifests_size": man_size,
        "manifests_files": man_files,
        "file_history_size": one("file-history"),
        "changes_size": one("changes-detail"),
        "artifact_size": one("artifact-index"),
        "logs_size": logs_size,
        "log_stats": stats,
        "skills_count": count_dirs(WB / "skills"),
        "plugin_files": count_files_deep(WB / "plugins"),
        "mcp_servers": servers,
        "mcp_tools": tools,
        "apps": installed_apps(),
        "epoch_count": len(glob.glob(str(WB / "epoch-marker-*.json"))),
        "ws_files": ws_files,
        "ws_size": ws_size,
        "ws_path": str(ws_path) if ws_path else None,
    }


def main():
    ap = argparse.ArgumentParser(description="晚枫 WorkBuddy 加速器 · 只读体检")
    ap.add_argument("--deep", action="store_true", help="统计工作区文件数（较慢）")
    ap.add_argument("--workspace", help="指定体检的工作区目录，默认当前目录")
    ap.add_argument("--json", action="store_true", help="输出 JSON")
    args = ap.parse_args()

    if not WB.is_dir():
        print(f"没找到 {WB}，本机可能没装 WorkBuddy。", file=sys.stderr)
        return 2

    ws = Path(args.workspace).expanduser().resolve() if args.workspace else None
    ctx = collect(ws, args.deep)
    fs = findings(ctx)

    if args.json:
        print(json.dumps({"metrics": ctx, "findings": fs}, ensure_ascii=False, indent=2))
    else:
        print(render(ctx, fs))
    return 0


if __name__ == "__main__":
    sys.exit(main())
