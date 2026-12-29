"""Portable tests for the BlackParrot 2-core blind adapter."""

from __future__ import annotations

import unittest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from bench_blackparrot_2core import run


class BlackParrotBlindTest(unittest.TestCase):
    def test_schema_and_budget(self) -> None:
        report = run(generations=1, seed=260217, budget=3)
        self.assertTrue(report["blind"])
        self.assertTrue(report["blind_eval"]["holdout_hidden_from_proposers"])
        self.assertFalse(report["blind_eval"]["methods_read_other_results"])
        self.assertEqual(report["budget"]["candidates_per_task"], 3)
        for name, summary in report["summary"].items():
            self.assertEqual(summary["train_candidates"], 9, name)
            self.assertEqual(summary["holdout_candidate_count"], 9, name)
            self.assertIn("train_raw_valid", summary)
            self.assertIn("train_formal_valid", summary)
        self.assertEqual(report["summary"]["random-search"]["train_formal_valid"], 6)

    def test_replay_is_deterministic(self) -> None:
        first = run(seed=17, budget=2)
        second = run(seed=17, budget=2)
        self.assertEqual(first["summary"], second["summary"])
        for name in first["methods"]:
            self.assertEqual(first["methods"][name]["holdout"], second["methods"][name]["holdout"])


if __name__ == "__main__":
    unittest.main()
