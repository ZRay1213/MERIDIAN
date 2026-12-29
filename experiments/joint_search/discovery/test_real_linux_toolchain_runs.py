import json
import unittest
from pathlib import Path


EVIDENCE = Path(__file__).with_name("evidence") / "real_linux_toolchain_runs.json"


class RealLinuxToolchainTests(unittest.TestCase):
    def test_equal_blind_budget_and_three_projects(self):
        report = json.loads(EVIDENCE.read_text())
        self.assertEqual(report["blind_protocol"]["candidate_budget_per_task"], 3)
        self.assertTrue(report["blind_protocol"]["same_budget"])
        self.assertFalse(report["blind_protocol"]["cross_policy_results_visible"])
        self.assertEqual({project["name"] for project in report["projects"]}, {
            "OpenTitan alert_handler", "Chipyard SmallBoomV3Config", "BlackParrot e_bp_multicore_2_cfg"
        })

    def test_simulator_metrics_are_not_promoted_to_top_level_physical_ppa(self):
        report = json.loads(EVIDENCE.read_text())
        self.assertIsNone(report["comparison"]["gate_count"])
        self.assertIsNone(report["comparison"]["sta_timing"])
        self.assertIsNone(report["comparison"]["ppa_winner"])
        for project in report["projects"]:
            self.assertFalse(project["gate_valid"])
            self.assertFalse(project["physical_ppa_claim"])

    def test_linux_statuses_are_explicitly_unfinished(self):
        report = json.loads(EVIDENCE.read_text())
        bp = next(project for project in report["projects"] if project["name"].startswith("BlackParrot"))
        cy = next(project for project in report["projects"] if project["name"].startswith("Chipyard"))
        self.assertTrue(bp["measured"]["linux_image_built"])
        self.assertFalse(bp["measured"]["linux_boot_pass"])
        self.assertFalse(cy["measured"]["linux_workload"]["boot_pass"])

    def test_chipyard_full_verilator_link_is_recorded_as_passed(self):
        report = json.loads(EVIDENCE.read_text())
        chipyard = next(project for project in report["projects"] if project["name"].startswith("Chipyard"))
        build = chipyard["measured"]["full_simulator_build"]
        self.assertEqual(build["status"], "passed")
        self.assertGreater(build["binary_bytes"], 10_000_000)
        self.assertEqual(len(build["binary_sha256"]), 64)

    def test_three_reproducible_physical_slices_are_linked(self):
        report = json.loads(EVIDENCE.read_text())
        slices = report["physical_project_slices"]
        for name in ("opentitan_prim_count", "chipyard_smallboom_alu", "blackparrot_cce_alu"):
            item = slices[name]
            self.assertTrue(item["gate_valid"])
            self.assertTrue(item["timing_valid"])
            self.assertFalse(item["timing_contract_pass"])
            self.assertFalse(item["ppa_win"])
            self.assertEqual(item["routing_violations"], 0)
            self.assertEqual(item["drc_violations"], 0)
