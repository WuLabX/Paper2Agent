import json
import unittest
from pathlib import Path

from audit import DIMENSIONS, audit


class AuditTest(unittest.TestCase):
    def setUp(self):
        self.data = json.loads(Path(__file__).with_name("example.json").read_text(encoding="utf8"))

    def test_recheck(self):
        result = audit(self.data)
        self.assertEqual(result["branch"], "correction")
        self.assertEqual(self.data["reported"], .4)
        self.data["reported"] = result["proposed_correction"]
        self.assertEqual(audit(self.data)["branch"], "standard")

    def test_conflicts_block_auto_correction(self):
        for dim in DIMENSIONS:
            with self.subTest(dim=dim):
                value = self.data[dim]["run"][0]
                self.data[dim]["run"][0] = "other"
                result = audit(self.data)
                self.assertIn("conflict:" + dim, result["issues"])
                self.assertNotIn("proposed_correction", result)
                self.data[dim]["run"][0] = value

    def test_missing(self):
        for key in (*DIMENSIONS, "counts", "reference", "tolerance_source"):
            self.assertEqual(audit(dict(self.data, **{key: None}))["status"], "review")

    def test_boundary(self):
        self.data.update(reported=.5, reference=.51)
        self.assertEqual(audit(self.data)["status"], "passed")
        self.data.update(reference=.52)
        self.assertEqual(audit(self.data)["issues"], ["outside_tolerance"])

    def test_bad_counts(self):
        for n in (0, 30, True, 80.5):
            self.data["counts"]["total"] = n
            with self.assertRaises(ValueError):
                audit(self.data)

    def test_bad_rates(self):
        for x in (-1, 50, float("nan"), True):
            with self.assertRaises(ValueError):
                audit(dict(self.data, reported=x))

    def test_rounds(self):
        from audit import review_rounds
        fixed = dict(self.data, reported=.5, revision_source="verified log")
        self.assertEqual(review_rounds([self.data, fixed])["stop"], "passed")
        repeated = dict(self.data, revision_source="another log")
        self.assertEqual(review_rounds([self.data, repeated])["stop"], "repeated_discrepancy")
        with self.assertRaises(ValueError):
            review_rounds([self.data, dict(fixed, tolerance=.2)])
        with self.assertRaises(ValueError):
            review_rounds([self.data, dict(self.data, reported=.5)])
        runs = [dict(fixed, reported=x) for x in (.1, .2, .3)]
        self.assertEqual(review_rounds([self.data] + runs)["stop"], "budget_reached")
