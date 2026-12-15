import json
import sys
import subprocess
from itertools import product
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skills/baoyan-planner/scripts"))
from plan import parse_time, plan, priorities, render


class PlannerTests(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((ROOT / "examples/demo.json").read_text(encoding="utf8"))
        self.now = parse_time(self.data["as_of"])
        self.row = self.data["options"][0]
        self.history = self.row["history"]

    def report(self):
        return plan("私有标记XYZ，负责图像分类", self.data, self.now, demo=True)

    def test_demo(self):
        self.assertEqual([r["tier"] for r in self.report()["rows"]],
                         ["冲·挑战", "稳·主申", "保·相对备选", "暂不分档"])
        self.assertNotIn("私有标记XYZ", render(self.report()))

    def test_all_web_previews_match_cli(self):
        page = (ROOT / "docs/index.html").read_text(encoding="utf8")
        cases, _ = json.JSONDecoder().raw_decode(page.split("const cases=", 1)[1].lstrip())
        self.assertEqual(len(cases), 18)
        for rank, score, rec in product((9, 15, 18), (425, 510, 550), (1, 0)):
            key = f"{rank}-{score}-{rec}"
            with self.subTest(key=key):
                self.data["profile"].update(rank=rank, cet6=score, recommended=bool(rec))
                rows = self.report()["rows"]
                self.assertEqual([[r["tier"], r["why"]] for r in rows], cases[key])

    def test_demo_cohort_limits(self):
        for rank, score, valid in [(10, 500, True), (10, 549, True), (11, 510, False),
                                   (9, 499, False), (9, 550, False)]:
            with self.subTest(rank=rank, score=score):
                self.data["profile"].update(rank=rank, cet6=score)
                self.assertEqual(self.report()["rows"][0]["tier"], "冲·挑战" if valid else "待定位")

    def test_cli_first_run_and_errors(self):
        cmd = [sys.executable, str(ROOT / "skills/baoyan-planner/scripts/plan.py")]
        sample = subprocess.run(cmd + ["--demo", "--json"], capture_output=True, encoding="utf8")
        self.assertEqual(sample.returncode, 0, sample.stderr)
        self.assertEqual(len(json.loads(sample.stdout)["rows"]), 4)
        for args, hint in [([], "--demo"), (["examples/resume.txt", "examples/demo.json"], "--demo"),
                           (["private-name.pdf", "examples/demo.json"], ".txt"),
                           (["examples/resume.txt", "examples/resume.txt"], "JSON")]:
            with self.subTest(args=args):
                result = subprocess.run(cmd + args, cwd=ROOT, capture_output=True, encoding="utf8")
                self.assertEqual(result.returncode, 2)
                self.assertIn(hint, result.stderr)
                self.assertNotIn("private-name", result.stderr)
                self.assertNotIn("Traceback", result.stderr)

    def test_bad_profile_or_row_has_actionable_error(self):
        self.row["checked"] = "oops"
        with self.assertRaisesRegex(ValueError, "第 1 条院系记录"):
            self.report()
        self.data["profile"]["rank"] = "9%"
        with self.assertRaisesRegex(ValueError, "rank"):
            self.report()

    def test_negation_and_other_people_do_not_prove_experience(self):
        for sentence in ("我没有做过图像分类，只做过软件测试", "尚未接触图像分类和目标检测",
                         "图像分类由同学负责", "对图像分类感兴趣", "我计划做图像分类",
                         "图像分类是师姐做的", "目标检测由队友独立完成",
                         "目标检测我还没有做过", "我只做软件测试，队友负责图像分类"):
            with self.subTest(sentence=sentence):
                report = plan(sentence, self.data, self.now, demo=True)
                self.assertNotIn("计算机视觉", report["hits"])
                self.assertFalse(report["rows"])
        report = plan("没有做过图像分类，只做过软件测试", self.data, self.now, demo=True)
        self.assertEqual(report["hits"], {"软件工程": ["软件测试"]})

    def test_real_work_survives_negation_in_another_clause(self):
        for sentence in ("以前没做过图像分类，后来我做了图像分类", "做过图像分类但没有提升准确率",
                         "图像分类没有显著提升", "未做目标检测，不过负责图像分类",
                         "没有论文，完成图像分类"):
            with self.subTest(sentence=sentence):
                report = plan(sentence, self.data, self.now, demo=True)
                self.assertEqual(report["hits"]["计算机视觉"], ["图像分类"])
                self.assertEqual(len(report["rows"]), 4)

    def test_interdisciplinary_clues_do_not_create_unrelated_options(self):
        for text, field in [("整理十几份访谈记录，做主题编码", "社会调查"),
                            ("用语料库做话语分析", "语言研究"), ("文本细读与叙事分析", "文学研究"),
                            ("口述史与档案整理", "历史研究"), ("独立进行新闻采写", "新闻传播"),
                            ("分析裁判文书", "法学研究")]:
            with self.subTest(field=field):
                report = plan(text, self.data, self.now, demo=True)
                self.assertIn(field, report["hits"])
                self.assertEqual(report["rows"], [])

    def test_rank_preserves_fraction_on_both_sides(self):
        self.row["rank"] = 9.5
        for rank, action in [(0.5, "准备"), (9.5, "准备"), (9.51, "排除"), (100, "排除")]:
            self.data["profile"]["rank"] = rank
            row = next(r for r in self.report()["rows"] if r["school"] == self.row["school"])
            self.assertEqual(row["action"], action)
        self.data["profile"]["rank"] = 10.01
        self.assertEqual(self.report()["rows"][0]["tier"], "待定位")

    def test_invalid_rank_for_profile_or_threshold(self):
        for obj in (self.data["profile"], self.row):
            original = obj["rank"]
            for bad in (True, 0, -1, 100.01, "9.5", float("nan"), float("inf")):
                obj["rank"] = bad
                with self.assertRaises(ValueError):
                    self.report()
            obj["rank"] = original

    def test_urgent_unverified_does_not_hide_ready_application(self):
        self.row.update(other_checked=False, due="2026-09-03T10:00:00+08:00")
        report = self.report()
        todo = priorities(report["rows"])
        self.assertEqual([r["school"] for r in todo], ["虚构甲校", "虚构乙校"])
        self.assertEqual(todo[0]["tier"], "暂不分档")
        self.assertEqual(todo[0]["action"], "待核或待开放")
        actions = render(report).split("## 下一步")[1]
        self.assertLess(actions.index("虚构甲校"), actions.index("虚构乙校"))
        self.assertNotIn("虚构丁校", actions)

    def test_deadline_ties_and_unknown_dates(self):
        self.data["options"][1]["due"] = self.row["due"]
        self.data["options"][2]["due"] = None
        report = self.report()
        self.assertEqual({r["school"] for r in priorities(report["rows"])}, {"虚构甲校", "虚构乙校"})
        self.assertIn("虚构丙校", render(report).split("## 下一步")[1])

    def test_ineligible_and_expired_not_in_priorities(self):
        for update in ({"rank": 8.9}, {"year": 2025}, {"due": self.now.isoformat()}):
            with self.subTest(update=update):
                self.data["options"][0] = {**self.row, **update}
                todo = priorities(self.report()["rows"])
                self.assertEqual([r["school"] for r in todo], ["虚构乙校"])

    def test_direction_unknown(self):
        self.assertEqual(plan("陶器修复", self.data, self.now, demo=True)["rows"], [])

    def test_no_silent_demo(self):
        with self.assertRaises(ValueError):
            plan("图像分类", self.data, self.now)

    def test_uncertain_cases(self):
        for key, value in [("complete",False), ("group","其他"), ("outcome","入营"),
                           ("counts",[[2025,100,99]]), ("counts",[[2023,90,88],[2026,10,7]]),
                           ("counts",[[2025,50,18],[2026,50,17]]), ("source","")]:
            with self.subTest(key=key):
                self.row["history"] = {**self.history, key:value}
                self.assertEqual(self.report()["rows"][0]["tier"], "待定位")

    def test_wrong_denominator(self):
        for counts in [[[2025,5,6]], [[2025,50,2],[2025,50,8]], [[2025,True,1]]]:
            self.history["counts"] = counts
            with self.assertRaises(ValueError):
                self.report()

    def test_eligibility_overrides_history(self):
        for key, value in [("recommended",False), ("year",2028), ("cet6",None),
                           ("rank",20), ("degrees",["直博"]), ("regions",["其他省"])]:
            data = {**self.data, "profile": {**self.data["profile"],key:value}}
            self.assertTrue(all(r["tier"] == "暂不分档" for r in
                                plan("图像分类", data, self.now, demo=True)["rows"]))

    def test_no_recommending_school_rules(self):
        self.row["kind"] = "推荐本校学生"
        with self.assertRaises(ValueError):
            self.report()

    def test_at_deadline_and_before_open(self):
        for key in ("due","opens"):
            self.row[key] = "2026-09-03T09:00:00+08:00" if key == "due" else "2026-09-04T09:00:00+08:00"
            if key == "opens":
                self.row["due"] = "2026-09-11T09:00:00+08:00"
            choice = next(r for r in self.report()["rows"] if r["school"] == self.row["school"])
            self.assertEqual(choice["tier"], "暂不分档")

    def test_official_examples_do_not_forecast(self):
        data = json.loads((ROOT / "examples/official-history.json").read_text(encoding="utf8"))
        rows = plan("项目图像分类",data,parse_time("2026-12-14T10:00:00+08:00"))["rows"]
        self.assertEqual(len(rows), 2)
        self.assertTrue(all("已截止" in r["why"] and r["tier"] == "暂不分档" for r in rows))
