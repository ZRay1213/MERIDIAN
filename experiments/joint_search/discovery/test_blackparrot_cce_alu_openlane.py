import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]
EVIDENCE = Path(__file__).with_name("evidence") / "blackparrot_cce_alu_slice_openlane.json"


def test_blackparrot_slice_has_real_gate_sta_pnr_artifacts():
    report = json.loads(EVIDENCE.read_text())
    physical = report["physical_results"]
    assert report["project_scope"]["is_top_level_project"] is False
    assert physical["gate_valid"] is True
    assert physical["timing_valid"] is True
    assert physical["routing_violations"] == 0
    assert physical["klayout_drc_violations"] == 0
    assert report["run"]["gds_bytes"] > 1_000_000
    assert (ROOT / report["artifacts"]["gds"]).is_file()
    assert (ROOT / report["artifacts"]["metrics_csv"]).is_file()


def test_blackparrot_slice_exposes_setup_failure_and_repair():
    report = json.loads(EVIDENCE.read_text())
    assert report["compatibility_repair"]["compiler_repaired"] is True
    assert report["status_taxonomy"]["compiler_repaired"] is True
    assert report["physical_results"]["sta"]["setup_pass"] is False
    assert report["physical_results"]["sta"]["hold_pass"] is True
    assert report["status_taxonomy"]["ppa_win"] is False
