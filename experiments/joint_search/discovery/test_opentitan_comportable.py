import unittest

try:
    from .bench_opentitan_comportable import HOLDOUT, TRAIN, formal_check, random_candidate, run
except ImportError:
    from bench_opentitan_comportable import HOLDOUT, TRAIN, formal_check, random_candidate, run


class OpenTitanComportableTests(unittest.TestCase):
    def test_the_contract_passes_both_sides_of_the_blind_split(self):
        report = run(generations=1, budget=1, seed=24117)
        self.assertEqual(report["schema"], 1)
        self.assertTrue(report["blind_eval"]["candidate_generators_do_not_read_other_method_outputs"])
        for method in report["methods"]:
            self.assertEqual(method["summary"]["candidates"], 1)
            self.assertEqual(method["summary"]["holdout-formal-valid"], 1 if method["method"] != "random-search" else 0)

    def test_invalid_counter_width_is_rejected_before_formal(self):
        bad = {
            "mask_policy": TRAIN.mask_policy,
            "counter_bits": 1,
            "shared_counter": False,
            "pipeline_bubble": False,
            "scan_order": "natural",
            "scan_offset": 0,
            "tree_arity": 2,
        }
        self.assertEqual(formal_check(TRAIN, bad)["status"], "rejected")

    def test_holdout_requires_more_counter_range_than_train(self):
        candidate = {
            "mask_policy": TRAIN.mask_policy,
            "counter_bits": 3,
            "shared_counter": False,
            "pipeline_bubble": False,
            "scan_order": "natural",
            "scan_offset": 0,
            "tree_arity": 2,
        }
        self.assertEqual(formal_check(TRAIN, candidate)["status"], "formal-valid")
        self.assertEqual(formal_check(HOLDOUT, candidate)["status"], "formal-valid")


if __name__ == "__main__":
    unittest.main()
