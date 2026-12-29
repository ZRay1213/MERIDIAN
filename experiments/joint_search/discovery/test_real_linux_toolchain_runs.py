import json
from pathlib import Path


EVIDENCE = Path(__file__).with_name("evidence") / "real_linux_toolchain_runs.json"


def test_real_linux_report_has_equal_blind_budget_and_three_projects():
    report = json.loads(EVIDENCE.read_text())
    assert report["blind_protocol"]["candidate_budget_per_task"] == 3
    assert report["blind_protocol"]["same_budget"] is True
    assert report["blind_protocol"]["cross_policy_results_visible"] is False
    assert {project["name"] for project in report["projects"]} == {
        "OpenTitan alert_handler",
        "Chipyard SmallBoomV3Config",
        "BlackParrot e_bp_multicore_2_cfg",
    }


def test_real_linux_report_does_not_promote_simulator_metrics_to_physical_ppa():
    report = json.loads(EVIDENCE.read_text())
    assert report["comparison"]["gate_count"] is None
    assert report["comparison"]["sta_timing"] is None
    assert report["comparison"]["ppa_winner"] is None
    for project in report["projects"]:
        assert project["gate_valid"] is False
        assert project["physical_ppa_claim"] is False


def test_blackparrot_linux_boot_status_is_explicitly_unfinished():
    blackparrot = next(
        project
        for project in json.loads(EVIDENCE.read_text())["projects"]
        if project["name"].startswith("BlackParrot")
    )
    assert blackparrot["measured"]["linux_image_built"] is True
    assert blackparrot["measured"]["linux_boot_pass"] is False


def test_chipyard_full_verilator_link_is_recorded_as_passed():
    chipyard = next(
        project
        for project in json.loads(EVIDENCE.read_text())["projects"]
        if project["name"].startswith("Chipyard")
    )
    build = chipyard["measured"]["full_simulator_build"]
    assert build["status"] == "passed"
    assert build["binary_bytes"] > 10_000_000
    assert len(build["binary_sha256"]) == 64
