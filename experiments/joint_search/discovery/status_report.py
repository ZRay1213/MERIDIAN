"""Materialize provenance stages from the committed evidence folder.

This works without raw P&R directories, which makes the five status fields
available in a clean checkout as well as in a live backend run.
"""
from __future__ import annotations

from pathlib import Path
import argparse
import json

from status import classify_candidate


def read(path):
    return json.loads(Path(path).read_text())


def report(evidence: Path, output: Path) -> dict:
    rows = {}
    for case_path in sorted((evidence / "cases").glob("*.json")):
        case = read(case_path)
        baseline = case["physical"]["baseline"]["metrics"]
        traces = case.get("traces", {})
        candidates = {}
        for policy, trace in traces.items():
            for step in trace:
                name = step["name"]
                physical_name = case["trials"][name].get("physical", name)
                physical = case["physical"].get(physical_name)
                candidates[name] = classify_candidate(
                    formal=step.get("formal"),
                    spec=step.get("spec"),
                    record={"metrics": physical.get("metrics", {})} if physical else None,
                    baseline_metrics=baseline,
                    physical=physical,
                    source="llm" if policy in ("learn", "llm", "frozen", "no_library") else policy,
                )
        for name, trial in case.get("trials", {}).items():
            if name in candidates:
                continue
            physical_name = trial.get("physical", name)
            physical = case["physical"].get(physical_name)
            candidates[name] = classify_candidate(
                spec=trial.get("spec"),
                record={"metrics": physical.get("metrics", {})} if physical else None,
                baseline_metrics=baseline,
                physical=physical,
                source="template" if name in case.get("legacy", []) + case.get("supplement", []) else "random",
            )
        rows[case_path.stem] = candidates
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(rows, indent=2, ensure_ascii=False) + "\n")
    return rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("evidence", type=Path, nargs="?", default=Path("evidence"))
    parser.add_argument("output", type=Path, nargs="?", default=Path("evidence/statuses.json"))
    args = parser.parse_args()
    data = report(args.evidence, args.output)
    print("cases", len(data), "candidates", sum(len(v) for v in data.values()))
