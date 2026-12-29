import hashlib
import json
import unittest
from pathlib import Path


EVIDENCE = Path(__file__).with_name("evidence") / "chipyard_smallboom_alu_slice_openlane.json"


class ChipyardSmallBoomSliceTests(unittest.TestCase):
    def test_records_real_common_contract_physical_flow(self):
        report = json.loads(EVIDENCE.read_text())
        physical = report["physical_results"]
        self.assertEqual(report["project_scope"]["project"], "Chipyard")
        self.assertTrue(physical["gate_valid"])
        self.assertEqual(report["constraints"]["common_floorplan_core_util_percent"], 40)
        self.assertEqual(report["constraints"]["common_placement_target_density"], 0.55)
        self.assertEqual(physical["routing_violations"], 0)
        self.assertEqual(physical["klayout_drc_violations"], 0)
        self.assertGreater(report["run"]["gds_bytes"], 1_000_000)

    def test_preserves_setup_failure_and_slice_scope(self):
        report = json.loads(EVIDENCE.read_text())
        self.assertFalse(report["physical_results"]["sta"]["timing_contract_pass"])
        self.assertFalse(report["status_taxonomy"]["ppa_win"])
        self.assertFalse(report["project_scope"]["is_top_level_project"])
        self.assertTrue(report["compatibility_repair"]["compiler_repaired"])

    def test_reproduction_inputs_and_hashes_are_archived(self):
        root = EVIDENCE.parents[2] / "evidence" / "project_slices" / "chipyard_smallboom_alu_slice"
        for name in ("config.json", "config_relaxed.json", "constraints.sdc", "metadata.json", "metrics.csv", "openlane.log", "src/chipyard_smallboom_alu_slice.v"):
            self.assertTrue((root / name).is_file(), name)
        for key, name in (("gds_sha256", "final/chipyard_smallboom_alu_slice.gds"),
                          ("def_sha256", "final/chipyard_smallboom_alu_slice.def"),
                          ("spef_sha256", "final/chipyard_smallboom_alu_slice.spef")):
            digest = hashlib.sha256((root / name).read_bytes()).hexdigest()
            self.assertEqual(digest, json.loads(EVIDENCE.read_text())["run"][key])
