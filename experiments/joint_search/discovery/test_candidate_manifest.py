import json
import tempfile
import unittest
from pathlib import Path

try:
    from .candidate_manifest import (
        CandidateManifest,
        PROFILES,
        evaluate_gates,
        manifest_collection,
        normalize_metrics,
    )
    from .build_candidate_manifests import build
except ImportError:
    from candidate_manifest import CandidateManifest, PROFILES, evaluate_gates, manifest_collection, normalize_metrics
    from build_candidate_manifests import build


class CandidateManifestTests(unittest.TestCase):
    def _status(self, **updates):
        status = {key: True for key in PROFILES["unit_ppa"]}
        status.update(updates)
        return status

    def test_unknown_gate_blocks_promotion(self):
        report = evaluate_gates(self._status(sta_valid=None), profile="unit_ppa")
        self.assertFalse(report["passed"])
        self.assertEqual(report["first_failed"], "sta_valid")
        self.assertFalse(report["results"]["sta_valid"]["effective"])

    def test_later_declared_pass_is_kept_but_effectively_blocked(self):
        report = evaluate_gates(self._status(gate_valid=False, sta_valid=True), profile="unit_ppa")
        self.assertEqual(report["first_failed"], "gate_valid")
        self.assertTrue(report["results"]["sta_valid"]["declared"])
        self.assertFalse(report["results"]["sta_valid"]["effective"])

    def test_metric_aliases_keep_units(self):
        metrics = normalize_metrics({"area": 10, "period": 2.5, "test_energy": 0.7, "wire": 123})
        self.assertEqual(metrics["stdcell_area_um2"], 10)
        self.assertEqual(metrics["clock_period_ns"], 2.5)
        self.assertEqual(metrics["energy_per_output_pj"], 0.7)
        self.assertEqual(metrics["wirelength_um"], 123)

    def test_missing_metric_blocks_profile(self):
        manifest = CandidateManifest(
            candidate_id="missing-metric",
            project="MERIDIAN",
            workload={},
            source={},
            constraints={},
            status=self._status(),
            metrics={"area": 10, "period": 2},
            profile="unit_ppa",
        )
        self.assertFalse(manifest.eligible)
        self.assertEqual(manifest.effective_stage, "metrics_valid")
        self.assertIn(["energy_per_output_pj", "energy_per_output_j"], manifest.gate_report["metrics"]["missing"])

    def test_status_implication_blocks_contradiction(self):
        status = self._status(sta_valid=True, clock_constraint_valid=False)
        manifest = CandidateManifest(
            candidate_id="contradiction",
            project="MERIDIAN",
            workload={},
            source={},
            constraints={},
            status=status,
            metrics={"area": 10, "period": 2, "test_energy": 1},
            profile="unit_ppa",
        )
        self.assertFalse(manifest.eligible)
        self.assertEqual(manifest.effective_stage, "clock_constraint_valid")
        self.assertTrue(manifest.gate_report["consistency_errors"])

    def test_ppa_measurement_is_not_promotion(self):
        manifest = CandidateManifest(
            candidate_id="blocked-ppa",
            project="MERIDIAN",
            workload={},
            source={},
            constraints={},
            status=self._status(ppa_win=True, timing_met=False),
            metrics={"area": 10, "period": 2, "test_energy": 1},
            profile="unit_ppa",
        )
        self.assertTrue(manifest.status["ppa_win"])
        self.assertFalse(manifest.ppa_promotable)

    def test_manifest_roundtrip_and_hash(self):
        manifest = CandidateManifest(
            candidate_id="test-1",
            project="MERIDIAN",
            workload={"task_id": "f1"},
            source={"kind": "test"},
            constraints={"pdk": "Nangate45"},
            status=self._status(raw_valid=True, compiler_repaired=False),
            metrics={"area": 10, "period": 2, "test_energy": 1},
            profile="unit_ppa",
        )
        value = manifest.to_dict()
        self.assertTrue(value["eligible"])
        self.assertEqual(value["effective_stage"], "qualified")
        self.assertEqual(CandidateManifest.from_dict(value).candidate_id, "test-1")
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "manifest.json"
            manifest.write(path)
            self.assertEqual(json.loads(path.read_text())["candidate_id"], "test-1")

    def test_committed_evidence_builds_all_requested_projects(self):
        root = Path(__file__).resolve().parent / "evidence"
        report = build(root)
        names = {item["project"] for item in report["candidates"]}
        self.assertGreaterEqual(report["manifest_count"], 18)
        self.assertIn("ibex_core", names)
        self.assertIn("ChipTop", names)
        self.assertIn("bp_multi_top", names)
        self.assertTrue(any(item["workload"]["op"] == "matmul" for item in report["candidates"]))
        self.assertTrue(any(item["workload"]["op"] == "fir" for item in report["candidates"]))
        self.assertTrue(any(item["workload"]["op"] == "conv2d" for item in report["candidates"]))

    def test_collection_is_serializable(self):
        manifest = CandidateManifest(
            candidate_id="test-2",
            project="MERIDIAN",
            workload={}, source={}, constraints={}, status=self._status(), profile="unit_ppa",
        )
        self.assertEqual(manifest_collection([manifest])["manifest_count"], 1)


if __name__ == "__main__":
    unittest.main()
