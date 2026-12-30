"""Build the unified CandidateManifest collection from committed evidence."""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
from typing import Any

from candidate_manifest import CandidateManifest, file_ref, manifest_collection, normalize_metrics


HERE = Path(__file__).resolve().parent
EVIDENCE = HERE / "evidence"


def _read(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _case_manifest(summary_row: dict[str, str]) -> CandidateManifest:
    task_id = summary_row["task"]
    case_path = EVIDENCE / "cases" / f"{task_id}.json"
    case = _read(case_path)
    selected_name = summary_row["llm_choice"]
    trial = case["trials"][selected_name]
    physical_name = trial.get("physical", selected_name)
    physical = case["physical"].get(physical_name)
    if not physical:
        raise ValueError(f"missing physical evidence for {task_id}/{physical_name}")
    raw_metrics = physical.get("metrics", {})
    checks = raw_metrics.get("checks", {})
    is_template = selected_name == "baseline" or selected_name in case.get("legacy", [])
    status = {
        "raw_valid": None if is_template else True,
        "compiler_repaired": False,
        "typed_ir_valid": None,
        # The archived search evidence contains an integer identity proof and
        # a word-level RTL proof.  It does not contain the newer bit-vector
        # certificate, so this field remains unknown instead of being inferred.
        "bitvector_proof_valid": None,
        "sequential_equivalence_valid": None,
        "rtl_valid": bool(raw_metrics.get("feasible")),
        "gate_valid": bool(raw_metrics.get("gate_valid")),
        "clock_constraint_valid": bool(raw_metrics.get("sdc_sha")) and bool(checks.get("setup_constraints")),
        "sta_valid": bool(checks.get("sta_complete")),
        "timing_met": bool(checks.get("setup")) and bool(checks.get("hold")),
        "route_valid": bool(checks.get("drt")),
        "pnr_valid": bool(checks.get("drt")) and bool(checks.get("parasitics")),
        "drc_valid": None,
        "antenna_valid": bool(checks.get("antenna")),
        "lvs_valid": None,
        "psm_valid": None,
        "ir_em_valid": None,
        "pvt_sta_valid": None,
        # The archived unit evidence has deterministic gate regression, yet it
        # is not an OS or Linux workload trace.  Keep the system-workload gate
        # unknown instead of aliasing gate simulation to workload completion.
        "workload_valid": None,
        "dft_valid": None,
        "package_io_valid": None,
        "ppa_win": float(summary_row.get("llm", "inf")) < 1.0,
    }
    metrics = dict(raw_metrics)
    if "power" in metrics:
        metrics["power_total_mw"] = metrics["power"]
    if "test_power" in metrics:
        metrics["test_power_mw"] = metrics["test_power"]
    metrics = normalize_metrics(metrics, source="joint_search_case")
    metrics["ppa_cost_vs_baseline"] = float(summary_row.get("llm", "nan"))
    metrics["ppa_cost_vs_legacy"] = float(summary_row.get("pct_vs_legacy", "nan"))
    constraints = {
        "technology": "Nangate45",
        "clock_period_ns": 5,
        "density": 0.60,
        "routing_adjustment": 0.30,
        "route_seed": 42,
        "source_protocol": "experiments/joint_search/discovery/protocol.json",
    }
    artifacts = {
        "case": file_ref(case_path, root=EVIDENCE),
        "selected_spec": file_ref(EVIDENCE / "selected" / f"{task_id}.json", root=EVIDENCE),
        "summary": file_ref(EVIDENCE / "summary.csv", root=EVIDENCE),
    }
    return CandidateManifest(
        candidate_id=f"joint-{task_id}-{selected_name}",
        project="MERIDIAN-joint-search",
        workload={"task_id": task_id, "op": summary_row["op"], "split": "holdout", "candidate": selected_name},
        source={"kind": "archived arithmetic search", "policy": selected_name.split("_")[0], "physical_candidate": physical_name},
        constraints=constraints,
        status=status,
        metrics=metrics,
        artifacts=artifacts,
        profile="unit_ppa",
        provenance={"trial": selected_name, "physical": physical_name, "case_sha256": artifacts["case"].get("sha256")},
        notes=["The archived case has integer and word-level RTL evidence. Bit-vector and sequential-equivalence certificates were not present in this older bundle."],
    )


def _canonical_status(raw: dict[str, Any]) -> dict[str, Any]:
    status: dict[str, Any] = {}
    for key, value in raw.items():
        status[key.replace("-", "_")] = value
    return status


def _full_top_manifest(entry: dict[str, Any], root: Path, collection_path: Path) -> CandidateManifest:
    name = entry["name"]
    detail_path = root / "full_top_backend" / name / "status.json"
    detail = _read(detail_path) if detail_path.exists() else {}
    declared = _canonical_status(detail.get("status", {}))
    status = {
        "raw_valid": declared.get("raw_valid", entry.get("rtl_valid")),
        "compiler_repaired": declared.get("compiler_repaired", None),
        "typed_ir_valid": declared.get("typed_ir_valid"),
        "bitvector_proof_valid": declared.get("bitvector_proof_valid"),
        "sequential_equivalence_valid": declared.get("sequential_equivalence_valid"),
        "rtl_valid": declared.get("rtl_valid", entry.get("rtl_valid")),
        "gate_valid": declared.get("gate_valid", entry.get("gate_valid")),
        "clock_constraint_valid": declared.get("clock_constraint_valid", bool(entry.get("constraint"))),
        "sta_valid": declared.get("sta_valid", entry.get("sta_valid")),
        "timing_met": declared.get("timing_met", entry.get("timing_met")),
        "route_valid": declared.get("route_valid", entry.get("pnr_valid")),
        "pnr_valid": declared.get("pnr_valid", entry.get("pnr_valid")),
        "drc_valid": declared.get("drc_valid", entry.get("drc_valid")),
        "antenna_valid": declared.get("antenna_valid"),
        "lvs_valid": declared.get("lvs_valid", entry.get("lvs_valid")),
        "psm_valid": declared.get("psm_valid", entry.get("psm_valid")),
        "ir_em_valid": declared.get("ir_em_valid"),
        "pvt_sta_valid": declared.get("pvt_sta_valid"),
        "workload_valid": declared.get("workload_valid", entry.get("linux_boot_sim_valid")),
        "dft_valid": declared.get("dft_valid"),
        "package_io_valid": declared.get("package_io_valid"),
        "ppa_win": entry.get("ppa_valid"),
    }
    metrics = normalize_metrics(entry.get("metrics", {}), source="full_top_backend")
    artifacts = {"full_top_manifest": file_ref(root / "full_top_backend" / "full_top_manifest.json", root=root)}
    for key, relative in entry.get("artifact_paths", {}).items():
        artifacts[key] = file_ref(root / relative, root=root)
    if detail_path.exists():
        artifacts["detailed_status"] = file_ref(detail_path, root=root)
    profile = "full_top_physical"
    notes = list(entry.get("caveats", []))
    if entry.get("technology") == "nangate45":
        notes.append("Native Nangate45 result. It is excluded from same-node Sky130HD PPA comparisons.")
    return CandidateManifest(
        candidate_id=f"fulltop-{name}",
        project=entry.get("top", name),
        workload={"task_id": name, "kind": "complete RTL top", "linux_boot": bool(entry.get("linux_boot_sim_valid"))},
        source={"kind": entry.get("source_kind", "complete-top backend evidence"), "top": entry.get("top")},
        constraints={"technology": entry.get("technology"), "constraint": entry.get("constraint"), "flow": "full_top_backend"},
        status=status,
        metrics=metrics,
        artifacts=artifacts,
        profile=profile,
        provenance={"manifest_source": file_ref(collection_path, root=root)},
        notes=notes,
    )


def build(root: Path = EVIDENCE) -> dict[str, Any]:
    with (root / "summary.csv").open(encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream))
    manifests = [_case_manifest(row) for row in rows]
    full_top = _read(root / "full_top_backend" / "full_top_manifest.json")
    collection_path = root / "full_top_backend" / "full_top_manifest.json"
    manifests.extend(_full_top_manifest(entry, root, collection_path) for entry in full_top["experiments"])
    return manifest_collection(manifests)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence", type=Path, default=EVIDENCE)
    parser.add_argument("--output", type=Path, default=EVIDENCE / "candidate_manifests.json")
    args = parser.parse_args()
    report = build(args.evidence.resolve())
    target = args.output if args.output.is_absolute() else Path.cwd() / args.output
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({k: report[k] for k in ("schema_version", "manifest_count", "qualified_count")}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
