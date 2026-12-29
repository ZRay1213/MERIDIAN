import json
from pathlib import Path


EVIDENCE = Path(__file__).with_name("evidence") / "unified_backend_constraints.json"


def test_three_adapters_share_one_physical_contract():
    report = json.loads(EVIDENCE.read_text())
    assert report["common"]["pdk"] == "sky130A"
    assert report["common"]["standard_cell_library"] == "sky130_fd_sc_hd"
    assert report["common"]["clock_period_ps"] == 2000
    assert report["common"]["max_delay_ps"] == 1800
    assert len(report["projects"]) == 3
    assert report["calibration_run"]["same_common_contract"] is True


def test_blocked_project_runs_are_not_promoted_to_ppa():
    report = json.loads(EVIDENCE.read_text())
    assert all(project["physical_status"] != "ppa_win" for project in report["projects"])
    assert report["calibration_run"]["timing_contract_pass"] is False
    assert report["calibration_run"]["ppa_win"] is False
