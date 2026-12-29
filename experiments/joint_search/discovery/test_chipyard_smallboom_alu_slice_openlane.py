import json
import hashlib
import unittest
from pathlib import Path


EVIDENCE = Path(__file__).with_name("evidence") / "chipyard_smallboom_alu_slice_openlane.json"


class ChipyardSmallBoomSliceTests(unittest.TestCase):
    def test_records_real_physical_flow(self):
        report = json.loads(EVIDENCE.read_text())
        physical = report["physical_results"]
        self.assertEqual(report["project_scope"]["project"], "Chipyard")
        self.assertTrue(physical["gate_valid"])
        self.assertEqual(physical["routing_violations"], 0)
        self.assertEqual(physical["klayout_drc_violations"], 0)
        self.assertGreater(physical["synthesis_cell_count"], 100)
        self.assertIsNotNone(report["run"]["gds_sha256"])
        self.assertGreater(report["run"]["gds_bytes"], 1_000_000)

    def test_preserves_setup_failure_and_slice_scope(self):
        report = json.loads(EVIDENCE.read_text())
        self.assertFalse(report["physical_results"]["sta"]["timing_contract_pass"])
        self.assertFalse(report["status_taxonomy"]["ppa_win"])
        self.assertFalse(report["project_scope"]["is_top_level_project"])
        self.assertTrue(report["compatibility_repair"]["compiler_repaired"])

    def test_reproduction_inputs_are_archived(self):
        root = EVIDENCE.parents[2] / "evidence" / "project_slices" / "chipyard_smallboom_alu_slice"
        for name in ("config.json", "config_relaxed.json", "constraints.sdc", "metadata.json", "src/chipyard_smallboom_alu_slice.v", "relaxed/metrics.csv"):
            self.assertTrue((root / name).is_file(), name)

    def test_metrics_and_layout_hashes_are_archived(self):
        root = EVIDENCE.parents[2] / "evidence" / "project_slices" / "chipyard_smallboom_alu_slice"
        metrics = (root / "relaxed/metrics.csv").read_text()
        self.assertIn("synth_cell_count", metrics)
        self.assertGreater(len(metrics.splitlines()), 1)
        report = json.loads(EVIDENCE.read_text())
        for key, name in (("gds_sha256", "final/chipyard_smallboom_alu_slice.gds"),
                          ("def_sha256", "final/chipyard_smallboom_alu_slice.def"),
                          ("spef_sha256", "final/chipyard_smallboom_alu_slice.spef")):
            path = root / "relaxed" / name
            self.assertTrue(path.is_file(), name)
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            self.assertEqual(digest, report["run"][key])
