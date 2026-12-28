import json
import tempfile
import unittest
from pathlib import Path

try:
    from .typed_ir import IntType, TypedIR
    from .status import classify_candidate, write_status
except ImportError:
    from typed_ir import IntType, TypedIR
    from status import classify_candidate, write_status


class TypedIRTests(unittest.TestCase):
    def setUp(self):
        self.fir = {"op": "fir", "a": [1, 2, 3, 4], "b": [3, -3]}
        self.mm = {"op": "matmul", "a": [[1, 2]], "b": [[3], [4]]}
        self.conv = {"op": "conv2d", "a": [[1, 2, 3], [4, 5, 6]], "b": [[1, -1]]}

    def test_numeric_contract_protocol_and_roundtrip(self):
        ir = TypedIR.from_task(self.fir, {"program": [], "residual": [3], "tree": 0, "late": True})
        self.assertEqual(ir.input_type, IntType(8, True))
        self.assertEqual(ir.output_type, IntType(32, True))
        self.assertGreaterEqual(ir.intermediate_width, 2)
        self.assertEqual(ir.protocol.input_valid, "in_valid")
        self.assertIn("fixed at compile time", " ".join(ir.preconditions))
        self.assertEqual(TypedIR.from_dict(ir.to_dict()), ir)

    def test_each_operation_shape(self):
        self.assertEqual(TypedIR.from_task(self.mm, {"h": 0}).shape, (1, 2, 1))
        self.assertEqual(TypedIR.from_task(self.fir).shape, (4, 2))
        self.assertEqual(TypedIR.from_task(self.conv).shape, (2, 3, 1, 2))

    def test_status_distinguishes_raw_and_repair(self):
        direct = classify_candidate(formal={"status": "exact"}, spec={})
        repaired = classify_candidate(
            formal={"status": "counterexample; compiler solved residual"}, spec={}
        )
        self.assertTrue(direct["raw-valid"])
        self.assertFalse(direct["compiler-repaired"])
        self.assertFalse(repaired["raw-valid"])
        self.assertTrue(repaired["compiler-repaired"])

    def test_auto_admission_preserves_raw_valid(self):
        direct = classify_candidate(formal={"status": "raw-valid"}, spec={}, source="auto")
        rejected = classify_candidate(formal={"status": "rejected"}, spec={}, source="auto")
        self.assertTrue(direct["raw-valid"])
        self.assertFalse(rejected["raw-valid"])

    def test_status_rtl_gate_and_ppa(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td)
            (path / "proof.json").write_text(json.dumps({"proved": True, "sha256": "rtl"}))
            (path / "rtl.log").write_text("PASS ticks=10 valid=2\n")
            (path / "test.log").write_text("PASS ticks=10 valid=2\n")
            metrics = {"feasible": True, "gate_valid": 2, "area": 8, "test_energy": 4, "period": 2}
            baseline = {"area": 10, "test_energy": 5, "period": 3}
            rec = {"metrics": metrics}
            result = classify_candidate(
                formal={"status": "exact"}, spec={}, candidate_dir=path,
                record=rec, baseline_metrics=baseline,
            )
            self.assertTrue(result["rtl-valid"])
            self.assertTrue(result["gate-valid"])
            self.assertTrue(result["ppa-win"])
            self.assertEqual(result["stage"], "ppa-win")
            write_status(path / "status.json", result)
            self.assertTrue((path / "status.json").exists())

    def test_failed_backend_is_not_gate_valid(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td)
            (path / "proof.json").write_text(json.dumps({"proved": True}))
            rec = {"metrics": {"feasible": False, "gate_valid": 0}}
            result = classify_candidate(
                formal={"status": "exact"}, spec={}, candidate_dir=path,
                record=rec, baseline_metrics={"area": 1, "test_energy": 1, "period": 1},
            )
            self.assertTrue(result["rtl-valid"])
            self.assertFalse(result["gate-valid"])
            self.assertFalse(result["ppa-win"])


if __name__ == "__main__":
    unittest.main()
