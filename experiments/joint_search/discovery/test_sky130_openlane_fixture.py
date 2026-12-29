import json
from pathlib import Path


EVIDENCE = Path(__file__).with_name("evidence") / "sky130_openlane_fixture.json"


def test_sky130_fixture_records_real_physical_flow():
    report = json.loads(EVIDENCE.read_text())
    assert report["physical_results"]["gate_valid"] is True
    assert report["physical_results"]["timing_valid"] is True
    assert report["physical_results"]["ppa_valid"] is True
    assert report["run"]["gds_bytes"] > 1_000_000
    assert report["physical_results"]["routing_violations"] == 0
    assert report["physical_results"]["klayout_drc_violations"] == 0


def test_sky130_fixture_exposes_timing_failure_instead_of_claiming_a_win():
    report = json.loads(EVIDENCE.read_text())
    timing = report["physical_results"]["sta"]
    assert timing["wns_ns"] < 0
    assert timing["setup_pass"] is False
    assert timing["timing_contract_pass"] is False
    assert report["status_taxonomy"]["ppa_win"] is False


def test_sky130_fixture_keeps_reproduction_inputs_with_reports():
    evidence_dir = EVIDENCE.parent.parent.parent / "evidence" / "openlane_fixture_sdc"
    for name in ("config.json", "constraints.sdc", "meridian_core.v"):
        assert (evidence_dir / name).is_file()


def test_sky130_fixture_is_marked_as_a_calibration_slice():
    report = json.loads(EVIDENCE.read_text())
    assert report["project_scope"]["is_top_level_project"] is False
