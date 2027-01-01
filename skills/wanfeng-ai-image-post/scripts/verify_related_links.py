# -*- coding: utf-8 -*-
"""晚枫AI贴图 · 校验 01-免费用AI 与 02-返佣AI 文案的【相关阅读】块。
（工作室 src/verify_related_links.py 的 --root 版，校验逻辑一致。）

逐份检查：
1. 【相关阅读】只出现 1 次；
2. 三个链接各出现 1 次，且都在【相关阅读】之后；
3. 全文以第三个链接结尾（不带结尾换行）；
4. 块内是 标题、链接1、链接2、链接3 中间各一空行，块与前文空一行。

末尾可能还跟着「发布：<链接>」行（发出去之后把线上链接记在文案最后一行）。
这行不算相关阅读块，校验前先剥掉、单独校格式；同一期跨号发布可连续多行。

另外校验两个生成器的模板常量与这段格式一致（生成器不存在时跳过并提示）。
份数是活数字；06/07 等不挂阅读块的栏目不在本脚本扫描范围。

跑法：/usr/bin/python3 verify_related_links.py --root <小绿书根>
"""
import argparse
import glob
import io
import os
import re
import sys

LINKS = [
    "https://mp.weixin.qq.com/s/WlaRqVkplgkH5_W3kxYMwg",
    "https://mp.weixin.qq.com/s/0CdoTTp5fXtkG7-xnJ3uSg",
    "https://mp.weixin.qq.com/s/hyeBohkvd7FQAneoUyYriA",
]
EXPECT_BLOCK = "【相关阅读】\n\n" + "\n\n".join(LINKS)

# 末尾「发布：<线上链接>」行，同一期跨号发布时可连续多行
PUBLISH_RE = re.compile(r"\n\n发布：(https://mp\.weixin\.qq\.com/\S+)$")


def split_publish(s):
    """把末尾连续的「发布：<链接>」行全部剥掉，返回（正文, 这些行本身的错误）。"""
    t = s.rstrip("\n")
    errs = []
    while True:
        m = PUBLISH_RE.search(t)
        if not m:
            break
        if not m.group(1).startswith("https://mp.weixin.qq.com/"):
            errs.append("「发布：」后面不是 mp.weixin.qq.com 链接")
        t = t[:m.start()]
    if t == s.rstrip("\n"):
        return s, []
    return t, errs


def check_file(p, base):
    errs = []
    s = io.open(p, encoding="utf-8").read()
    rel = os.path.relpath(p, os.path.dirname(base))
    s, pub_errs = split_publish(s)
    errs += pub_errs
    if s.count("【相关阅读】") != 1:
        errs.append("【相关阅读】出现 %d 次" % s.count("【相关阅读】"))
    if not s.endswith(EXPECT_BLOCK):
        errs.append("末尾不是标准相关阅读块")
    if s != s.rstrip("\n"):
        errs.append("文件以换行结尾（基准是不带结尾换行）")
    for x in LINKS:
        if s.count(x) != 1:
            errs.append("链接出现 %d 次：%s" % (s.count(x), x[-8:]))
    if "【相关阅读】" in s and "\n\n【相关阅读】\n\n" not in s:
        errs.append("【相关阅读】与前文之间不是空一行")
    return rel, errs


def check_generators(base):
    """生成器存在才核对常量；缺失（如只拷了成品目录）时跳过并提示。"""
    g = os.path.join(base, "02-返佣AI", "src", "gen_series.py")
    w = os.path.join(base, "01-免费用AI", "src", "write_copy.py")
    if not (os.path.isfile(g) and os.path.isfile(w)):
        print("提示：未找到两个生成器（02 gen_series / 01 write_copy），跳过模板一致性核对")
        return []
    errs = []
    sys.path.insert(0, os.path.dirname(g))
    sys.path.insert(0, os.path.dirname(w))
    import gen_series
    import write_copy

    if gen_series.RELATED != EXPECT_BLOCK:
        errs.append("02 gen_series.RELATED 与基准块不一致")
    tail = gen_series.COPY_TPL.split("{account}")[-1]
    if tail != "\n\n{related}":
        errs.append("02 COPY_TPL 结尾结构变了：%r" % tail)
    if write_copy.RELATED != "\n" + EXPECT_BLOCK:
        errs.append("01 write_copy.RELATED 与基准块不一致")
    return errs


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=os.getcwd(),
                        help="小绿书根目录（内容更新/公众号小绿书/），默认当前目录")
    args = parser.parse_args()
    base = os.path.abspath(args.root)
    assert os.path.isdir(base), "目录不存在：%s" % base

    files = []
    for col in ("01-免费用AI", "02-返佣AI"):
        files += sorted(glob.glob(os.path.join(base, col, "[0-9]*", "发布文案-纯文本.txt")))
        # 已按期次分目录的产品，成品在 第一期/ 第二期/ 里
        files += sorted(glob.glob(os.path.join(base, col, "[0-9]*", "第*期", "发布文案-纯文本.txt")))

    bad = 0
    for p in files:
        rel, errs = check_file(p, base)
        if errs:
            bad += 1
            print("!! ->", rel)
            for e in errs:
                print("     -", e)

    gen_errs = check_generators(base)
    for e in gen_errs:
        print("!! 生成器 ->", e)

    print("文案 %d 份：不合格 %d；生成器模板 %s"
          % (len(files), bad, "一致" if not gen_errs else "不一致"))
    return 1 if (bad or gen_errs) else 0


if __name__ == "__main__":
    raise SystemExit(main())