#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""晚枫 AI 带货视频 · 逐句配音（V1 系统电子音，零依赖）

把「口播稿.md」按 9 句逐句合成语音，再按渲染器的场景时间轴（按每句字数占比分配
到 24.6 秒）拼成一条「口播全轨.m4a」——每一句都从对应场景切换的时间点开口，
不会因为整段朗读而越说越对不上画面。

用法：
  python3 tts_voice.py --script "<工程>/口播稿.md" --out "<工程>/口播全轨.m4a"
  python3 tts_voice.py --script 口播稿.md --voice Tingting --rate 180

退出码：0 = 已生成；2 = 当前系统没有 say（已导出纯文本，请用别的 TTS 生成整轨）。
只用标准库 + macOS 自带 say + ffmpeg/ffprobe。
"""
from __future__ import annotations

import argparse
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

TOTAL = 24.6          # 成片总时长（与渲染器一致）


def clean(text: str) -> str:
    text = re.sub(r"^---\s*\n.*?\n---\s*\n", "", text, flags=re.S)
    text = re.sub(r"<!--[\s\S]*?-->", "", text)
    out = []
    for line in text.splitlines():
        if re.match(r"^\s*\|[\s\-:|]+\|\s*$", line):
            continue
        if re.match(r"^\s*#{1,6}\s", line):
            continue
        out.append(re.sub(r"[*_`>#]", "", line))
    return "\n".join(out)


def load_lines(path: Path) -> list[str]:
    lines = [l.strip() for l in clean(path.read_text(encoding="utf-8", errors="replace")).splitlines() if l.strip()]
    lines = [l for l in lines if not l.startswith(("http://", "https://", "自检："))]
    return lines[:9]


def scene_starts(lines: list[str], total: float) -> list[float]:
    """与 build_sales_bright.py 相同的时长分配：按每句字数占比。"""
    w = [max(4, len(re.sub(r"\s", "", s))) for s in lines]
    s = float(sum(w)) or 1.0
    starts, acc = [], 0.0
    for x in w:
        starts.append(total * acc / s)
        acc += x
    return starts


def probe_dur(path: Path) -> float:
    r = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "csv=p=0", str(path)],
        capture_output=True, text=True)
    try:
        return float(r.stdout.strip())
    except ValueError:
        return 0.0


def synth(text: str, voice: str, rate: int | None, out: Path) -> bool:
    def run(v: str):
        cmd = ["say", "-o", str(out)]
        if rate:
            cmd += ["-r", str(rate)]
        if v:
            cmd += ["-v", v]
        return subprocess.run(cmd + [text], capture_output=True, text=True)

    r = run(voice)
    if r.returncode != 0 and voice:
        # 音色名在这台机器上不存在时退回系统默认音色，并提醒一次
        print("  ⚠ 音色 %s 不可用（%s），改用系统默认音色" % (voice, r.stderr.strip()[:60]))
        r = run("")
    if r.returncode != 0:
        print("  ✗ say 合成失败：%s" % r.stderr.strip()[:120])
        return False
    return out.exists() and out.stat().st_size > 0


def main() -> int:
    ap = argparse.ArgumentParser(description="晚枫 AI 带货视频 · 逐句配音")
    ap.add_argument("--script", required=True, help="口播稿.md 路径")
    ap.add_argument("--out", help="输出 口播全轨.m4a 路径（默认与口播稿同目录）")
    ap.add_argument("--voice", default="Tingting", help="say 音色名，默认 Tingting")
    ap.add_argument("--rate", type=int, default=0, help="say 语速（词/分），0 = 系统默认 180")
    ap.add_argument("--total", type=float, default=TOTAL, help="成片总秒数，默认 24.6")
    ap.add_argument("--no-fit", action="store_true", help="不自动调速，超窗只警告")
    a = ap.parse_args()

    script = Path(a.script).expanduser()
    if not script.exists():
        print("对不起，没找到口播稿：%s" % script)
        return 1
    lines = load_lines(script)
    if not lines:
        print("口播稿里没有可朗读的句子（是否被注释掉了？）")
        return 1

    out = Path(a.out).expanduser() if a.out else script.parent / "口播全轨.m4a"

    if not shutil.which("say"):
        plain = script.with_name("口播稿-纯文本.txt")
        plain.write_text("\n\n".join(lines) + "\n", encoding="utf-8")
        print("当前系统没有 macOS 的 say，已把 9 句导出到：%s" % plain)
        print("请用别的 TTS 工具把这份纯文本合成语音，再命名为「口播全轨.m4a」放回工程根目录。")
        return 2
    if not shutil.which("ffmpeg"):
        print("缺 ffmpeg，无法拼接音轨。请先安装 ffmpeg（brew install ffmpeg）。")
        return 1

    starts = scene_starts(lines, a.total)
    wins = [(starts[i + 1] if i + 1 < len(starts) else a.total) - starts[i]
            for i in range(len(lines))]
    tmp = Path(tempfile.mkdtemp(prefix="sales-tts-"))
    files, durs = [], []
    try:
        rate = a.rate or 180

        def synth_all(rt):
            fs, ds = [], []
            for i, line in enumerate(lines):
                p = tmp / ("s%02d.aiff" % (i + 1))
                if not synth(line, a.voice, rt if rt else None, p):
                    return None, None
                fs.append(p)
                ds.append(probe_dur(p))
            return fs, ds

        files, durs = synth_all(rate)
        if files is None:
            return 1
        # 超窗时按最长那一句算需要的倍速，整体提速重合成（最多 2 次，上限 300 wpm）
        if not a.no_fit:
            for _ in range(2):
                k = max(d / w for d, w in zip(durs, wins))
                if k <= 1.03:
                    break
                new_rate = min(300, int(round(rate * k * 1.04)))
                if new_rate <= rate:
                    break
                print("  朗读超窗（最长 %.2f× 窗口），语速 %d → %d wpm 重合成" % (k, rate, new_rate))
                rate = new_rate
                files, durs = synth_all(rate)
                if files is None:
                    return 1

        print("口播稿 %d 句 | 成片 %.1fs | 音色 %s | 语速 %d wpm"
              % (len(lines), a.total, a.voice or "默认", rate))
        for i, (d, line) in enumerate(zip(durs, lines)):
            win = wins[i]
            flag = ""
            cn = len(re.findall(r"[\u4e00-\u9fff]", line))
            if d > win + 0.08:
                keep = max(4, int(cn * win / d))
                flag = "  ⚠ 超窗 %.2fs（会被下一句压住）建议砍到 ≤%d 字" % (d - win, keep)
            print("  第 %d 句 %.2fs / 窗口 %.2fs  起 %.2fs  %s%s"
                  % (i + 1, d, win, starts[i], line[:18], flag))

        n = len(files)
        parts, labels = [], []
        for i, (p, st) in enumerate(zip(files, starts)):
            ms = int(round(st * 1000))
            parts.append("[%d:a]aresample=48000,aformat=channel_layouts=stereo,adelay=%d|%d[a%d]"
                         % (i, ms, ms, i))
            labels.append("[a%d]" % i)
        fc = ";".join(parts + ["%samix=inputs=%d:normalize=0:duration=longest[mix]"
                               % ("".join(labels), n),
                               "[mix]apad=whole_dur=%.3f,atrim=0:%.3f[out]"
                               % (a.total, a.total)])
        cmd = ["ffmpeg", "-y", "-v", "error"]
        for p in files:
            cmd += ["-i", str(p)]
        cmd += ["-filter_complex", fc, "-map", "[out]",
                "-c:a", "aac", "-b:a", "160k", "-ar", "48000", "-ac", "2",
                "-t", "%.3f" % a.total, str(out)]
        r = subprocess.run(cmd, capture_output=True, text=True)
        if r.returncode != 0:
            print("ffmpeg 拼轨失败：\n%s" % r.stderr.strip()[:400])
            return 1
        print("已生成：%s（%.2fs）" % (out, probe_dur(out)))
        return 0
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
