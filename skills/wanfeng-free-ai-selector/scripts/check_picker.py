#!/usr/bin/env python3
"""推荐规则回归测试；只读目录，不联网、不调用模型、不生成备份。"""
import copy
import json
import unittest
from datetime import date
from pathlib import Path

import check_catalog
import pick
import resources

REF = Path(__file__).resolve().parent.parent / "references"
TODAY = date(2026, 12, 20)


def entry(name="示例工具", **fields):
    data = {"用途": "写代码", "免费形态": "软件内置免费层", "保质期": "有到期日",
            "实测": "仅收录", "复核": "2026-12-20", "推广链接": "无"}
    data.update(fields)
    return {"name": name, "fields": data, "file": "catalog-free-tools.md", "h2": "测试", "lineno": 1}


class PickerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.entries = pick.load_all(REF)
        cls.pack = resources.load_resources(REF)

    def test_all_combinations(self):
        """24 种组合必须匹配用法；本地以外必须匹配用途。"""
        original = copy.deepcopy(self.entries)
        for use in pick.USES.values():
            for way in pick.WAYS:
                with self.subTest(use=use, way=way):
                    result = pick.pick(self.entries, use, way, as_of=TODAY)
                    self.assertLessEqual(len(result["cards"]), 3)
                    self.assertEqual(result["selection_date"], TODAY.isoformat())
                    for card in result["cards"]:
                        matching = next(e for e in self.entries if e["name"] == card["name"] and e["file"] == card["catalog"])
                        self.assertTrue(pick.fits_way(matching, way))
                        self.assertEqual(pick.availability(matching, TODAY)[0], "可推荐")
                        if use != "随便看看" and way != "3":
                            self.assertEqual(card["use"], use)
                    if not result["cards"]:
                        self.assertTrue(result["alternatives"])
                    resources.attach(result, self.pack)
                    for card in result["cards"]:
                        for link in card["resources"]["返佣"]:
                            self.assertTrue(link["disclosure"])
                    self.assertFalse(resources.PRIVATE_PATH_PAT.search(json.dumps(result, ensure_ascii=False)))
        self.assertEqual(self.entries, original)

    def test_expiry_boundaries(self):
        e = entry(开始="2026-12-16", 截止="2026-12-21", 复核="2026-12-16")
        self.assertEqual(pick.availability(e, date(2026, 12, 15))[0], "未开始")
        self.assertEqual(pick.availability(e, date(2026, 12, 21))[0], "可推荐")
        self.assertEqual(pick.availability(e, date(2026, 12, 22))[0], "已结束")

    def test_recheck_is_not_deadline(self):
        e = entry(复核="2026-12-01")
        self.assertEqual(pick.availability(e, date(2026, 12, 31))[0], "可推荐")
        self.assertEqual(pick.availability(e, date(2027, 1, 1))[0], "待复核")
        self.assertEqual(pick.availability(entry(复核="无"), TODAY)[0], "待复核")
        self.assertEqual(pick.availability(entry(截止="2026-02-30"), TODAY)[0], "待复核")
        self.assertEqual(pick.availability(entry(复核="2026-12-21"), TODAY)[0], "待复核")

    def test_eligibility(self):
        e = entry(资格标签="Qoder付费", 适用条件="已有符合要求的个人付费订阅")
        self.assertEqual(pick.availability(e, TODAY)[0], "条件未确认")
        self.assertEqual(pick.availability(e, TODAY, ["开源资格"])[0], "条件未确认")
        self.assertEqual(pick.availability(e, TODAY, ["Qoder付费"])[0], "可推荐")
        e["fields"]["截止"] = "2026-12-19"
        self.assertEqual(pick.availability(e, TODAY, ["Qoder付费"])[0], "已结束")

    def test_recent_and_cashback_slots(self):
        result = pick.pick(self.entries, "写代码", "1", as_of=TODAY)
        names = [c["name"] for c in result["cards"]]
        self.assertIn("OpenCode · DeepSeek V4.1 Flash 1214 Free", names)
        self.assertTrue(any(c["catalog"] == pick.CASHBACK_CATALOG for c in result["cards"]))
        self.assertTrue(any(c["recent"] for c in result["cards"]))
        self.assertNotIn("Qoder · 开源贡献者通行证 Ultra", names)
        self.assertNotIn("Qoder · Ultimate 十二月限免", names)
        for limit in (1, 2, 3):
            self.assertLessEqual(len(pick.pick(self.entries, "随便看看", "4", limit, TODAY)["cards"]), limit)
        with self.assertRaises(ValueError):
            pick.pick(self.entries, "写代码", "1", limit=0)

    def test_new_entries_have_correct_resources(self):
        for name in ("OpenCode · DeepSeek V4.1 Flash 1214 Free", "WorkBuddy Code · Hy4 flash 限免",
                     "Qoder · 开源贡献者通行证 Ultra", "Qoder · Ultimate 十二月限免", "Grok Bot · 美国推荐试用"):
            block = resources.match_tool(name, self.pack["blocks"], self.pack["index"])
            self.assertIsNotNone(block, name)
            self.assertTrue(block["resources"]["官方"], name)
        # 审核活动不能挂国内版邀请链接，更不能让大使支持充当开源审核证据。
        block = resources.match_tool("Qoder · 开源贡献者通行证 Ultra", self.pack["blocks"], self.pack["index"])
        self.assertFalse(block["resources"]["返佣"])

    def test_new_entries_can_surface_with_confirmed_conditions(self):
        for name, use, way, tags in (
            ("Qoder · 开源贡献者通行证 Ultra", "写代码", "1", ["开源资格"]),
            ("Qoder · Ultimate 十二月限免", "写代码", "1", ["Qoder付费"]),
            ("Grok Bot · 美国推荐试用", "做办公", "4", ["美国试用"]),
            ("七牛云 Conatus Free", "写代码", "2", []),
        ):
            result = pick.pick(self.entries, use, way, as_of=TODAY, eligible=tags)
            self.assertIn(name, [c["name"] for c in result["cards"]], name)
        # 即使美国资格确认，绑卡试用也不混入「打开就用」的免费工具。
        result = pick.pick(self.entries, "做办公", "1", as_of=TODAY, eligible=["美国试用"])
        self.assertNotIn("Grok Bot · 美国推荐试用", [c["name"] for c in result["cards"]])

    def test_known_expired_never_recommended(self):
        for day in (TODAY, date(2026, 12, 22), date(2027, 1, 1)):
            for use in pick.USES.values():
                for way in pick.WAYS:
                    result = pick.pick(self.entries, use, way, as_of=day, eligible=pick.ELIGIBILITY_TAGS)
                    for card in result["cards"]:
                        if card["deadline"]:
                            self.assertGreaterEqual(pick.parse_date(card["deadline"]), day)
                        self.assertNotIn("MiniMax M4 十二月", card["name"])
                        self.assertNotIn("电信天翼 AI", card["name"])
                        self.assertNotEqual(card["name"], "腾讯混元 Hy4（0 倍率限免）")
                        self.assertNotEqual(card["name"], "千问办公限免 MiniMax-M3.1-Flash")

    def test_api_and_local_never_mixed(self):
        api = entry("云端 API", 用途="本地部署", 免费形态="领 API 额度")
        self.assertFalse(pick.fits_way(api, "3"))
        e = entry("客户端免费", 适用方式="1|4")
        self.assertFalse(pick.fits_way(e, "2"))
        result = pick.pick(self.entries, "随便看看", "2", as_of=TODAY)
        for card in result["cards"]:
            matching = next(e for e in self.entries if e["name"] == card["name"] and e["file"] == card["catalog"])
            self.assertTrue(pick.fits_way(matching, "2"))
            self.assertNotIn("DeepSeek V4.1", card["name"])

    def test_specific_way_aliases_win(self):
        self.assertEqual(pick.normalize_way("白嫖 API 额度"), "2")
        self.assertEqual(pick.normalize_way("本地开源，不要 API"), "3")
        self.assertEqual(pick.normalize_way("不限方式，网页也行"), "4")

    def test_schema_rejects_invalid_metadata(self):
        e = entry(截止="2026-02-30", 资格标签="随便给", 适用方式="1|9")
        errors, _ = check_catalog.check([e])
        self.assertTrue(any("截止" in error for error in errors))
        self.assertTrue(any("资格" in error for error in errors))
        self.assertTrue(any("适用方式" in error for error in errors))


if __name__ == "__main__":
    unittest.main(verbosity=2)
