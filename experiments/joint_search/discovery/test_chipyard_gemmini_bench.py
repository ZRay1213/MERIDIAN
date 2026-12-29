import unittest
from pathlib import Path

try:
    from .chipyard_gemmini_bench import Config, Contract, evaluate, run
except ImportError:
    from chipyard_gemmini_bench import Config, Contract, evaluate, run


class ChipyardGemminiTests(unittest.TestCase):
    def test_integer_equivalence_and_gates(self):
        contract = Contract("test_mm", "matmul", 4, 4, 4, 8)
        result = evaluate(contract, Config(2, 2, 2, 16, 2, 128, "output_stationary", 8))
        self.assertTrue(result["raw_valid"])
        self.assertTrue(result["formal_valid"])
        self.assertTrue(result["proxy_gate_valid"])
        self.assertFalse(result["gate_valid"])
        self.assertIn("ppa_proxy", result)

    def test_policies_have_equal_budget_and_are_blind(self):
        manifest = Path(__file__).with_name("chipyard_gemmini_manifest.json")
        report = run(manifest, budget=3, seed=7)
        self.assertEqual(set(report["policies"]), {"single-agent", "multi-agent", "random-search"})
        self.assertFalse(report["blind"]["cross_policy_results_visible"])
        for policy in report["reports"]:
            self.assertEqual(policy["candidate_budget_per_workload"], 3)
            self.assertEqual(len(policy["records"]), 9)
            self.assertEqual(len(policy["holdout_records"]), 6)
            self.assertTrue(report["blind_eval"]["holdout_hidden_from_proposers"])


if __name__ == "__main__":
    unittest.main()
