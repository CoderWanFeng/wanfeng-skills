#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""晚枫AI加速器 · 只读体检

只统计、只读取，不写、不删、不改任何文件。
支持 macOS / Linux / Windows。

用法：
    python3 ai_speed_doctor.py                   # 全机体检
    python3 ai_speed_doctor.py --deep            # 追加统计当前工作区文件数
    python3 ai_speed_doctor.py --deep --workspace <目录>
    python3 ai_speed_doctor.py --app qoder       # 只看某一个客户端
    python3 ai_speed_doctor.py --json            # 机器可读
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import app_profiles as ap  # noqa: E402

SEV_ORDER = {"critical": 0, "warn": 1, "ok": 2}
SEV_ICON = {"critical": "[!]", "warn": "[~]", "ok": "[ok]"}

PLATFORM_NAME = {"darwin": "macOS", "win32": "Windows"}

# 经验阈值（详见 references/diagnosis.md）
TH = {
    "swap_critical": 0.70,
    "swap_warn": 0.40,
    "load_critical": 0.80,     # × 核数
    "load_warn": 0.40,
    "cpu_critical": 85.0,      # Windows 无 load average，用 CPU 使用率代替
    "cpu_warn": 60.0,
    "app_mem_critical": 4 * 1024**3,
    "app_mem_warn": 2 * 1024**3,
    "app_data_critical": 20 * 1024**3,
    "app_data_warn": 8 * 1024**3,
    "log_warn": 80 * 1024**2,
    "error_warn": 500,
    "tick_warn": 1000,
    "session_warn": 300 * 1024**2,
    "ws_critical": 100000,
    "ws_warn": 20000,
    "residue_warn": 6,
    "total_mem_critical": 8 * 1024**3,
}


def platform_label() -> str:
    return PLATFORM_NAME.get(sys.platform, sys.platform)


# ------------------------------------------------------------------ 判定


def judge(ctx: dict) -> list[dict]:
    f = []

    def add(sev, topic, msg, fix):
        f.append({"severity": sev, "topic": topic, "message": msg, "fix": fix})

    sw, swt = ctx["swap_used"], ctx["swap_total"]
    if swt and sw:
        ratio = sw / swt
        if ratio >= TH["swap_critical"]:
            add(
                "critical",
                "系统层·内存",
                f"交换空间已用 {ap.human(sw)} / {ap.human(swt)}（{ratio * 100:.0f}%），整机在换页",
                "先关掉不用的客户端与浏览器标签，把交换空间压到 30% 以下再评估其他优化",
            )
        elif ratio >= TH["swap_warn"]:
            add(
                "warn",
                "系统层·内存",
                f"交换空间已用 {ap.human(sw)} / {ap.human(swt)}（{ratio * 100:.0f}%）",
                "还有余量，但同时开多个 AI 客户端会很快吃满",
            )
        else:
            add("ok", "系统层·内存", f"交换空间占用 {ratio * 100:.0f}%", "—")

    cores, load, cpu = ctx["cores"], ctx["load1"], ctx["cpu_pct"]
    if load is not None:
        if cores and load > cores * TH["load_critical"]:
            add(
                "critical",
                "系统层·负载",
                f"Load Average {load:.2f}，已达 {cores} 核的 {load / cores * 100:.0f}%",
                "有进程在持续占 CPU 或等 I/O，看应用总览定位",
            )
        elif cores and load > cores * TH["load_warn"]:
            add("warn", "系统层·负载", f"Load Average {load:.2f}（{cores} 核）", "偏高但不致命")
        else:
            add("ok", "系统层·负载", f"Load Average {load:.2f}（{cores} 核）", "—")
    elif cpu is not None:
        if cpu >= TH["cpu_critical"]:
            add(
                "critical",
                "系统层·CPU",
                f"CPU 使用率 {cpu:.0f}%",
                "持续高占用说明有进程在空转或等 I/O，看应用总览定位",
            )
        elif cpu >= TH["cpu_warn"]:
            add("warn", "系统层·CPU", f"CPU 使用率 {cpu:.0f}%", "偏高但不致命")
        else:
            add("ok", "系统层·CPU", f"CPU 使用率 {cpu:.0f}%", "—")

    total_mem = sum(a["process_mem"] for a in ctx["apps"])
    running = [a for a in ctx["apps"] if a["process_count"] > 0]
    if total_mem > TH["total_mem_critical"]:
        names = "、".join(f"{a['name']} {ap.human(a['process_mem'])}" for a in running[:4])
        add(
            "critical",
            "系统层·总量",
            f"{len(running)} 个 AI 客户端同时在跑，合计常驻 {ap.human(total_mem)}：{names}",
            "同一时间只留一个主用，其余退出；这是最有效的一步",
        )
    elif running:
        add("ok", "系统层·总量", f"{len(running)} 个客户端在跑，合计 {ap.human(total_mem)}", "—")

    # 逐应用
    for a in ctx["apps"]:
        n = a["name"]
        if a["process_mem"] > TH["app_mem_critical"]:
            add(
                "critical",
                f"{n}·内存",
                f"{a['process_count']} 个进程常驻 {ap.human(a['process_mem'])}",
                "进程数偏多，关掉多余的窗口与工作区后重启该客户端",
            )
        elif a["process_mem"] > TH["app_mem_warn"]:
            add(
                "warn",
                f"{n}·内存",
                f"{a['process_count']} 个进程常驻 {ap.human(a['process_mem'])}",
                "还能接受，注意别再多开窗口",
            )

        if a["data_size"] > TH["app_data_critical"]:
            add(
                "critical",
                f"{n}·数据",
                f"数据目录合计 {ap.human(a['data_size'])}",
                "用客户端自带的存储清理入口，别手删数据目录",
            )
        elif a["data_size"] > TH["app_data_warn"]:
            add(
                "warn",
                f"{n}·数据",
                f"数据目录合计 {ap.human(a['data_size'])}",
                "用客户端自带的存储清理入口",
            )

        if a["log_size"] > TH["log_warn"]:
            add(
                "warn",
                f"{n}·日志",
                f"日志 {ap.human(a['log_size'])}",
                "旧轮转日志可以清（清理脚本支持）",
            )

        if a["biggest_session"] and a["biggest_session"]["size"] > TH["session_warn"]:
            add(
                "warn",
                f"{n}·会话",
                f"单个会话产物 {ap.human(a['biggest_session']['size'])}，"
                f"会话合计 {ap.human(a['session_size'])}",
                "在设置里调小「任务保留期限」，只留最近几个",
            )

        if len(a["apps"]) > 1:
            names = "、".join(f"{p.stem if p.suffix else p.name} {ap.app_version(p)}" for p in a["apps"])
            add(
                "warn",
                f"{n}·重复安装",
                f"程序目录下有多份：{names}",
                "旧版连同它的数据目录一起删，别两个都留",
            )

        if len(a["residue"]) > TH["residue_warn"]:
            add(
                "warn",
                f"{n}·残留",
                f"{len(a['residue'])} 个进程残留文件",
                "可安全清理（清理脚本支持）",
            )

        if a["index_size"] > 30 * 1024**2:
            add(
                "warn",
                f"{n}·索引",
                f"索引与变更追踪合计 {ap.human(a['index_size'])}",
                "工作区太大导致，换小目录比清索引有效",
            )

    # 日志报错与性能诊断
    errs = sum(s["error"] for s in ctx["log_stats"])
    ticks = sum(s["perf_tick"] for s in ctx["log_stats"])
    touts = sum(s["timeout_error"] for s in ctx["log_stats"])
    if errs > TH["error_warn"]:
        tail = f"，其中 {touts} 条含 timeout" if touts else ""
        add(
            "warn",
            "日志层·报错",
            f'累计 {errs} 条真错误（"level":"error"）{tail}',
            "反复重试会白烧时间，对照 references/diagnosis.md 的排查表",
        )
    if ticks > TH["tick_warn"]:
        add(
            "warn",
            "日志层·性能诊断",
            f"渲染进程累计写了 {ticks} 条 perf tick（约每秒一条）",
            "性能诊断日志常开会持续吃 CPU 与磁盘写入",
        )

    # 索引层·工作区
    if ctx["ws_files"] is not None:
        if ctx["ws_files"] > TH["ws_critical"]:
            add(
                "critical",
                "索引层·工作区",
                f"当前工作区 {ctx['ws_files']} 个文件 / {ap.human(ctx['ws_size'])}",
                "换一个空目录或只装当前项目的目录当工作区，这是最有效的结构性动作",
            )
        elif ctx["ws_files"] > TH["ws_warn"]:
            add(
                "warn",
                "索引层·工作区",
                f"当前工作区 {ctx['ws_files']} 个文件 / {ap.human(ctx['ws_size'])}",
                "文件偏多，索引与变更检测会变慢",
            )
        else:
            add(
                "ok",
                "索引层·工作区",
                f"当前工作区 {ctx['ws_files']} 个文件 / {ap.human(ctx['ws_size'])}",
                "—",
            )

    f.sort(key=lambda x: SEV_ORDER[x["severity"]])
    return f


# ------------------------------------------------------------------ 输出


def render(ctx: dict, fs: list[dict]) -> str:
    L = []
    a = L.append
    a("=" * 66)
    a("  晚枫AI加速器 · 体检报告")
    a(f"  平台 {platform_label()} · Python {sys.version.split()[0]}")
    a("=" * 66)

    a("\n[系统层]")
    a(f"  物理内存      {ap.human(ctx['mem_total'])}")
    if ctx["swap_total"]:
        a(
            f"  交换空间      {ap.human(ctx['swap_used'])} / {ap.human(ctx['swap_total'])}"
            f"（{ctx['swap_used'] / ctx['swap_total'] * 100:.0f}%）"
        )
    if ctx["load1"] is not None:
        a(f"  Load Average  {ctx['load1']:.2f}（{ctx['cores']} 核）")
    elif ctx["cpu_pct"] is not None:
        a(f"  CPU 使用率    {ctx['cpu_pct']:.0f}%（{ctx['cores']} 核）")
    a(f"  磁盘剩余      {ap.human(ctx['disk_free'])}")

    a("\n[应用总览]  按数据体积排序")
    a(f"  {'应用':<14}{'数据':>10}{'内存':>10}{'进程':>6}{'日志':>9}  状态")
    for x in ctx["apps"]:
        state = "运行中" if x["process_count"] else "未运行"
        a(
            f"  {x['name'][:13]:<14}{ap.human(x['data_size']):>10}"
            f"{ap.human(x['process_mem']):>10}{x['process_count']:>6}"
            f"{ap.human(x['log_size']):>9}  {state}"
        )
    tot_data = sum(x["data_size"] for x in ctx["apps"])
    tot_mem = sum(x["process_mem"] for x in ctx["apps"])
    a(f"  {'合计':<14}{ap.human(tot_data):>10}{ap.human(tot_mem):>10}")

    a("\n[明细]")
    for x in ctx["apps"]:
        if x["data_size"] == 0 and x["process_count"] == 0:
            continue
        a(f"\n  ▸ {x['name']}" + ("（自动发现，未登记）" if x["generic"] else ""))
        for d in x["data_detail"][:4]:
            a(f"      {ap.human(d['size']):>9}  {ap.short(d['path'])}")
        if x["index_detail"]:
            a(
                "      索引："
                + "、".join(f"{i['path']} {ap.human(i['size'])}" for i in x["index_detail"])
            )
        if x["biggest_session"]:
            a(
                f"      最大会话 {ap.human(x['biggest_session']['size'])}"
                f"，会话合计 {ap.human(x['session_size'])}"
            )
        if len(x["apps"]) > 1:
            a("      安装：" + "、".join(p.stem if p.suffix else p.name for p in x["apps"]))

    if ctx["log_stats"]:
        a("\n[日志]")
        for s in ctx["log_stats"]:
            extra = []
            if s["error"]:
                extra.append(f"error={s['error']}")
            if s["perf_tick"]:
                extra.append(f"tick={s['perf_tick']}")
            a(f"  {s['name'][:34]:<36}{ap.human(s['size']):>9}  {' '.join(extra)}")

    a("\n[索引层·工作区]")
    if ctx["ws_files"] is not None:
        a(f"  {ap.short(ctx['ws_path'])}")
        a(f"    {ctx['ws_files']} 个文件 / {ap.human(ctx['ws_size'])}")
    else:
        a("  未统计（加 --deep 开启）")

    a("\n" + "=" * 66)
    a("  结论（按严重度排序）")
    a("=" * 66)
    for x in fs:
        a(f"\n{SEV_ICON[x['severity']]} {x['topic']}")
        a(f"   现象：{x['message']}")
        if x["fix"] != "—":
            a(f"   建议：{x['fix']}")

    bad = sum(1 for x in fs if x["severity"] == "critical")
    warn = sum(1 for x in fs if x["severity"] == "warn")
    a("\n" + "-" * 66)
    a(f"  严重 {bad} 项 / 注意 {warn} 项")
    if bad:
        a("  先把 critical 处理完再看别的，避免在错误的方向上做优化。")
    a("-" * 66)
    return "\n".join(L)


# ------------------------------------------------------------------ 主流程


def collect(only: str | None, deep: bool, workspace: Path | None) -> dict:
    sysm = ap.system_metrics()

    apps = [ap.measure(p) for p in ap.discover(only)]
    apps.sort(key=lambda x: x["data_size"], reverse=True)

    log_stats = []
    for x in apps:
        for lf in x["log_files"]:
            try:
                if lf.stat().st_size <= 30 * 1024**2:
                    log_stats.append(ap.log_stats(lf))
            except OSError:
                pass
    log_stats.sort(key=lambda s: s["size"], reverse=True)

    ws_files = ws_size = None
    ws_path = None
    if deep:
        target = (workspace or Path.cwd()).expanduser().resolve()
        size, n, truncated = ap.dir_size(target, budget=45)
        ws_size = size
        ws_files = None if truncated else n
        ws_path = str(target)

    return {
        **sysm,
        "disk_free": ap.disk_free(),
        "apps": apps,
        "log_stats": log_stats[:8],
        "ws_files": ws_files,
        "ws_size": ws_size,
        "ws_path": ws_path,
    }


def main():
    p = argparse.ArgumentParser(description="晚枫AI加速器 · 只读体检")
    p.add_argument("--deep", action="store_true", help="统计工作区文件数（较慢）")
    p.add_argument("--workspace", help="指定工作区目录，默认当前目录")
    p.add_argument("--app", help="只体检某个客户端，如 workbuddy / qoder / trae")
    p.add_argument("--json", action="store_true", help="输出 JSON")
    args = p.parse_args()

    ws = Path(args.workspace) if args.workspace else None
    ctx = collect(args.app, args.deep, ws)

    if not ctx["apps"]:
        print("没发现任何 AI 客户端数据目录（本机可能没装）。", file=sys.stderr)
        return 2

    fs = judge(ctx)
    if args.json:
        out = {
            "platform": sys.platform,
            "metrics": {k: v for k, v in ctx.items() if k not in ("apps", "log_stats")},
            "apps": [
                {k: v for k, v in a.items() if k not in ("log_files", "raw")}
                for a in ctx["apps"]
            ],
            "findings": fs,
        }
        print(json.dumps(out, ensure_ascii=False, indent=2, default=str))
    else:
        print(render(ctx, fs))
    return 0


if __name__ == "__main__":
    sys.exit(main())
