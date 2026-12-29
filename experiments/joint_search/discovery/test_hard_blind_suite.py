from __future__ import annotations

import unittest

try:
    from .bench_hard_blind_suite import run
except ImportError:
    from bench_hard_blind_suite import run


class HardBlindSuiteTests(unittest.TestCase):
    def test_equal_budget_and_isolation(self) -> None:
        report = run(seed=17, budget=1, generations=1)
        self.assertTrue(report["all_blind_checks_pass"])
        self.assertTrue(report["physical_claims_all_false"])
        self.assertEqual(report["protocol"]["equal_candidate_budget_per_task"], 1)
        self.assertEqual(set(report["projects"]["chipyard_smallboom_gemmini"]["policies"]),
                         {"single-agent", "multi-agent", "random-search"})
        self.assertEqual(set(report["projects"]["blackparrot_2core"]["summary"]),
                         {"single-agent", "multi-agent", "random-search"})

    def test_replay_is_deterministic_at_summary_level(self) -> None:
        first = run(seed=19, budget=1, generations=1)
        second = run(seed=19, budget=1, generations=1)
        self.assertEqual(first["blind_checks"], second["blind_checks"])
        self.assertEqual(first["physical_claims"], second["physical_claims"])
        def without_timing(policies):
            return {
                name: {key: value for key, value in report.items() if key != "wall_seconds"}
                for name, report in policies.items()
            }
        self.assertEqual(
            without_timing(first["projects"]["chipyard_smallboom_gemmini"]["policies"]),
            without_timing(second["projects"]["chipyard_smallboom_gemmini"]["policies"]),
        )


if __name__ == "__main__":
    unittest.main()
