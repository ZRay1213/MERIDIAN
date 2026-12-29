"""Evidence checks for the BlackParrot watchdog full-top lint run."""

from __future__ import annotations

import json
import unittest
from pathlib import Path


EVIDENCE = Path(__file__).with_name("evidence") / "blackparrot_watchdog_lint.json"


class BlackParrotWatchdogLintEvidenceTest(unittest.TestCase):
    def test_exact_commit_and_full_top_lint(self) -> None:
        report = json.loads(EVIDENCE.read_text(encoding="utf-8"))
        self.assertEqual(report["rtl_commit"], "761eb4c99965dbc8d7d7e09892cc09e026561039")
        self.assertEqual(report["tool"]["configuration"], "e_bp_multicore_2_cfg")
        self.assertEqual(report["tool"]["top"], "testbench")
        self.assertEqual(report["tool"]["modules"], 578)
        self.assertEqual(report["tool"]["exit_code"], 0)
        self.assertEqual(report["tool"]["result"], "pass_with_warnings")
        self.assertTrue(report["claim_boundary"]["full_top_lint"])

    def test_lint_is_not_promoted_to_backend_or_boot(self) -> None:
        report = json.loads(EVIDENCE.read_text(encoding="utf-8"))
        claims = report["claim_boundary"]
        for key in ("full_top_build", "linux_boot", "gate_valid", "sta_valid", "pnr_valid", "physical_ppa_claim"):
            self.assertFalse(claims[key], key)


if __name__ == "__main__":
    unittest.main()
