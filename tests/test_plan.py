import json
import sys
import subprocess
from itertools import product
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skills/baoyan-planner/scripts"))
from plan import parse_time, plan, render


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
