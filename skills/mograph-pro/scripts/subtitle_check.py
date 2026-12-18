#!/usr/bin/env python3
"""字幕校订：按内置术语表比对 SRT 里的品牌名 / 专业名词写法，列疑点给用户确认。

做两件事，分开跑：

  1) 只体检（默认）——扫出「写法与规范不一致」的词，出一份可直接贴给用户看的清单。
     python3 scripts/subtitle_check.py --srt 字幕.srt --report 字幕校订建议.md --json 字幕疑点.json

  2) 按用户决定出校订版 SRT——时间码一个不动，只换文字，原件保留。
     python3 scripts/subtitle_check.py --srt 字幕.srt --apply 字幕决定.json --out 字幕-校订.srt

decisions.json 格式（cue 是字幕块序号，从 1 开始）：
    {"decisions": [
       {"cue": 3, "from": "chatgpt", "action": "fix"},
       {"cue": 7, "from": "Hugginface", "action": "keep"}
    ]}

判定口径：比对时忽略大小写、空格、连字符、点，所以 chatgpt / Chat GPT / CHATGPT
和 ChatGPT 算同一个词——写法对不对才报疑点，不报「是不是另一个意思」。
表外的词不报错，只列进「待判断候选」交给 Agent 看。

退出码：0 正常 / 2 参数错 / 3 读不到字幕 / 4 写文件失败 / 5 决定文件非法
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys

TERM_FILE = "references/terminology.json"

# 一个「词」：字母开头，允许中间带 . 或 -（Node.js / GPT-4 / iOS 都算一个词）
WORD_RE = re.compile(r"[A-Za-z][A-Za-z0-9]*(?:[.\-][A-Za-z0-9]+)*")
# 最多几个连续词拼起来查一次表（"Chat GPT" 这种带空格的）
MAX_PHRASE = 4

CJK = re.compile(r"[\u4e00-\u9fff\u3000-\u303f\uff00-\uffef]")

# 常见英文虚词 / 句首词——首字母大写但不是专名，别塞进「待判断候选」里
STOPWORDS = {
    "the", "a", "an", "and", "but", "so", "now", "then", "if", "this", "that",
    "these", "those", "it", "we", "you", "i", "he", "she", "they", "there",
    "here", "when", "what", "where", "who", "why", "how", "yes", "no", "ok",
    "okay", "let", "use", "try", "just", "also", "for", "with", "from", "can",
    "will", "would", "should", "could", "because", "however", "actually",
    "basically", "finally", "first", "second", "third", "one", "two", "three",
    "my", "your", "his", "her", "their", "our", "not", "all", "some", "any",
    "every", "each", "more", "most", "very", "much", "many", "still", "only",
    "before", "after", "again", "once", "while", "both", "other", "such",
    "next", "last", "next", "new", "old", "good", "great", "nice", "sure",
    "right", "well", "yeah", "hello", "hi", "bye", "thanks", "please",
    "make", "make", "take", "give", "know", "think", "see", "look", "want",
    "need", "like", "help", "work", "thing", "stuff", "people", "time", "day",
    "way", "part", "case", "point", "problem", "example", "yes",
}


def die(message, code=1):
    """出错就往 stderr 打一行人话，再按约定的退出码退出。"""
    print(f"错误：{message}", file=sys.stderr)
    sys.exit(code)


def norm(text):
    """归一化：忽略大小写、空格、连字符、点、中点。比对专用，不用于展示。"""
    return re.sub(r"[ \-·•\.]", "", text).lower()


def script_dir():
    return os.path.dirname(os.path.abspath(__file__))


def load_terms(path):
    """读术语表 → (索引 key→词条, 词条列表)。索引含规范名与所有别名。"""
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except FileNotFoundError:
        die(f"读不到术语表：{path}", 3)
    except json.JSONDecodeError as exc:
        die(f"术语表不是合法 JSON：{path}（{exc}）", 3)

    terms = data.get("terms") or []
    index = {}
    for item in terms:
        name = (item.get("name") or "").strip()
        if not name:
            continue
        entry = {
            "canonical": name,
            "kind": item.get("kind") or "term",
            "note": item.get("note") or "",
            "alias": False,
        }
        index.setdefault(norm(name), entry)
        for alias in item.get("aliases") or []:
            alias = str(alias).strip()
            if not alias:
                continue
            key = norm(alias)
            if key in index:
                continue
            index[key] = {
                "canonical": name,
                "kind": item.get("kind") or "term",
                "note": item.get("note") or "",
                "alias": True,
            }
    return index, terms


def parse_srt_blocks(path):
    """按原样切出字幕块：[(序号, 时间码行, [正文行...])]，顺序与原文一致。"""
    try:
        with open(path, encoding="utf-8-sig") as f:
            content = f.read()
    except FileNotFoundError:
        die(f"读不到字幕文件：{path}", 3)
    except UnicodeDecodeError:
        die(f"字幕文件不是 UTF-8 文本：{path}", 3)

    blocks = []
    current = []
    for line in content.replace("\r\n", "\n").replace("\r", "\n").split("\n"):
        if line.strip() == "":
            if current:
                blocks.append(current)
                current = []
            continue
        current.append(line)
    if current:
        blocks.append(current)

    out = []
    for block in blocks:
        idx = None
        if block[0].strip().isdigit():
            idx = int(block[0].strip())
            rest = block[1:]
        else:
            rest = block
        if not rest or "-->" not in rest[0]:
            continue
        out.append((idx if idx is not None else len(out) + 1, rest[0], rest[1:]))
    if not out:
        die(f"字幕文件里没解析出任何字幕块：{path}", 3)
    return out


def walk(text, index):
    """扫一条字幕正文。返回 (命中表内的段, 未命中的单词)。

    组合优先：先按最长连续词去查表（"Chat GPT" 整体命中 ChatGPT），
    命中不了才退到单词，再不行就当未知词交出去。
    """
    words = [(m.group(0), m.start(), m.end()) for m in WORD_RE.finditer(text)]
    hits = []
    unknowns = []
    i = 0
    while i < len(words):
        matched = None
        upper = min(len(words), i + MAX_PHRASE)
        for j in range(upper, i, -1):
            phrase = " ".join(words[k][0] for k in range(i, j))
            entry = index.get(norm(phrase))
            if entry:
                matched = (j, phrase, entry)
                break
        if matched:
            j, phrase, entry = matched
            original = " ".join(words[k][0] for k in range(i, j))
            if original != entry["canonical"]:
                hits.append(
                    {
                        "from": original,
                        "to": entry["canonical"],
                        "kind": entry["kind"],
                        "note": entry["note"],
                        "alias_hit": entry["alias"],
                    }
                )
            i = j
            continue
        unknowns.append(words[i][0])
        i += 1
    return hits, unknowns


def find_in_cue(text, index):
    """在一条字幕正文里找写法可疑的词。返回疑点列表。"""
    hits, _unknowns = walk(text, index)
    # 同一条字幕里同一个词只报一次（取最靠前的那处）
    seen = {}
    for hit in hits:
        key = norm(hit["from"])
        if key not in seen:
            seen[key] = hit
    return list(seen.values())


def diff_label(original, canonical, alias_hit):
    """说清差在哪：大小写 / 空格 / 连字符，还是疑似错拼。"""
    if alias_hit:
        return "疑似错拼或旧写法"
    if original.lower() == canonical.lower():
        return "大小写不一致"
    a = original.replace(" ", "")
    b = canonical.replace(" ", "")
    if a.lower() == b.lower():
        return "空格 / 连字符 / 点不一致"
    if a.replace("-", "").replace(".", "").lower() == b.replace("-", "").replace(".", "").lower():
        return "连字符 / 点不一致"
    return "写法不一致"


def collect_candidates(blocks, index):
    """表外但形态像专名的词——交给 Agent 判断，不直接报错。"""
    counter = {}
    for _idx, _tc, text_lines in blocks:
        text = "\n".join(text_lines)
        _hits, unknowns = walk(text, index)
        for word in unknowns:
            if len(word) < 3:
                continue
            if word.islower() and not any(ch.isdigit() for ch in word):
                continue
            if CJK.search(word):
                continue
            if word.lower() in STOPWORDS:
                continue
            counter[word] = counter.get(word, 0) + 1
    return sorted(counter.items(), key=lambda kv: (-kv[1], kv[0]))


def build_report(issues, candidates, srt_path, term_count, limit):
    lines = []
    lines.append("# 字幕校订建议")
    lines.append("")
    lines.append(f"- 字幕：`{srt_path}`")
    lines.append(f"- 术语表：`{TERM_FILE}`（{term_count} 条）")
    lines.append(f"- 确定疑点：{len(issues)} 处")
    lines.append(f"- 待判断候选：{len(candidates)} 个")
    lines.append("")

    lines.append("## 一、确定疑点（写法与规范不一致）")
    lines.append("")
    if not issues:
        lines.append("没有发现写法不一致的专名。")
    else:
        lines.append("| # | 字幕块 | 现在写的 | 建议改成 | 差在哪 | 类型 |")
        lines.append("|---|--------|---------|---------|--------|------|")
        for n, it in enumerate(issues, 1):
            lines.append(
                "| {n} | 第 {cue} 条 | `{frm}` | `{to}` | {diff} | {kind} |".format(
                    n=n,
                    cue=it["cue"],
                    frm=it["from"],
                    to=it["to"],
                    diff=diff_label(it["from"], it["to"], it["alias_hit"]),
                    kind=it["kind"],
                )
            )
    lines.append("")

    lines.append("## 二、待判断候选（术语表里没有，等 AI 看一眼）")
    lines.append("")
    if not candidates:
        lines.append("没有需要额外判断的词。")
    else:
        lines.append("这些词术语表里没收，不算错，先别动。AI 逐个看一眼，确认确实写错再补进术语表。")
        lines.append("")
        lines.append("| 词 | 出现次数 |")
        lines.append("|----|---------|")
        for word, cnt in candidates[:limit]:
            lines.append(f"| `{word}` | {cnt} |")
        if len(candidates) > limit:
            lines.append(f"| …… 还有 {len(candidates) - limit} 个 | |")
    lines.append("")

    lines.append("## 三、怎么用")
    lines.append("")
    lines.append("1. 把上面「确定疑点」整段贴给用户，让用户逐条说改还是保留（保留 = 故意的或口语说法）。")
    lines.append("2. 用户的决定写成 decisions.json：")
    lines.append("")
    lines.append("```json")
    lines.append('{"decisions": [')
    lines.append('  {"cue": 3, "from": "chatgpt", "action": "fix"},')
    lines.append('  {"cue": 7, "from": "Hugginface", "action": "keep"}')
    lines.append("]}")
    lines.append("```")
    lines.append("")
    lines.append("3. 出校订版：")
    lines.append("")
    lines.append("```bash")
    lines.append("python3 scripts/subtitle_check.py --srt 字幕.srt --apply 字幕决定.json --out 字幕-校订.srt")
    lines.append("```")
    lines.append("")
    lines.append("时间码一个不动，只换文字；原字幕文件保留不动。")
    lines.append("")
    return "\n".join(lines)


def build_pattern(text):
    """把要替换的词编成正则：词间允许夹空格或标点，"Chat GPT" 也能替掉 "Chat, GPT"。"""
    parts = [re.escape(p) for p in text.split()]
    if len(parts) == 1:
        return r"\b" + parts[0] + r"\b"
    return r"\b" + r"[\s,，、;；:：]*".join(parts) + r"\b"


def apply_decisions(blocks, decisions, index):
    """按决定替换文字，返回 (新块, 改动清单)。原件不动。"""
    by_cue = {}
    for d in decisions:
        cue = d.get("cue")
        by_cue.setdefault(cue, []).append(d)

    valid_cues = {cue for cue, _tc, _tl in blocks}
    for cue in by_cue:
        if cue not in valid_cues:
            die(
                f"决定文件里的字幕块 {cue} 在字幕文件里不存在"
                f"（该文件共 {len(valid_cues)} 块）",
                5,
            )

    changes = []
    new_blocks = []
    for cue, tc, text_lines in blocks:
        items = by_cue.get(cue)
        if not items:
            new_blocks.append((cue, tc, list(text_lines)))
            continue
        text = "\n".join(text_lines)
        for d in items:
            action = (d.get("action") or "fix").lower()
            frm = d.get("from")
            if not frm:
                die(f"决定里缺 from：{json.dumps(d, ensure_ascii=False)}", 5)
            pattern = build_pattern(frm)
            if not re.search(pattern, text):
                die(
                    f"第 {cue} 条字幕里找不到 {frm!r}，先核对决定文件（原文现在是：{text!r}）",
                    5,
                )
            if action == "keep":
                changes.append({"cue": cue, "from": frm, "to": frm, "action": "keep"})
                continue
            to = d.get("to")
            if not to:
                entry = index.get(norm(frm))
                to = entry["canonical"] if entry else ""
            if not to:
                die(f"术语表里查不到 {frm!r} 的规范写法，请在决定文件里显式写 to", 5)
            text = re.sub(pattern, lambda _m: to, text)
            changes.append({"cue": cue, "from": frm, "to": to, "action": "fix"})
        new_blocks.append((cue, tc, text.split("\n")))
    return new_blocks, changes


def write_srt(blocks, path, keep_bom):
    """写出 SRT，保持原块结构与时间码。"""
    out = []
    for cue, tc, text_lines in blocks:
        out.append(str(cue))
        out.append(tc)
        out.extend(text_lines)
        out.append("")
    body = "\n".join(out)
    try:
        with open(path, "w", encoding="utf-8-sig" if keep_bom else "utf-8", newline="\n") as f:
            f.write(body)
    except OSError as exc:
        die(f"写文件失败：{path}（{exc}）", 4)


def main():
    ap = argparse.ArgumentParser(
        description="按术语表校订 SRT 里的品牌名 / 专业名词写法（先体检，用户确认后再改）"
    )
    ap.add_argument("--srt", required=True, help="待校订的 SRT 字幕文件")
    ap.add_argument("--terms", default=None, help=f"术语表路径（默认 {TERM_FILE}）")
    ap.add_argument("--report", default=None, help="输出 Markdown 报告")
    ap.add_argument("--json", dest="json_out", default=None, help="输出疑点 JSON")
    ap.add_argument("--apply", dest="apply_file", default=None, help="用户决定文件 decisions.json")
    ap.add_argument("--out", default=None, help="校订版 SRT 输出路径（配合 --apply）")
    ap.add_argument("--max-candidates", type=int, default=20, help="待判断候选最多列几个")
    ap.add_argument("--ignore", default="", help="要屏蔽的术语，逗号分隔（忽略大小写与空格匹配）")
    args = ap.parse_args()

    terms_path = args.terms or os.path.join(script_dir(), "..", TERM_FILE)
    index, term_list = load_terms(terms_path)
    for raw in (args.ignore or "").split(","):
        key = norm(raw.strip())
        if key:
            index.pop(key, None)
    blocks = parse_srt_blocks(args.srt)

    issues = []
    for cue, _tc, text_lines in blocks:
        text = "\n".join(text_lines)
        for hit in find_in_cue(text, index):
            item = dict(hit)
            item["cue"] = cue
            item["diff"] = diff_label(hit["from"], hit["to"], hit["alias_hit"])
            issues.append(item)

    if args.apply_file:
        try:
            with open(args.apply_file, encoding="utf-8") as f:
                payload = json.load(f)
        except FileNotFoundError:
            die(f"读不到决定文件：{args.apply_file}", 5)
        except json.JSONDecodeError as exc:
            die(f"决定文件不是合法 JSON：{args.apply_file}（{exc}）", 5)
        decisions = payload.get("decisions")
        if not isinstance(decisions, list):
            die("决定文件里缺 decisions 数组", 5)
        new_blocks, changes = apply_decisions(blocks, decisions, index)
        if not args.out:
            die("用 --apply 时必须给 --out 指定校订版输出路径", 2)
        with open(args.srt, "rb") as f:
            keep_bom = f.read(3) == b"\xef\xbb\xbf"
        write_srt(new_blocks, args.out, keep_bom)
        fixed = [c for c in changes if c["action"] == "fix"]
        kept = [c for c in changes if c["action"] == "keep"]
        print(f"✓ 校订完成：{args.out}")
        print(f"  改 {len(fixed)} 处，保留 {len(kept)} 处；原文件 {args.srt} 未动")
        for c in fixed:
            print(f"  第 {c['cue']} 条：{c['from']} → {c['to']}")
        for c in kept:
            print(f"  第 {c['cue']} 条：{c['from']}（用户说保留，照原样）")
        return 0

    candidates = collect_candidates(blocks, index)
    if args.report:
        report = build_report(issues, candidates, args.srt, len(term_list), args.max_candidates)
        try:
            with open(args.report, "w", encoding="utf-8") as f:
                f.write(report)
        except OSError as exc:
            die(f"写文件失败：{args.report}（{exc}）", 4)
        print(f"✓ 报告已写：{args.report}")

    if args.json_out:
        payload = {
            "srt": args.srt,
            "issues": issues,
            "candidates": [{"word": w, "count": c} for w, c in candidates],
        }
        try:
            with open(args.json_out, "w", encoding="utf-8") as f:
                json.dump(payload, f, ensure_ascii=False, indent=2)
        except OSError as exc:
            die(f"写文件失败：{args.json_out}（{exc}）", 4)
        print(f"✓ 疑点已写：{args.json_out}")

    print(f"确定疑点 {len(issues)} 处，待判断候选 {len(candidates)} 个")
    return 0


if __name__ == "__main__":
    sys.exit(main())
