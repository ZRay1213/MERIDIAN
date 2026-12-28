"""Reproduce the small Context/Search budget experiment without OpenROAD."""

from __future__ import annotations

import argparse
import json
import random
from pathlib import Path
from typing import Any

from auto_iterate import admit, random_spec, theory_spec
from context_store import ContextStore
from search_policy import SearchBudget, SearchScheduler


TASKS = (
    "tasks/train/tm1.json",
    "tasks/train/tf1.json",
    "tasks/holdout/m1.json",
    "tasks/holdout/f1.json",
    "tasks/holdout/c1.json",
    "tasks/holdout/c2.json",
)


def load(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def run(root: Path) -> dict[str, Any]:
    fixed_total = fixed_pass = 0
    split_total = split_pass = 0
    audits = 0
    per_task: list[dict[str, Any]] = []
    for relative in TASKS:
        task = load(root / relative)
        specs = [theory_spec(task)] + [random_spec(task, random.Random(seed)) for seed in (0, 1)]
        fixed_results = [bool(admit(task, spec)["raw-valid"]) for spec in specs]
        fixed_pass += sum(fixed_results)
        fixed_total += len(fixed_results)

        scheduler = SearchScheduler()
        budget = SearchBudget(model_calls=3, backend_runs=0, wall_seconds=60, audit_calls=1)
        split_results = []
        for spec in specs:
            role = scheduler.choose()
            scheduler.record(role, 0.0)
            if not budget.reserve(model_calls=1):
                split_results.append(False)
                continue
            split_results.append(bool(admit(task, spec)["raw-valid"]))
        split_pass += sum(split_results)
        split_total += len(split_results)
        scheduler.record(scheduler.choose_audit(), 0.0)
        audits += int(budget.reserve(audit_calls=1))
        per_task.append(
            {
                "task": relative,
                "fixed_admitted": sum(fixed_results),
                "split_admitted": sum(split_results),
                "split_roles": ["algorithm", "schedule", "backend"],
                "audit_role": "critic",
            }
        )

    store = ContextStore(root)
    refs = store.register_many(
        [
            ("README.md", "doc", ("overview",)),
            ("AUTO_ITERATION.md", "doc", ("search",)),
            ("TYPED_IR.md", "doc", ("formal",)),
            ("evidence/summary.csv", "evidence", ("ppa",)),
            ("evidence/statuses.json", "evidence", ("status",)),
            ("tasks/manifest.json", "contract", ("contract",)),
        ]
    )
    packet_bytes = {}
    for limit in (4096, 8192, 16384, 24576):
        packet = store.packet(
            task_id="context-benchmark",
            objective="measure bounded retrieval",
            contract_digest="local",
            refs=refs,
            budget={"model_calls": 1},
            max_bytes=limit,
        )
        packet_bytes[str(limit)] = {
            "loaded_bytes": sum(len(text.encode("utf-8")) for text in packet.loaded.values()),
            "loaded_refs": len(packet.loaded),
        }
    return {
        "schema": 1,
        "tasks": list(TASKS),
        "fixed_enumeration": {"admitted": fixed_pass, "total": fixed_total},
        "split_proposal_and_audit": {"admitted": split_pass, "total": split_total, "audits": audits},
        "context_packet": packet_bytes,
        "openroad_runs": 0,
        "physical_ppa_claim": False,
        "per_task": per_task,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=Path("evidence/context_search_rsi_replay.json"))
    args = parser.parse_args()
    root = Path(__file__).resolve().parent
    report = run(root)
    target = args.output if args.output.is_absolute() else root / args.output
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
