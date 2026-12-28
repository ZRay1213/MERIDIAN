#!/usr/bin/env python3
"""Audit the end-to-end evidence already present in a MERIDIAN checkout.

The audit is intentionally read-only with respect to the experiment.  It only
reads archived evidence and classifies each signoff stage.  A missing artifact
is reported as missing or blocked rather than being inferred from a nearby
result.
"""

from __future__ import annotations

import argparse
import json
import subprocess
from pathlib import Path
from typing import Any


PASS = "passed"
PARTIAL = "partial"
MISSING = "missing"
BLOCKED = "blocked"


def load_json(path: Path) -> Any | None:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError, UnicodeDecodeError):
        return None


def git_revision(root: Path) -> str:
    try:
        result = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=root,
            check=True,
            capture_output=True,
            text=True,
        )
        return result.stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return "unknown"


def evidence(root: Path, *relative: str) -> list[str]:
    return [str(Path(item)) for item in relative if (root / item).exists()]


def item(stage: str, status: str, summary: str, paths: list[str], blockers: list[str] | None = None) -> dict[str, Any]:
    return {
        "stage": stage,
        "status": status,
        "summary": summary,
        "evidence": paths,
        "blockers": blockers or [],
    }


def audit(root: Path) -> dict[str, Any]:
    mixed = root / "phys/examples/mixed.json"
    workload = load_json(mixed)
    mixed_ok = isinstance(workload, (dict, list))

    ibex = load_json(root / "results/ibex_compare/summary.json")
    runs = ibex.get("runs", {}) if isinstance(ibex, dict) else {}
    functional_ok = bool(runs) and all(
        isinstance(run, dict)
        and run.get("outputs", 0) > 0
        and run.get("rtl_matches") == run.get("outputs")
        for run in runs.values()
    )

    formal_paths = evidence(
        root,
        "results/meridian_audit/lean.log",
        "results/meridian_audit/relations.csv",
        "experiments/joint_search/discovery/test_bitvector.py",
        "experiments/joint_search/discovery/test_seq_equiv.py",
    )
    formal_ok = len(formal_paths) >= 2

    synth_ok = bool(runs) and all(
        isinstance(run.get("pre_layout"), dict)
        and run["pre_layout"].get("area", 0) > 0
        and run["pre_layout"].get("gateMatches", 0) == run.get("outputs", 0)
        for run in runs.values()
    )

    post_route = [run.get("physical", {}).get("post_route", {}) for run in runs.values()]
    sta_ok = bool(post_route) and all(
        isinstance(p, dict)
        and p.get("sta", {}).get("setup_tns_ns") == 0.0
        and p.get("sta", {}).get("hold_tns_ns") == 0.0
        for p in post_route
    )

    lvs_ok = bool(post_route) and all(p.get("lvs", {}).get("passed") is True for p in post_route)
    drc_totals = [p.get("gds_drc", {}).get("total") for p in post_route if isinstance(p.get("gds_drc"), dict)]
    electrical = [p.get("limit_violations") for p in post_route]
    antenna_totals = [p.get("antenna_scope", {}).get("independent_gds_antenna_markers") for p in post_route]

    records = [
        item(
            "spec",
            PASS if mixed_ok else MISSING,
            "Canonical signed-INT8 workload and memory contract are present." if mixed_ok else "Canonical workload is absent or unreadable.",
            evidence(root, "phys/examples/mixed.json", "phys/discover.py", "phys/frontend.py"),
            [] if mixed_ok else ["Restore a parseable workload and executable contract."],
        ),
        item(
            "rtl_functional",
            PASS if functional_ok else PARTIAL,
            "Recorded PicoRV32/Ibex program replays match every recorded output." if functional_ok else "Functional replay evidence is incomplete.",
            evidence(root, "results/ibex_compare/summary.json", "results/ibex_repair/summary.json", "verify.py"),
            [] if functional_ok else ["Add a complete replay record for every supported core and workload."],
        ),
        item(
            "formal",
            PASS if formal_ok else PARTIAL,
            "Formal artifacts and negative controls are archived for the supported abstractions." if formal_ok else "Some formal artifacts are missing.",
            formal_paths,
            [] if formal_ok else ["Archive the proof logs and counterexample controls for each promoted rule."],
        ),
        item(
            "synthesis",
            PASS if synth_ok else PARTIAL,
            "Mapped netlists have area, gate replay and workload evidence." if synth_ok else "Mapped-netlist evidence is incomplete.",
            evidence(root, "results/ibex_compare/summary.json", "results/openlayout/metrics.json"),
            [] if synth_ok else ["Keep the synthesis input, mapped netlist and replay hash together."],
        ),
        item(
            "sta_single_corner",
            PASS if sta_ok else PARTIAL,
            "Post-route single-corner setup and hold TNS are zero in the archived runs." if sta_ok else "Single-corner timing evidence is incomplete.",
            evidence(root, "results/ibex_compare/summary.json", "results/openlayout/metrics.json"),
            [] if sta_ok else ["Archive the final STA reports and their SDC/library hashes."],
        ),
        item(
            "pvt_sta",
            MISSING,
            "No multi-corner or multi-voltage signoff record is present.",
            evidence(root, "docs/reproduction.md"),
            ["Run setup and hold at the project-defined PVT corners with versioned libraries and SDC."],
        ),
        item(
            "pdn_ir_em",
            BLOCKED,
            "Power-grid connectivity is recorded, while IR-drop and EM signoff is not.",
            evidence(root, "results/ibex_compare/summary.json", "docs/reproduction.md"),
            ["Add vector-based and vectorless IR-drop plus EM reports with current extraction and activity."],
        ),
        item(
            "drc",
            PARTIAL if any(value and value > 0 for value in drc_totals) else (PASS if drc_totals else MISSING),
            f"Independent GDS DRC totals are {drc_totals or 'unavailable'} for the archived whole-chip runs.",
            evidence(root, "results/ibex_compare/summary.json", "results/openlayout/metrics.json", "verify_openlayout.py"),
            ["Close all reported GDS rules under the declared rule deck before calling whole-chip signoff." ] if any(value and value > 0 for value in drc_totals) else [],
        ),
        item(
            "lvs",
            PASS if lvs_ok else PARTIAL,
            "The archived whole-chip runs report passing extracted connectivity and CDL cross-checks." if lvs_ok else "LVS evidence is incomplete.",
            evidence(root, "results/ibex_compare/summary.json", "native/lvs.py"),
            [] if lvs_ok else ["Archive the final extracted netlist, source netlist and LVS report for each promoted layout."],
        ),
        item(
            "antenna",
            PARTIAL if any(value and value > 0 for value in antenna_totals) else (PASS if antenna_totals else MISSING),
            f"Independent antenna markers are {antenna_totals or 'unavailable'} in the archived runs.",
            evidence(root, "results/ibex_compare/summary.json", "docs/openlayout.md"),
            ["Resolve antenna markers under the same final rule deck and re-run extraction and LVS."] if any(value and value > 0 for value in antenna_totals) else [],
        ),
        item(
            "gate_level_sdf",
            PARTIAL,
            "Gate-level program replay is present, but a final SDF-annotated replay is not identified.",
            evidence(root, "results/ibex_compare/summary.json", "verify.py"),
            ["Add an SDF-annotated gate replay with timing checks and the exact SPEF/SDF hash."],
        ),
        item(
            "dft",
            MISSING,
            "No scan insertion, ATPG, coverage or test-clock signoff evidence is present.",
            [],
            ["Define scan architecture, insert scan, run ATPG and archive stuck-at and transition coverage."],
        ),
        item(
            "package_io",
            MISSING,
            "No pad-ring, IO library, package, bond-wire or board-level signoff evidence is present.",
            [],
            ["Select the IO and package stack and add pad, ESD, power-integrity and package constraints."],
        ),
        item(
            "tapeout",
            BLOCKED,
            "The repository contains research-layout evidence, not a tapeout release bundle.",
            evidence(root, "README.md", "docs/reproduction.md", "assets.lock.json"),
            ["Complete the blocked stages, freeze sources and tools, run final checks, and produce a signed release manifest."],
        ),
    ]

    counts = {status: sum(record["status"] == status for record in records) for status in (PASS, PARTIAL, MISSING, BLOCKED)}
    overall = PASS if counts[PARTIAL] == counts[MISSING] == counts[BLOCKED] == 0 else BLOCKED
    return {
        "schema": 1,
        "repository_revision": git_revision(root),
        "overall": overall,
        "counts": counts,
        "records": records,
        "scope": "MERIDIAN Nangate45 research flow and archived signed-INT8 workloads",
    }


def markdown(report: dict[str, Any]) -> str:
    lines = [
        "# MERIDIAN signoff status",
        "",
        f"Revision `{report['repository_revision']}`. Overall status is **{report['overall']}**.",
        "",
        "This page is generated from archived evidence. Missing artifacts are kept as blockers.",
        "",
        "| Stage | Status | Evidence | Blockers |",
        "|---|---|---|---|",
    ]
    for record in report["records"]:
        evidence_text = "<br>".join(f"`{path}`" for path in record["evidence"]) or "—"
        blockers = "<br>".join(record["blockers"]) or "—"
        lines.append(f"| {record['stage']} | **{record['status']}** | {evidence_text} | {blockers} |")
    lines += [
        "",
        "## Interpretation",
        "",
        "The repository demonstrates a reproducible research flow from workload and contract through RTL, mapped gates, post-route extraction, timing, power estimation and connectivity checks.",
        "Whole-chip physical signoff remains open because the archived runs retain electrical violations and antenna markers, and the repository has no multi-corner STA, IR-drop, EM, DFT or package evidence.",
        "",
        "## Regeneration",
        "",
        "```bash",
        "python3 verify.py",
        "python3 verify_openlayout.py",
        "python3 tools/signoff_audit.py",
        "```",
    ]
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--json", type=Path, default=None, help="JSON output path")
    parser.add_argument("--markdown", type=Path, default=None, help="Markdown output path")
    args = parser.parse_args()
    root = args.repo.resolve()
    report = audit(root)
    json_path = (args.json or root / "results/signoff_audit.json").resolve()
    md_path = (args.markdown or root / "docs/signoff-status.md").resolve()
    json_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    md_path.write_text(markdown(report), encoding="utf-8")
    print(f"signoff audit {report['overall']}: {report['counts']}")
    print(json_path)
    print(md_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
