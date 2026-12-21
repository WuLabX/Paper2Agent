# /// script
# requires-python = ">=3.11"
# dependencies = ["mcp==1.30.0"]
# ///
"""Exercise actual stdio discovery, calls, and receipt-to-branch integration."""

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "skills" / "amp2agent"
DEMO = ROOT / "examples" / "demo"
sys.path.insert(0, str(ROOT / "scripts"))
import amp_audit as aa
from evidence import CATEGORIES, read_report


class Stdio(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.raw = self.root / "report.json"
        self.receipt = self.root / "report.receipt.json"
        self.server = self.root / "counts_server.py"
        shutil.copy(DEMO / "external.json", self.raw)
        shutil.copy(DEMO / "counts.csv", self.root / "counts.csv")
        shutil.copy(DEMO / "counts_server.py", self.server)
        self.plan = aa.load(DEMO / "plan.json")
        self.plan["external"]["coverage"] = {
            "mode": "external",
            "paper": "appendix A",
            "tool": read_report(self.raw)["tool"],
        }
        self.history = aa.load(DEMO / "history.json")
        r = self.history["rounds"].pop()
        del r["change"]
        r["run_id"] = "round-0"
        r["external"]["coverage"] = self.receipt.name
        self.history["rounds"] = [r]

    def call(self, independent=True):
        cmd = [
            "uv",
            "run",
            str(ROOT / "scripts" / "external_mcp.py"),
            "collect",
            str(self.raw),
        ]
        if independent:
            cmd += ["--server", "python", str(self.server)]
        return subprocess.run(
            cmd, check=False, capture_output=True, text=True, timeout=75
        )

    def check(self):
        self.history["plan_sha256"] = aa.validate_plan(self.plan)
        return aa.audit(self.plan, self.history, self.root)

    def test_independent_and_provenance(self):
        result = self.call()
        self.assertEqual(result.returncode, 0, result.stderr)
        report = self.check()
        self.assertEqual(report["decision"], "within")
        self.assertEqual(
            report["rounds"][0]["metrics"]["coverage"]["external_minus_mcp"], 0
        )
        tool = self.plan["external"]["coverage"]["tool"]
        for field in ("version", "weights", "parameters", "input_sha256"):
            value = tool[field]
            tool[field] = (
                {"aggregation": "macro"} if field == "parameters" else "0" * 64
            )
            self.assertIn(
                f"coverage.tool.{field}", self.check()["rounds"][0]["conflicts"]
            )
            tool[field] = value
        self.raw.write_text(self.raw.read_text() + "\n")
        with self.assertRaisesRegex(ValueError, "changed external"):
            self.check()

    def test_replay_cannot_substitute_for_independent_call(self):
        result = self.call(independent=False)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.check()["decision"], "pending")
        self.plan["external"]["coverage"]["mode"] = "replay"
        self.assertEqual(self.check()["decision"], "within")
        self.history["rounds"][0]["run_id"] = "wrong"
        with self.assertRaisesRegex(ValueError, "wrong run or metric"):
            self.check()

    def test_changed_input_and_wrong_id_fail_no_receipt(self):
        (self.root / "counts.csv").write_text("eligible,total\n2,10\n")
        result = self.call()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("differs from raw", result.stderr)
        self.assertFalse(self.receipt.exists())
        altered = aa.load(self.raw)
        altered["run_id"] = "unknown"
        self.raw.write_text(json.dumps(altered))
        result = self.call()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("external call failed", result.stderr)
        self.assertFalse(self.receipt.exists())

    def test_published_table(self):
        folder = self.root / "real-table"
        subprocess.run(
            [
                "uv",
                "run",
                str(ROOT / "examples" / "fbgan-table4" / "demo.py"),
                "--output",
                str(folder),
            ],
            check=True,
            capture_output=True,
            timeout=75,
        )
        report = aa.audit(
            aa.load(folder / "plan.json"), aa.load(folder / "history.json"), folder
        )
        self.assertEqual(report["decision"], "pending")
        row = report["rounds"][0]["metrics"]["reported_mean"]
        self.assertIn("共用回执", aa.markdown(report))
        self.assertEqual(row["mcp"]["observed"]["value"], 32.6)
        self.assertEqual(row["mcp_minus_native"], 0)

    def test_missing_receipt_and_undeclared_tools(self):
        self.history["rounds"][0]["external"] = {}
        self.assertEqual(self.check()["decision"], "pending")
        raw = aa.load(self.raw)
        for category in CATEGORIES:
            raw["tool"]["category"] = category
            self.raw.write_text(json.dumps(raw))
            self.assertEqual(read_report(self.raw)["tool"]["category"], category)
        raw["tool"]["category"] = "unknown"
        self.raw.write_text(json.dumps(raw))
        with self.assertRaisesRegex(ValueError, "unknown tool category"):
            read_report(self.raw)


if __name__ == "__main__":
    unittest.main(verbosity=2)
