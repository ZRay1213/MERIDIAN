"""Regression tests for staged execution and wire-aware feedback."""

from __future__ import annotations

import json
from pathlib import Path
import tempfile
import unittest

from auto_iterate import feedback_spec, theory_spec
import backend
from manager import HardwareManager, RunRequest


class StagedManagerTests(unittest.TestCase):
    task = {
        "op": "matmul",
        "a": [[1, -2, 3, 5], [-7, 11, -13, 17]],
        "b": [[2, -3, 5, 7, -11], [13, -17, 19, -23, 29],
              [-31, 37, -41, 43, -47], [53, -59, 61, -67, 71]],
    }

    def test_manager_fast_mode_is_cached(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory) / "matmul"
            backend.init(self.task, base, backend.CFG["seed"])
            request = RunRequest(base=base, key="theory", task=self.task, strategy="theory", mode="fast")
            manager = HardwareManager()
            first = manager.run(request)
            second = manager.run(request)
            self.assertTrue(first["fast"]["stage_success"])
            self.assertTrue(second["fast"]["cache_hit"])
            self.assertTrue((base / "theory" / "candidate_manifest.json").is_file())
            manifest = json.loads((base / "theory" / "candidate_manifest.json").read_text())
            self.assertEqual(manifest["profile"], "research_rtl")
            self.assertTrue(manifest["eligible"])

    def test_wire_feedback_changes_only_schedule_knobs(self) -> None:
        task = {"op": "fir", "a": [0] * 27, "b": [3, -5, 7, -7, 5, -3, 1, -1, 2]}
        spec = theory_spec(task)
        changed = feedback_spec(
            task,
            spec,
            {"area": 100, "test_energy": 100, "period": 100, "wire": 140},
            {"area": 100, "test_energy": 100, "period": 100, "wire": 100},
        )
        self.assertEqual(changed["program"], spec["program"])
        self.assertNotEqual(changed["tree"], spec["tree"])
        self.assertNotEqual(changed["late"], spec["late"])


if __name__ == "__main__":
    unittest.main()
