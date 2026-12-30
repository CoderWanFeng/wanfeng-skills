#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""AI 客户端档案库：跨平台路径生成、自动发现、通用度量工具。

被 ai_speed_doctor.py 与 ai_speed_clean.py 共用。

设计原则：
1. 路径按当前操作系统的约定**生成**，不写死某一个平台。
2. 没有登记的新客户端也能被发现（按关键词扫程序目录）。
3. 路径不存在就跳过，不报错。

平台数据目录约定：
    macOS    ~/Library/Application Support/<名>   ~/Library/Caches/<名>   ~/Library/Logs/<名>
    Linux    ~/.config/<名>  ~/.local/share/<名>  ~/.cache/<名>
    Windows  %APPDATA%\\<名>  %LOCALAPPDATA%\\<名>
"""

from __future__ import annotations

import csv
import glob
import io
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

IS_MAC = sys.platform == "darwin"
IS_WIN = sys.platform == "win32"
IS_LINUX = sys.platform.startswith("linux")

HOME = Path.home()


# ------------------------------------------------------------------ 平台根目录


def app_data_root() -> Path:
    if IS_MAC:
        return HOME / "Library" / "Application Support"
    if IS_WIN:
        return Path(os.environ.get("APPDATA") or HOME / "AppData" / "Roaming")
    return Path(os.environ.get("XDG_CONFIG_HOME") or HOME / ".config")


def cache_root() -> Path:
    if IS_MAC:
        return HOME / "Library" / "Caches"
    if IS_WIN:
        return Path(os.environ.get("LOCALAPPDATA") or HOME / "AppData" / "Local")
    return Path(os.environ.get("XDG_CACHE_HOME") or HOME / ".cache")


def log_root() -> Path:
    if IS_MAC:
        return HOME / "Library" / "Logs"
    if IS_WIN:
        return Path(os.environ.get("LOCALAPPDATA") or HOME / "AppData" / "Local")
    return Path(os.environ.get("XDG_STATE_HOME") or HOME / ".local" / "state")


def program_roots() -> list[Path]:
    """可能装程序的地方。"""
    if IS_MAC:
        return [Path("/Applications"), HOME / "Applications"]
    if IS_WIN:
        out = []
        local = os.environ.get("LOCALAPPDATA")
        if local:
            out.append(Path(local) / "Programs")
        for key in ("PROGRAMFILES", "PROGRAMFILES(X86)"):
            v = os.environ.get(key)
            if v:
                out.append(Path(v))
        return out
    return [Path("/opt"), Path("/usr/share"), HOME / ".local" / "share"]


# ------------------------------------------------------------------ 档案

# 字段说明：
#   key          内部标识，命令行 --app 用这个名字
#   name         显示名
#   match        进程命令行里出现这些字符串就算该应用的进程
#   dirnames     在平台应用数据根下的目录名（可给多个别名）
#   slug         家目录下的点目录名，如 "workbuddy" → ~/.workbuddy
#   dot_rel      相对点目录的子路径：logs / index / sessions / residue / config
#   extras       额外要统计的数据目录（写绝对模板，不存在会自动跳过）
#   cache_extras 额外可清理的缓存目录
REGISTRY: list[dict] = [
    {
        "key": "workbuddy",
        "name": "WorkBuddy",
        "match": ["WorkBuddy"],
        "dirnames": ["WorkBuddy", "WorkBuddyExtension", "WorkBuddy AI"],
        "slug": "workbuddy",
        "dot_rel": {
            "logs": ["logs"],
            "index": [
                "file-tree-manifests",
                "file-history",
                "changes-detail",
                "artifact-index",
            ],
            "sessions": "workspace/sessions",
            "residue": ["epoch-marker-*.json"],
            "config": "mcp.json",
        },
    },
    {
        "key": "qoder",
        "name": "Qoder",
        "match": ["Qoder"],
        "dirnames": ["Qoder", "QoderWork", "com.qoder.app.stable"],
        "slug": "qoder",
        "dot_rel": {"logs": ["logs"], "sessions": "sessions"},
    },
    {
        "key": "trae",
        "name": "Trae",
        "match": ["Trae"],
        "dirnames": ["Trae CN", "Trae"],
        "slug": "trae",
        "dot_rel": {"logs": ["logs"], "sessions": "sessions"},
    },
    {
        "key": "codebuddy",
        "name": "CodeBuddy",
        "match": ["CodeBuddy"],
        "dirnames": ["CodeBuddy CN", "CodeBuddy", "CodeBuddyExtension"],
        "slug": "codebuddy",
        "dot_rel": {"logs": ["logs"]},
    },
    {
        "key": "codex",
        "name": "Codex",
        "match": ["codex", "Codex"],
        "dirnames": ["Codex", "com.openai.codex"],
        "slug": "codex",
        "dot_rel": {"logs": ["log", "logs"]},
    },
    {
        "key": "claude",
        "name": "Claude",
        "match": ["Claude"],
        "dirnames": ["Claude"],
        "slug": "claude",
        "dot_rel": {"logs": ["logs"]},
    },
    {
        "key": "chatgpt",
        "name": "ChatGPT",
        "match": ["ChatGPT"],
        "dirnames": ["ChatGPT"],
        "slug": "chatgpt",
        "dot_rel": {"logs": ["logs"]},
    },
    {
        "key": "ima",
        "name": "ima",
        "match": ["ima.copilot"],
        "dirnames": ["ima.copilot", "com.tencent.imamac"],
        "slug": "imacopilot",
        "dot_rel": {},
    },
]

# 未登记的新客户端：程序名里出现这些关键词就自动纳入
GENERIC_KEYWORDS = [
    "GPT", "Claude", "Copilot", "Cursor", "Windsurf", "Kiro",
    "Cline", "Trae", "Qoder", "CodeBuddy", "WorkBuddy", "Codex",
    "Gemini", "Perplexity", "Monica", "Buddy", "Cody", "Aider",
]


# ------------------------------------------------------------------ 工具


def expand(p) -> Path:
    """把 ~ 和 %VAR% 展开成真实路径。"""
    s = os.path.expandvars(str(p))
    return Path(os.path.expanduser(s))


def human(n) -> str:
    if n is None:
        return "-"
    n = float(n)
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if abs(n) < 1024:
            return f"{n:.0f} {unit}" if unit == "B" else f"{n:.1f} {unit}"
        n /= 1024
    return f"{n:.1f} PB"


def short(path) -> str:
    """展示用路径：家目录替换成 ~，Windows 反斜杠统一。"""
    s = str(path)
    h = str(HOME)
    if s.startswith(h):
        s = "~" + s[len(h):]
    return s.replace("\\", "/")


def dir_size(path: Path, budget: float | None = None) -> tuple[int, int, bool]:
    """返回 (字节, 文件数, 是否超时截断)。"""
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


def resolve_paths(items) -> list[Path]:
    """把路径 / 通配符统一展开成存在且去重的列表。

    去重按 (st_dev, st_ino)：macOS 与 Windows 的文件系统默认不区分大小写，
    logs 与 Logs、Codex 与 codex 其实是同一个目录，用字符串比较去不掉，
    用 normcase 在 macOS 上又是空操作，所以只能比 inode。
    """
    out: list[Path] = []
    seen: set[tuple[int, int]] = set()
    for it in items:
        if isinstance(it, Path):
            cands = [it] if it.exists() else []
        else:
            s = os.path.expandvars(str(it))
            cands = [Path(p) for p in glob.glob(os.path.expanduser(s))]
        for c in cands:
            try:
                st = c.stat(follow_symlinks=True)
            except OSError:
                continue
            key = (st.st_dev, st.st_ino)
            if key in seen:
                continue
            seen.add(key)
            out.append(c)
    return out


def run(cmd, timeout: int = 20) -> str:
    """跑命令。cmd 可以是字符串（走 shell）或列表（不走 shell，Windows 用这个避免引号地狱）。"""
    try:
        if isinstance(cmd, (list, tuple)):
            p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        else:
            p = subprocess.run(
                cmd, shell=True, capture_output=True, text=True, timeout=timeout
            )
        return p.stdout.strip()
    except Exception:
        return ""


def _powershell(script: str) -> str:
    exe = shutil.which("powershell") or shutil.which("pwsh")
    if not exe:
        return ""
    return run([exe, "-NoProfile", "-NonInteractive", "-Command", script])


def all_processes() -> list[tuple[int, str, str]]:
    """返回 [(rss_bytes, pid, command)]。"""
    rows: list[tuple[int, str, str]] = []

    if IS_WIN:
        script = (
            "Get-CimInstance Win32_Process | "
            "Select-Object ProcessId,WorkingSetSize,CommandLine | "
            "ConvertTo-Csv -NoTypeInformation"
        )
        out = _powershell(script)
        if out:
            for rec in csv.reader(io.StringIO(out)):
                if not rec or rec[0].strip('"') == "ProcessId":
                    continue
                try:
                    pid = rec[0].strip('"')
                    rss = int(rec[1].strip('"') or 0)
                    cmd = rec[2].strip('"') if len(rec) > 2 else ""
                except (ValueError, IndexError):
                    continue
                rows.append((rss, pid, cmd))
        return rows

    for line in run("ps -Ao rss,pid,command").splitlines()[1:]:
        parts = line.split(None, 2)
        if len(parts) < 3:
            continue
        try:
            rss = int(parts[0])
        except ValueError:
            continue
        rows.append((rss * 1024, parts[1], parts[2]))
    return rows


def system_metrics() -> dict:
    """跨平台系统指标：内存、交换、负载。"""
    m = {
        "mem_total": None,
        "swap_total": None,
        "swap_used": None,
        "load1": None,
        "cpu_pct": None,
        "cores": os.cpu_count() or 1,
        "platform": sys.platform,
    }

    if IS_MAC:
        v = run("sysctl -n hw.memsize")
        if v.isdigit():
            m["mem_total"] = int(v)
        import re

        s = run("sysctl -n vm.swapusage")
        mm = re.search(r"total = ([\d.]+)M\s+used = ([\d.]+)M", s)
        if mm:
            m["swap_total"] = float(mm.group(1)) * 1024 * 1024
            m["swap_used"] = float(mm.group(2)) * 1024 * 1024

    elif IS_LINUX:
        try:
            kv = {}
            with open("/proc/meminfo") as f:
                for line in f:
                    k, _, rest = line.partition(":")
                    kv[k.strip()] = rest.strip().split()[0]
            m["mem_total"] = int(kv.get("MemTotal", 0)) * 1024
            st = int(kv.get("SwapTotal", 0)) * 1024
            sf = int(kv.get("SwapFree", 0)) * 1024
            m["swap_total"], m["swap_used"] = st, st - sf
        except OSError:
            pass

    elif IS_WIN:
        script = (
            "$os=Get-CimInstance Win32_OperatingSystem;"
            "$pf=Get-CimInstance Win32_PageFileUsage;"
            "$cpu=(Get-CimInstance Win32_Processor | "
            "Measure-Object -Property LoadPercentage -Average).Average;"
            "[pscustomobject]@{mem=[int64]$os.TotalVisibleMemorySize*1024;"
            "swapTotal=[int64]((($pf|Measure-Object -Property AllocatedBaseSize -Sum).Sum))*1MB;"
            "swapUsed=[int64]((($pf|Measure-Object -Property CurrentUsage -Sum).Sum))*1MB;"
            "cpu=[double]$cpu} | ConvertTo-Json -Compress"
        )
        out = _powershell(script)
        if out:
            try:
                d = json.loads(out)
                m["mem_total"] = d.get("mem")
                m["swap_total"] = d.get("swapTotal") or None
                m["swap_used"] = d.get("swapUsed") or None
                m["cpu_pct"] = d.get("cpu")
            except (ValueError, TypeError):
                pass

    if not IS_WIN:
        try:
            m["load1"] = os.getloadavg()[0]
        except (OSError, AttributeError):
            pass

    return m


def disk_free() -> int | None:
    try:
        return shutil.disk_usage(str(HOME)).free
    except OSError:
        return None


def count_dirs(p: Path) -> int:
    if not p.is_dir():
        return 0
    try:
        return sum(1 for e in os.scandir(p) if e.is_dir())
    except OSError:
        return 0


def count_files_deep(p: Path) -> int:
    if not p.is_dir():
        return 0
    n = 0
    for _root, _dirs, files in os.walk(p):
        n += len(files)
    return n


# ------------------------------------------------------------------ 发现


def _dot_dir(prof: dict) -> Path | None:
    slug = prof.get("slug")
    if not slug:
        return None
    p = HOME / f".{slug}"
    return p if p.is_dir() else None


def _materialize(prof: dict) -> dict:
    """把档案里声明的候选路径解析成真实存在的路径。"""
    app = {
        "key": prof["key"],
        "name": prof["name"],
        "match": prof.get("match", []),
        "generic": prof.get("generic", False),
    }

    # 数据目录：平台根 + 点目录 + 额外目录
    cands: list = []
    for dn in prof.get("dirnames", []):
        cands.append(app_data_root() / dn)
    dot = _dot_dir(prof)
    if dot:
        cands.append(dot)
        if IS_LINUX:
            cands.append(HOME / ".local" / "share" / prof["slug"])
    for e in prof.get("extras", []):
        cands.append(e)
    app["data_paths"] = resolve_paths(cands)

    # 日志目录：数据目录下的 logs/log/Logs
    logs: list = []
    for base in app["data_paths"]:
        for name in ("logs", "log", "Logs"):
            logs.append(base / name)
    logs.append(log_root() / prof["name"])
    app["log_paths"] = [p for p in resolve_paths(logs) if p.is_dir()]

    # 缓存目录：平台缓存根 + 额外
    caches: list = []
    for dn in prof.get("dirnames", []):
        caches.append(cache_root() / dn)
    if prof.get("slug"):
        caches.append(cache_root() / prof["slug"])
    caches.append(cache_root() / f"{prof['name']}*")
    caches.append(log_root() / f"{prof['name']}*")
    for e in prof.get("cache_extras", []):
        caches.append(e)
    app["cache_paths"] = resolve_paths(caches)

    # 点目录下的子结构（索引 / 会话 / 残留 / 配置）
    rel = prof.get("dot_rel", {})
    app["index_paths"] = []
    app["session_path"] = None
    app["residue_paths"] = []
    if dot:
        for sub in rel.get("index", []):
            p = dot / sub
            if p.exists():
                app["index_paths"].append(p)
        sess = rel.get("sessions")
        if sess:
            p = dot / sess
            if p.is_dir():
                app["session_path"] = p
        for pat in rel.get("residue", []):
            for hit in glob.glob(str(dot / pat)):
                app["residue_paths"].append(Path(hit))

    # 程序本体
    bundles: list[Path] = []
    for root in program_roots():
        for dn in prof.get("dirnames", []):
            if IS_MAC:
                bundles += [Path(p) for p in glob.glob(str(root / f"{dn}*.app"))]
            else:
                for pat in (dn, f"{dn}*"):
                    bundles += [Path(p) for p in glob.glob(str(root / pat))]
    app["apps"] = [b for b in bundles if b.exists()]
    app["installed"] = bool(app["apps"])
    app["present"] = app["installed"] or bool(app["data_paths"])
    return app


def _generic_profiles(covered: set[str]) -> list[dict]:
    """扫程序目录，把没登记但名字像 AI 客户端的纳进来。"""
    seen: dict[str, Path] = {}
    for root in program_roots():
        if not root.is_dir():
            continue
        try:
            entries = list(root.iterdir())
        except OSError:
            continue
        for e in entries:
            name = e.stem if e.suffix.lower() == ".app" else e.name
            if not any(k.lower() in name.lower() for k in GENERIC_KEYWORDS):
                continue
            key = "".join(ch for ch in name.lower() if ch.isalnum())
            if any(c and (c in key or key in c) for c in covered):
                continue
            seen.setdefault(key, e)

    out = []
    for key, entry in seen.items():
        name = entry.stem if entry.suffix.lower() == ".app" else entry.name
        out.append(
            {
                "key": key,
                "name": name,
                "match": [name],
                "dirnames": [name],
                "slug": name.lower().replace(" ", ""),
                "generic": True,
            }
        )
    return out


def discover(only: str | None = None) -> list[dict]:
    """返回本机实际存在的 AI 客户端（按数据体积无关的固定顺序）。"""
    covered = {p["key"] for p in REGISTRY}
    profiles = [_materialize(p) for p in REGISTRY]
    profiles += [_materialize(p) for p in _generic_profiles(covered)]
    present = [p for p in profiles if p["present"]]
    if only:
        present = [p for p in present if p["key"] == only]
    return present


def measure(app: dict) -> dict:
    """测量一个应用：数据体积、进程、日志、索引、会话、残留。"""
    procs = all_processes()
    hits = [r for r in procs if any(m in r[2] for m in app.get("match", []))]

    data_total = 0
    data_detail = []
    for p in app["data_paths"]:
        size, files, _ = dir_size(p)
        data_total += size
        data_detail.append({"path": p, "size": size, "files": files})
    data_detail.sort(key=lambda x: x["size"], reverse=True)

    bundle_total = 0
    for p in app["apps"]:
        size, _, _ = dir_size(p)
        bundle_total += size

    logs_total = 0
    log_files = []
    for lp in app["log_paths"]:
        size, _f, _ = dir_size(lp)
        logs_total += size
        try:
            for e in lp.rglob("*.log"):
                if e.is_file():
                    log_files.append(e)
        except OSError:
            pass
    log_files.sort(key=lambda p: p.stat().st_size, reverse=True)

    index_total = 0
    index_detail = []
    for p in app["index_paths"]:
        size, files, _ = dir_size(p)
        index_total += size
        index_detail.append({"path": p.name, "size": size, "files": files})

    session_total = 0
    biggest_session = None
    if app.get("session_path"):
        sp = app["session_path"]
        session_total, _, _ = dir_size(sp)
        kids = []
        try:
            for e in sp.iterdir():
                if e.is_dir():
                    s, _, _ = dir_size(e)
                    kids.append({"name": e.name, "size": s})
        except OSError:
            pass
        kids.sort(key=lambda x: x["size"], reverse=True)
        biggest_session = kids[0] if kids else None

    return {
        "key": app["key"],
        "name": app["name"],
        "generic": app["generic"],
        "installed": app["installed"],
        "process_count": len(hits),
        "process_mem": sum(r[0] for r in hits),
        "bundle_size": bundle_total,
        "data_size": data_total,
        "data_detail": data_detail,
        "log_size": logs_total,
        "log_files": log_files[:3],
        "index_size": index_total,
        "index_detail": index_detail,
        "session_size": session_total,
        "biggest_session": biggest_session,
        "residue": app["residue_paths"],
        "apps": app["apps"],
        "cache_paths": app["cache_paths"],
        "raw": app,
    }


def log_stats(path: Path) -> dict:
    """统计单个日志文件。

    两个已知陷阱（见 references/diagnosis.md）：
      - '"isError":false' 是成功，不能算 error
      - perf 指标里的 'timeout=2' 是正常数值，只在 error 行里统计
    """
    st = {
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
                    st["error"] += 1
                    if "timeout" in line:
                        st["timeout_error"] += 1
                if '"isError":true' in line:
                    st["is_error_true"] += 1
                if "[perf] [tick]" in line:
                    st["perf_tick"] += 1
    except OSError:
        pass
    return st


def app_version(path: Path) -> str:
    """尽量取版本号，取不到就返回 ?。"""
    try:
        if IS_MAC:
            v = run(f'defaults read "{path}/Contents/Info.plist" CFBundleShortVersionString')
            return v or "?"
        if IS_WIN:
            exe = next(path.glob("*.exe"), None)
            if exe:
                v = run(
                    [
                        "powershell",
                        "-NoProfile",
                        "-NonInteractive",
                        "-Command",
                        f"(Get-Item '{exe}').VersionInfo.ProductVersion",
                    ]
                )
                return v or "?"
    except Exception:
        pass
    return "?"
