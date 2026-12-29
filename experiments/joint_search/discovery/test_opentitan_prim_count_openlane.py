import json
import unittest
from pathlib import Path


EVIDENCE = Path(__file__).with_name("evidence") / "opentitan_prim_count_openlane.json"


class OpenTitanPrimCountOpenLaneTests(unittest.TestCase):
    def test_records_real_physical_flow(self):
        report = json.loads(EVIDENCE.read_text())
        physical = report["physical_results"]
        self.assertEqual(report["project_scope"]["project"], "OpenTitan")
        self.assertTrue(physical["gate_valid"])
        self.assertEqual(physical["routing_violations"], 0)
        self.assertEqual(physical["klayout_drc_violations"], 0)
        self.assertEqual(physical["antenna_violations"], 0)
        self.assertGreater(report["run"]["gds_bytes"], 1_000_000)

    def test_preserves_setup_failure_and_repair_status(self):
        report = json.loads(EVIDENCE.read_text())
        self.assertTrue(report["compatibility_repair"]["compiler_repaired"])
        self.assertTrue(report["status_taxonomy"]["compiler_repaired"])
        self.assertFalse(report["physical_results"]["sta"]["setup_pass"])
        self.assertFalse(report["physical_results"]["sta"]["timing_contract_pass"])
        self.assertFalse(report["status_taxonomy"]["ppa_win"])

    def test_is_slice_scope(self):
        report = json.loads(EVIDENCE.read_text())
        self.assertFalse(report["project_scope"]["is_top_level_project"])
