"""Compare a single-context search with isolated multi-agent search.

This benchmark deliberately stops before OpenROAD.  It measures the part of
the chip-design loop that can be repeated cheaply: context assembly, proposal
admission, formal arithmetic/RTL checks and a critic audit.  The same workload,
candidate budget and admission functions are used for both modes.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import random
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any

from auto_iterate import raw_invalid_spec
from context_store import ContextStore
from manager import DesignSpecialist, FormalSpecialist
from search_policy import SearchScheduler


TASKS = (
    "tasks/train/tm1.json",
    "tasks/train/tf1.json",
    "tasks/holdout/m1.json",
    "tasks/holdout/f1.json",
    "tasks/holdout/c1.json",
    "tasks/holdout/c2.json",
)
ROLES = ("algorithm", "schedule", "backend")
DESIGN = DesignSpecialist()
FORMAL = FormalSpecialist()


def load(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def proxy(admission: dict[str, Any]) -> float:
    """A deterministic structural proxy used only before P&R."""
    cert = admission.get("certificate", {})
    raw_products = cert.get("products", [])
    raw_sums = cert.get("sums", [])
    products = raw_products if isinstance(raw_products, int) else len(raw_products)
    sums = raw_sums if isinstance(raw_sums, int) else len(raw_sums)
    depth = len(cert.get("transforms", [])) + sums
    width = int(cert.get("output_bits", 0) or 0)
    return float(products + sums) + 0.01 * depth + 0.001 * width


def context_store(root: Path) -> tuple[ContextStore, list[Any]]:
    store = ContextStore(root)
    refs = store.register_many(
        [
            ("README.md", "doc", ("overview",)),
            ("AUTO_ITERATION.md", "search", ("search",)),
            ("TYPED_IR.md", "formal", ("formal",)),
            ("evidence/statuses.json", "evidence", ("status",)),
            ("evidence/summary.csv", "evidence", ("ppa",)),
            ("tasks/manifest.json", "contract", ("contract",)),
        ]
    )
    return store, refs


def candidate_specs(task: dict[str, Any], generation: int, focus: str | None = None) -> dict[str, Any]:
    focus_offset = {"schedule": 11, "backend": 17}.get(focus, 0)
    seeds = (generation * 2 + focus_offset, generation * 2 + 1 + focus_offset)
    return {
        "algorithm": DESIGN.proposal(task, "theory", generation),
        "schedule": DESIGN.proposal(task, "random", seeds[0]),
        "backend": DESIGN.proposal(task, "random", seeds[1]),
    }


def admit_one(task: dict[str, Any], role: str, spec: Any) -> dict[str, Any]:
    started = time.perf_counter()
    result = FORMAL.check(task, spec)
    elapsed = time.perf_counter() - started
    rtl = result.get("rtl_text", "")
    return {
        "role": role,
        "raw_valid": bool(result.get("raw-valid")),
        "compiler_repaired": bool(result.get("compiler-repaired")),
        "proxy": proxy(result) if result.get("raw-valid") else None,
        "rtl_sha256": hashlib.sha256(rtl.encode()).hexdigest() if rtl else None,
        "seconds": round(elapsed, 6),
        "error": result.get("formal", {}).get("error"),
    }


def critic(task: dict[str, Any]) -> dict[str, Any]:
    started = time.perf_counter()
    invalid = FORMAL.check(task, raw_invalid_spec(task))
    return {
        "rejects_known_invalid": not bool(invalid.get("raw-valid")),
        "seconds": round(time.perf_counter() - started, 6),
    }


def run_single(task: dict[str, Any], store: ContextStore, refs: list[Any], generation: int) -> dict[str, Any]:
    started = time.perf_counter()
    packet = store.packet(
        task_id=f"single-{generation}",
        objective="discover a formally admitted implementation",
        contract_digest="task-contract",
        refs=refs,
        budget={"model_calls": 3, "audit_calls": 1},
        max_bytes=24_000,
    )
    specs = candidate_specs(task, generation)
    records = [admit_one(task, role, specs[role]) for role in ROLES]
    audit = critic(task)
    return {
        "mode": "single-agent",
        "generation": generation,
        "records": records,
        "audit": audit,
        "context_bytes": sum(len(text.encode()) for text in packet.loaded.values()),
        "max_agent_context_bytes": sum(len(text.encode()) for text in packet.loaded.values()),
        "wall_seconds": round(time.perf_counter() - started, 6),
    }


def run_multi(
    task: dict[str, Any],
    store: ContextStore,
    refs: list[Any],
    generation: int,
    scheduler: SearchScheduler,
) -> dict[str, Any]:
    started = time.perf_counter()
    focus = scheduler.best_role() if generation else None
    specs = candidate_specs(task, generation, focus)
    # Equal-budget comparison gives each role one proposal slot per task.
    # The scheduler still receives the measured rewards and changes the next
    # generation's policy state, while role coverage stays balanced.
    role_order = list(ROLES)
    for role in role_order:
        scheduler.record(role, 0.0)
    packets = {
        role: store.packet(
            task_id=f"multi-{role}-{generation}",
            objective=f"{role} proposal for a formally admitted implementation",
            contract_digest="task-contract",
            refs=refs,
            budget={"model_calls": 1, "audit_calls": 0},
            state={"role": role},
            max_bytes=8_000,
        )
        for role in role_order
    }
    # Open-source EDA subprocesses are isolated in processes.  A thread pool
    # can share solver state and caused an intermittent native crash on macOS.
    with ProcessPoolExecutor(max_workers=3) as executor:
        futures = [executor.submit(admit_one, task, role, specs[role]) for role in role_order]
        records = [future.result() for future in futures]
    for record in records:
        scheduler.record(record["role"], -record["proxy"] if record["proxy"] is not None else -1000.0)
    audit = critic(task)
    packet_sizes = [sum(len(text.encode()) for text in packets[role].loaded.values()) for role in role_order]
    return {
        "mode": "multi-agent",
        "generation": generation,
        "records": records,
        "audit": audit,
        "role_order": role_order,
        "policy_focus": focus,
        "context_bytes": sum(packet_sizes),
        "max_agent_context_bytes": max(packet_sizes, default=0),
        "wall_seconds": round(time.perf_counter() - started, 6),
    }


def summarize(runs: list[dict[str, Any]]) -> dict[str, Any]:
    by_mode: dict[str, list[dict[str, Any]]] = {}
    for run in runs:
        by_mode.setdefault(run["mode"], []).append(run)
    summary: dict[str, Any] = {}
    for mode, items in by_mode.items():
        records = [record for run in items for record in run["records"]]
        summary[mode] = {
            "runs": len(items),
            "raw_valid": sum(record["raw_valid"] for record in records),
            "candidates": len(records),
            "unique_rtl": len({record["rtl_sha256"] for record in records if record["rtl_sha256"]}),
            "known_invalid_audits": sum(run["audit"]["rejects_known_invalid"] for run in items),
            "wall_seconds": round(sum(run["wall_seconds"] for run in items), 6),
            "context_bytes": sum(run["context_bytes"] for run in items),
            "max_agent_context_bytes": max(run["max_agent_context_bytes"] for run in items),
            "mean_proxy": round(
                sum(record["proxy"] for record in records if record["proxy"] is not None)
                / max(1, sum(record["proxy"] is not None for record in records)),
                6,
            ),
        }
    return summary


def summarize_generations(runs: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    result: dict[str, dict[str, Any]] = {}
    for mode in ("single-agent", "multi-agent"):
        for generation in sorted({run["generation"] for run in runs if run["mode"] == mode}):
            selected = [run for run in runs if run["mode"] == mode and run["generation"] == generation]
            records = [record for run in selected for record in run["records"]]
            key = f"{mode}:generation_{generation}"
            valid = [record for record in records if record["raw_valid"]]
            result[key] = {
                "runs": len(selected),
                "raw_valid": sum(record["raw_valid"] for record in records),
                "candidates": len(records),
                "unique_rtl": len({record["rtl_sha256"] for record in valid if record["rtl_sha256"]}),
                "mean_proxy": round(sum(record["proxy"] for record in valid) / max(1, len(valid)), 6),
                "wall_seconds": round(sum(run["wall_seconds"] for run in selected), 6),
                "context_bytes": sum(run["context_bytes"] for run in selected),
                "known_invalid_audits": sum(run["audit"]["rejects_known_invalid"] for run in selected),
            }
    return result


def run(root: Path, generations: int = 2) -> dict[str, Any]:
    single_runs: list[dict[str, Any]] = []
    multi_runs: list[dict[str, Any]] = []
    scheduler = SearchScheduler()
    for generation in range(generations):
        for relative in TASKS:
            task = load(root / relative)
            store, refs = context_store(root)
            single_runs.append(run_single(task, store, refs, generation))
            multi_runs.append(run_multi(task, store, refs, generation, scheduler))
    runs = single_runs + multi_runs
    return {
        "schema": 1,
        "scope": "chip-design pre-P&R admission and context/search orchestration",
        "tasks": list(TASKS),
        "generations": generations,
        "openroad_runs": 0,
        "physical_ppa_claim": False,
        "summary": summarize(runs),
        "generation_summary": summarize_generations(runs),
        "rsi": {
            "single_policy": "one context, serial proposals, independent critic call",
            "multi_policy": "role-isolated contexts, parallel proposals, independent critic call",
            "multi_policy_update": "generation 1 selects a role with the best measured structural proxy and changes that role's proposal seed",
            "scheduler_state": scheduler.snapshot(),
        },
        "runs": runs,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--generations", type=int, default=2)
    parser.add_argument("--output", type=Path, default=Path("evidence/multi_agent_rsi_replay.json"))
    args = parser.parse_args()
    root = Path(__file__).resolve().parent
    report = run(root, max(1, args.generations))
    target = args.output if args.output.is_absolute() else root / args.output
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(report["summary"], indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
