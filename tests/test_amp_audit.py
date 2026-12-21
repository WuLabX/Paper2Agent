"""Regression cases for paper-vs-wrapper decisions, using only synthetic observations."""

import csv
import json
import re
import subprocess
import sys
import tempfile
import unittest
from copy import deepcopy
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "skills" / "amp2agent"
DEMO = ROOT / "examples" / "demo"
sys.path.insert(0, str(ROOT / "scripts"))
import amp_audit as aa


class Audit(unittest.TestCase):
    def setUp(self):
        self.plan = aa.load(DEMO / "plan.json")
        self.history = aa.load(DEMO / "history.json")
        self.first, self.last = self.history["rounds"]

    def check(self):
        return aa.audit(self.plan, self.history, DEMO)

    def replan(self):
        self.history["plan_sha256"] = aa.validate_plan(self.plan)

    def one_run(self):
        self.history["rounds"] = [self.last]
        del self.last["change"]

    def test_paper_and_wrapper_are_independent(self):
        report = self.check()
        baseline, corrected = report["rounds"]
        self.assertEqual(baseline["decision"], "correct")
        row = baseline["metrics"]["coverage"]
        self.assertEqual(row["mcp_minus_native"], 0)
        self.assertEqual(row["mcp"]["delta"], -0.1)
        self.assertEqual(
            corrected["metrics"]["coverage"]["absolute_error_change"], -0.1
        )
        self.assertEqual(report["decision"], "within")
        self.assertEqual(report["comparators"]["manual"]["coverage"]["delta"], -0.09)
        self.assertEqual(report["comparators"]["gpt"]["shards"]["status"], "missing")
        self.assertIn("GPT|Claude|人工", aa.markdown(report))

    def test_condition_mismatch_alone_triggers_correction(self):
        self.last["conditions"]["model"]["actual"] = "wrong model"
        self.one_run()
        self.assertEqual(self.check()["decision"], "correct")

    def test_wrapper_difference_inside_paper_interval(self):
        self.last["mcp"]["coverage"]["value"] = 0.82
        r = self.check()["rounds"][-1]
        self.assertEqual(r["conflicts"], ["coverage.mcp_vs_native"])
        self.plan["metrics"]["coverage"]["wrapper_atol"] = 0.02
        self.replan()
        self.assertEqual(self.check()["decision"], "within")

    def test_secondary_regression(self):
        for k in ("native", "mcp"):
            self.last[k]["shards"]["value"] = 1
        r = self.check()["rounds"][-1]
        self.assertEqual(r["decision"], "correct")
        self.assertEqual(r["metrics"]["shards"]["absolute_error_change"], 1)

    def test_missing_range_pending_even_at_exact_value(self):
        claim = self.plan["metrics"]["coverage"]
        del claim["interval"], claim["interval_source"]
        self.replan()
        self.assertEqual(self.check()["decision"], "pending")
        claim["tolerance"] = {
            "absolute": 0.02,
            "repeats": [0.79, 0.81],
            "method": "range",
            "source": "pilot",
        }
        self.replan()
        self.assertEqual(self.check()["decision"], "within")
        claim["tolerance"]["repeats"] = [0.8]
        with self.assertRaises(ValueError):
            self.replan()

    def test_plan_lock_and_ambiguous_bounds(self):
        claim = self.plan["metrics"]["coverage"]
        claim["value"] = 0.81
        with self.assertRaisesRegex(ValueError, "plan changed"):
            self.check()
        claim["tolerance"] = {}
        with self.assertRaises(ValueError):
            self.replan()

    def test_incomparable_context_has_no_paper_delta(self):
        for k in ("native", "mcp"):
            self.last[k]["coverage"]["unit"] = "percent"
        row = self.check()["rounds"][-1]["metrics"]["coverage"]
        self.assertNotIn("delta", row["mcp"])
        self.assertEqual(row["mcp_minus_native"], 0)
        self.assertEqual(self.check()["decision"], "correct")

    def test_missing_observation_or_provenance(self):
        self.one_run()
        for key in ("execution", "actual", "code"):
            with self.subTest(key=key):
                saved = self.last["conditions"]["task"].pop(key)
                self.assertEqual(self.check()["decision"], "pending")
                self.last["conditions"]["task"][key] = saved
        del self.last["native"]["coverage"]
        self.assertEqual(self.check()["decision"], "pending")

    def test_stop_on_exhaustion(self):
        self.plan["max_rounds"] = 0
        self.replan()
        with self.assertRaisesRegex(ValueError, "after stop"):
            self.check()
        self.history["rounds"].pop()
        self.assertEqual(self.check()["decision"], "exhausted")

    def test_insufficient_evidence_stop(self):
        self.history["rounds"].pop()
        self.first["stop_reason"] = "no independent evidence"
        self.assertEqual(self.check()["decision"], "stopped")

    def test_exploratory_cannot_pass(self):
        self.last["change"]["basis"] = "exploratory"
        self.assertEqual(self.check()["decision"], "exploratory")
        self.assertTrue(self.check()["rounds"][-1]["exploratory"])

    def test_correction_requires_one_dimension_and_patch(self):
        self.last["conditions"]["model"]["actual"] = "another model"
        with self.assertRaisesRegex(ValueError, "multiple changes"):
            self.check()
        self.last["change"]["sha256"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "changed patch"):
            self.check()
        self.last["change"]["patch"] = "../escape"
        with self.assertRaisesRegex(ValueError, "unsafe path"):
            self.check()

    def test_cannot_correct_after_success(self):
        extra = deepcopy(self.last)
        extra["run_id"] = "extra"
        self.history["rounds"].append(extra)
        with self.assertRaisesRegex(ValueError, "after stop"):
            self.check()

    def test_bad_numbers_duplicate_keys_and_run_ids(self):
        for bad in (True, float("inf"), float("nan"), "0.8"):
            self.last["mcp"]["coverage"]["value"] = bad
            with self.assertRaises(ValueError):
                self.check()
        self.last["mcp"]["coverage"]["value"] = 0.8
        self.last["run_id"] = self.first["run_id"]
        with self.assertRaisesRegex(ValueError, "duplicate run"):
            self.check()
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "broken.json"
            path.write_text('{"key":1,"key":2}')
            with self.assertRaisesRegex(ValueError, "duplicate field"):
                aa.load(path)

    def test_cli_initialized_plan_and_exit_codes(self):
        cmd = [sys.executable, str(ROOT / "scripts" / "amp_audit.py")]
        output = subprocess.check_output(
            [*cmd, ROOT / "examples" / "pepnet-table1.json"]
        )
        self.assertEqual(json.loads(output)["rounds"], [])
        self.history["rounds"].pop()
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "history.json"
            path.write_text(json.dumps(self.history))
            result = subprocess.run(
                [*cmd, DEMO / "plan.json", path], check=False, capture_output=True
            )
            self.assertEqual(result.returncode, 1)
            self.assertEqual(json.loads(result.stdout)["decision"], "correct")
            invalid = subprocess.run(
                [*cmd, DEMO / "plan.json", DEMO / "external.json"],
                check=False,
                capture_output=True,
            )
            self.assertEqual(invalid.returncode, 2)

    def test_five_knowledge_files_and_source_index(self):
        files = sorted((ROOT / "knowledge").glob("*.md"))
        self.assertEqual(len(files), 5)
        links = set()
        for path in files:
            self.assertIn("knowledge/" + path.name, (ROOT / "SKILL.md").read_text())
            links.update(
                re.findall(r"\]\((https://.*?)(?=\)(?![0-9]))", path.read_text())
            )
        with (ROOT / "references" / "sources.tsv").open() as f:
            indexed = [r["url"] for r in csv.DictReader(f, delimiter="\t")]
        self.assertCountEqual(indexed, links)


if __name__ == "__main__":
    unittest.main()
