import json
import unittest
from pathlib import Path


EVIDENCE = Path(__file__).with_name("evidence") / "unified_backend_constraints.json"


class UnifiedBackendConstraintTests(unittest.TestCase):
    def test_three_adapters_share_one_physical_contract(self):
        report = json.loads(EVIDENCE.read_text())
        self.assertEqual(report["common"]["pdk"], "sky130A")
        self.assertEqual(report["common"]["standard_cell_library"], "sky130_fd_sc_hd")
        self.assertEqual(report["common"]["clock_period_ps"], 2000)
        self.assertEqual(report["common"]["max_delay_ps"], 1800)
        self.assertEqual(len(report["projects"]), 3)
        self.assertTrue(report["calibration_run"]["same_common_contract"])

    def test_blocked_project_runs_are_not_promoted_to_ppa(self):
        report = json.loads(EVIDENCE.read_text())
        self.assertTrue(all(project.get("physical_slice", {}).get("ppa_win", False) is False for project in report["projects"]))
        self.assertFalse(report["calibration_run"]["timing_contract_pass"])
        self.assertFalse(report["calibration_run"]["ppa_win"])

    def test_all_three_projects_have_reproducible_slice_links(self):
        report = json.loads(EVIDENCE.read_text())
        projects = {item["name"]: item for item in report["projects"]}
        self.assertEqual(projects["OpenTitan alert_handler"]["physical_slice"]["status"], "completed_real_gate_sta_pnr_power")
        self.assertEqual(projects["Chipyard SmallBoomV3Config"]["physical_slice"]["status"], "completed_real_gate_sta_pnr_power")
        self.assertEqual(projects["BlackParrot e_bp_multicore_2_cfg"]["physical_slice"]["status"], "completed_real_gate_sta_pnr_power")
