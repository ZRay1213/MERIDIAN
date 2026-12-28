"""Fast tests for the formal admission and feedback controller."""
import unittest

from auto_iterate import (
    admit,
    feedback_spec,
    raw_invalid_spec,
    random_spec,
    theory_reference,
    theory_spec,
)
import random


class AutoIterateTests(unittest.TestCase):
    fir = {"op": "fir", "a": [0] * 27, "b": [3, -5, 7, -7, 5, -3, 1, -1, 2]}
    matmul = {
        "op": "matmul",
        "a": [[1, -2, 3, 5], [-7, 11, -13, 17]],
        "b": [[2, -3, 5, 7, -11], [13, -17, 19, -23, 29],
              [-31, 37, -41, 43, -47], [53, -59, 61, -67, 71]],
    }
    conv = {"op": "conv2d", "a": [[0] * 7 for _ in range(7)],
            "b": [[2, -3], [5, -7], [11, -13]]}

    def test_theory_and_random_specs_are_admitted(self):
        for task in (self.matmul, self.fir, self.conv):
            self.assertTrue(admit(task, theory_spec(task))["raw-valid"])
            self.assertTrue(admit(task, random_spec(task, random.Random(7)))["raw-valid"])

    def test_raw_invalid_candidate_is_rejected_before_backend(self):
        for task in (self.matmul, self.fir, self.conv):
            result = admit(task, raw_invalid_spec(task))
            self.assertFalse(result["raw-valid"])
            self.assertEqual(result["formal"]["status"], "rejected")

    def test_feedback_uses_normalized_pressure(self):
        spec = theory_spec(self.fir)
        baseline = {"area": 100, "test_energy": 100, "period": 100}
        metrics = {"area": 110, "test_energy": 140, "period": 105}
        changed = feedback_spec(self.fir, spec, metrics, baseline)
        self.assertFalse(changed["late"])
        self.assertEqual(changed["tree"], 1)

    def test_theory_reference_conv2d(self):
        theory = theory_reference(self.conv)
        self.assertEqual(theory["cycles_lower_bound"], 49)
        self.assertEqual(theory["protocol_cycles_lower_bound"], 49)
        self.assertEqual(theory["intermediate_width_bits"], 14)


if __name__ == "__main__":
    unittest.main()
