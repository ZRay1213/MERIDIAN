"""Blind BlackParrot 2-core search benchmark.

This adapter keeps the BlackParrot-specific contract explicit while remaining
portable when the full Verilator/Linux toolchain is unavailable. Candidates
are configurations of a two-core coherent tile. The evaluator is a
deterministic protocol/cache proxy, so the report compares search
orchestration and admission logic without claiming physical PPA.

All three methods receive the same train contracts, candidate budget and seed.
Holdout contracts are evaluated only after proposals are frozen. No method
reads another method's result.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import random
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable


ROOT = Path(__file__).resolve().parent
SEED = 260217
CORES = 2

TRAIN_TASKS: tuple[dict[str, Any], ...] = (
    {"id": "bp_coherence_store_buffer", "kind": "coherence", "memory_ops": 180, "compute_ops": 64, "sharing": 0.90, "locality": 0.20, "burst": 8, "holdout": False},
    {"id": "bp_matmul_tile_8", "kind": "matmul", "memory_ops": 160, "compute_ops": 512, "sharing": 0.25, "locality": 0.86, "burst": 16, "holdout": False},
    {"id": "bp_fir_stream_64", "kind": "fir", "memory_ops": 144, "compute_ops": 256, "sharing": 0.15, "locality": 0.78, "burst": 8, "holdout": False},
)

HOLDOUT_TASKS: tuple[dict[str, Any], ...] = (
    {"id": "bp_false_share_stride", "kind": "coherence", "memory_ops": 300, "compute_ops": 96, "sharing": 0.98, "locality": 0.08, "burst": 32, "holdout": True},
    {"id": "bp_matmul_tile_13", "kind": "matmul", "memory_ops": 280, "compute_ops": 1024, "sharing": 0.32, "locality": 0.91, "burst": 32, "holdout": True},
    {"id": "bp_fir_stride_miss", "kind": "fir", "memory_ops": 244, "compute_ops": 384, "sharing": 0.22, "locality": 0.34, "burst": 16, "holdout": True},
)


@dataclass(frozen=True)
class Config:
    l1_kb: int = 4
    assoc: int = 2
    line_bytes: int = 64
    mshrs: int = 4
    queue_depth: int = 4
    arbiter: int = 0
    prefetch: int = 0
    bank_count: int = 2

    def as_dict(self) -> dict[str, int]:
        return {"cores": CORES, "l1_kb": self.l1_kb, "assoc": self.assoc, "line_bytes": self.line_bytes, "mshrs": self.mshrs, "queue_depth": self.queue_depth, "arbiter": self.arbiter, "prefetch": self.prefetch, "bank_count": self.bank_count}


BASELINE = Config()


def sha256(value: Any) -> str:
    payload = json.dumps(value, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(payload).hexdigest()


def validate_config(config: Config) -> tuple[bool, list[str]]:
    errors: list[str] = []
    if config.line_bytes not in (16, 32, 64, 128):
        errors.append("line_bytes must be supported")
    if config.assoc not in (1, 2, 4, 8):
        errors.append("assoc must be supported")
    if config.l1_kb not in (2, 4, 8, 16, 32):
        errors.append("l1_kb must be supported")
    if config.mshrs < 1 or config.queue_depth < 2:
        errors.append("MSHR and queue must be non-empty")
    if config.bank_count not in (1, 2, 4):
        errors.append("bank_count must be supported")
    if config.prefetch and config.line_bytes < 32:
        errors.append("prefetch requires a 32-byte line")
    if config.arbiter == 2 and config.queue_depth < 4:
        errors.append("fair arbiter requires a four-entry queue")
    return not errors, errors


def evaluate(config: Config, task: dict[str, Any]) -> dict[str, Any]:
    """Evaluate a configuration with a deterministic coherence/cache proxy."""
    valid, errors = validate_config(config)
    if not valid:
        return {"raw-valid": False, "compiler-repaired": False, "formal-valid": False, "gate-valid": False, "ppa-win": False, "formal": {"status": "rejected", "errors": errors}, "config": config.as_dict()}

    cache_help = 1.0 + 0.035 * math.log2(config.l1_kb / 2)
    assoc_help = 1.0 + 0.025 * math.log2(config.assoc)
    line_help = 1.0 + 0.035 * min(config.line_bytes / 64.0, 2.0) * task["locality"]
    prefetch_help = 1.0 + (0.06 if config.prefetch and task["locality"] > 0.55 else 0.0)
    miss_factor = max(0.52, 1.0 / (cache_help * assoc_help * line_help * prefetch_help))
    sharing = float(task["sharing"])
    line_penalty = 1.0 + sharing * max(0.0, config.line_bytes / 64.0 - 0.5) * 0.24
    queue_gain = 1.0 + 0.025 * math.log2(max(1, config.queue_depth / 2))
    mshr_gain = 1.0 + 0.028 * math.log2(max(1, config.mshrs))
    arbitration = {0: 1.0, 1: 0.93, 2: 0.89}.get(config.arbiter, 1.0)
    coherence_factor = max(0.55, line_penalty / (queue_gain * mshr_gain * arbitration))
    bank_gain = 1.0 + 0.018 * math.log2(config.bank_count)
    memory_cycles = task["memory_ops"] * miss_factor * coherence_factor / bank_gain
    compute_cycles = task["compute_ops"] / (1.0 + 0.04 * (config.assoc - 1))
    burst_penalty = max(0.0, task["burst"] / config.queue_depth - 1.0) * 3.5
    cycles = 48.0 + memory_cycles + compute_cycles + burst_penalty
    area = 7200.0 + 2.0 * config.l1_kb * 54.0 + config.assoc * 190.0 + config.mshrs * 150.0 + config.queue_depth * 80.0 + config.bank_count * 120.0 + (260.0 if config.prefetch else 0.0) + (130.0 if config.arbiter == 1 else 260.0 if config.arbiter == 2 else 0.0)
    period_ps = 870.0 + 8.0 * config.assoc + 5.0 * config.mshrs + 3.0 * config.queue_depth + (16.0 if config.prefetch else 0.0)
    energy = cycles * (0.38 + area / 26000.0) * (1.0 + 0.025 * sharing)
    protocol_slack = max(0.0, config.queue_depth + config.mshrs - task["burst"] / 8.0)
    coherent = config.arbiter > 0 or sharing < 0.5
    formal_status = "proved" if coherent and protocol_slack >= 0 else "counterexample"
    rtl_valid = formal_status == "proved"
    fingerprint = sha256({"config": config.as_dict(), "task_kind": task["kind"]})[:20]
    return {
        "raw-valid": True,
        "compiler-repaired": False,
        "formal-valid": formal_status == "proved",
        "rtl-valid": formal_status == "proved",
        "gate-valid": False,
        "ppa-win": False,
        "formal": {"status": formal_status, "protocol": "MESI-like two-core BedRock contract", "coherence_obligation": coherent, "protocol_slack": round(protocol_slack, 4)},
        "config": config.as_dict(),
        "metrics": {"area": round(area, 4), "cycles": round(cycles, 4), "energy": round(energy, 6), "period_ps": round(period_ps, 4), "fingerprint": fingerprint},
    }


def ppa_cost(record: dict[str, Any], baseline: dict[str, Any]) -> float | None:
    if not record.get("formal-valid") or "metrics" not in record:
        return None
    values = [float(record["metrics"][key]) / float(baseline["metrics"][key]) for key in ("area", "energy", "period_ps")]
    return round(math.prod(values) ** (1.0 / 3.0), 8)


def random_config(rng: random.Random) -> Config:
    return Config(l1_kb=rng.choice((2, 4, 8, 16)), assoc=rng.choice((1, 2, 4, 8)), line_bytes=rng.choice((16, 32, 64, 128)), mshrs=rng.choice((1, 2, 4, 8)), queue_depth=rng.choice((2, 4, 8, 16)), arbiter=rng.choice((0, 1, 2)), prefetch=rng.choice((0, 1)), bank_count=rng.choice((1, 2, 4)))


def proposals_single(task: dict[str, Any]) -> list[tuple[str, Config]]:
    if task["kind"] == "coherence":
        return [("protocol_fair", Config(l1_kb=4, assoc=2, line_bytes=32, mshrs=8, queue_depth=8, arbiter=2, bank_count=2)), ("protocol_compact", Config(l1_kb=4, assoc=2, line_bytes=32, mshrs=4, queue_depth=4, arbiter=1, bank_count=2)), ("cache_pressure", Config(l1_kb=8, assoc=4, line_bytes=32, mshrs=8, queue_depth=8, arbiter=1, bank_count=4))]
    if task["kind"] == "matmul":
        return [("compute_cache", Config(l1_kb=16, assoc=4, line_bytes=64, mshrs=8, queue_depth=8, arbiter=1, prefetch=1, bank_count=4)), ("balanced", Config(l1_kb=8, assoc=2, line_bytes=64, mshrs=4, queue_depth=8, arbiter=1, prefetch=1, bank_count=2)), ("small_line", Config(l1_kb=8, assoc=4, line_bytes=32, mshrs=8, queue_depth=8, arbiter=1, bank_count=4))]
    return [("stream_prefetch", Config(l1_kb=8, assoc=2, line_bytes=64, mshrs=8, queue_depth=8, arbiter=1, prefetch=1, bank_count=4)), ("stream_small", Config(l1_kb=4, assoc=2, line_bytes=32, mshrs=4, queue_depth=4, arbiter=1, bank_count=2)), ("stream_banked", Config(l1_kb=8, assoc=4, line_bytes=64, mshrs=8, queue_depth=8, arbiter=1, prefetch=1, bank_count=4))]


def proposals_multi(task: dict[str, Any]) -> list[tuple[str, Config]]:
    algorithm = Config(l1_kb=8, assoc=2, line_bytes=64, mshrs=4, queue_depth=8, arbiter=1, prefetch=1, bank_count=2)
    protocol = Config(l1_kb=4, assoc=2, line_bytes=32, mshrs=8, queue_depth=8, arbiter=2, bank_count=2)
    backend = Config(l1_kb=8, assoc=4, line_bytes=32, mshrs=8, queue_depth=8, arbiter=1, bank_count=4)
    if task["kind"] == "coherence":
        algorithm = Config(l1_kb=4, assoc=2, line_bytes=32, mshrs=4, queue_depth=8, arbiter=1, bank_count=2)
    elif task["kind"] == "matmul":
        protocol = Config(l1_kb=8, assoc=2, line_bytes=64, mshrs=4, queue_depth=8, arbiter=1, prefetch=1, bank_count=2)
    else:
        algorithm = Config(l1_kb=8, assoc=2, line_bytes=64, mshrs=8, queue_depth=8, arbiter=1, prefetch=1, bank_count=4)
    return [("algorithm", algorithm), ("protocol", protocol), ("backend", backend)]


def proposals_random(seed: int, budget: int) -> list[tuple[str, Config]]:
    rng = random.Random(seed)
    return [(f"random_{index}", random_config(rng)) for index in range(budget)]


def config_from_dict(values: dict[str, Any]) -> Config:
    keys = set(Config.__dataclass_fields__)
    return Config(**{key: int(values[key]) for key in keys if key in values})


def run_method(name: str, tasks: Iterable[dict[str, Any]], seed: int, budget: int) -> dict[str, Any]:
    records: list[dict[str, Any]] = []
    task_summaries: dict[str, Any] = {}
    for index, task in enumerate(tasks):
        base = evaluate(BASELINE, task)
        if name == "single-agent":
            proposals = proposals_single(task)[:budget]
        elif name == "multi-agent":
            proposals = proposals_multi(task)[:budget]
        elif name == "random-search":
            proposals = proposals_random(seed + index * 101, budget)
        else:
            raise ValueError(f"unknown method {name}")
        evaluated: list[dict[str, Any]] = []
        for label, config in proposals:
            candidate = evaluate(config, task)
            candidate.update({"task": task["id"], "task_kind": task["kind"], "method": name, "candidate": label, "seed": seed + index})
            candidate["ppa_proxy"] = ppa_cost(candidate, base)
            evaluated.append(candidate)
            records.append(candidate)
        valid = [item for item in evaluated if item.get("ppa_proxy") is not None]
        best = min(valid, key=lambda item: item["ppa_proxy"]) if valid else None
        task_summaries[task["id"]] = {"baseline": base, "candidates": [item["candidate"] for item in evaluated], "raw_valid": sum(bool(item.get("raw-valid")) for item in evaluated), "formal_valid": sum(bool(item.get("formal-valid")) for item in evaluated), "best_candidate": best["candidate"] if best else None, "best_ppa_proxy": best["ppa_proxy"] if best else None}
    return {"method": name, "records": records, "tasks": task_summaries}


def evaluate_holdout(method_report: dict[str, Any], tasks: Iterable[dict[str, Any]], seed: int, budget: int) -> dict[str, Any]:
    """Evaluate frozen train-derived proposals after training has finished."""
    del seed
    by_kind: dict[str, list[dict[str, Any]]] = {"coherence": [], "matmul": [], "fir": []}
    for record in method_report["records"]:
        # Invalid candidates still consume a blind-search slot.  Keeping them
        # in the frozen set makes the random arm use the same budget as the
        # two guided arms on the holdout split.
        by_kind.setdefault(record["task_kind"], []).append(record)
    frozen: dict[str, list[Config]] = {}
    for kind, records in by_kind.items():
        ordered = sorted(records, key=lambda item: (not item.get("formal-valid"), item.get("ppa_proxy") is None, item.get("ppa_proxy") or 999.0, item["candidate"]))
        configs: list[Config] = []
        for record in ordered:
            config = config_from_dict(record["config"])
            configs.append(config)
            if len(configs) >= budget:
                break
        frozen[kind] = configs
    evaluated: dict[str, Any] = {}
    for task in tasks:
        base = evaluate(BASELINE, task)
        name = method_report["method"]
        proposals = [(f"frozen_{index}", config) for index, config in enumerate(frozen.get(task["kind"], []))]
        candidates = []
        for label, config in proposals:
            item = evaluate(config, task)
            item.update({"task": task["id"], "task_kind": task["kind"], "method": name, "candidate": label})
            item["ppa_proxy"] = ppa_cost(item, base)
            candidates.append(item)
        valid = [item for item in candidates if item.get("ppa_proxy") is not None]
        best = min(valid, key=lambda item: item["ppa_proxy"]) if valid else None
        evaluated[task["id"]] = {"baseline_ppa_proxy": 1.0, "candidate_count": len(candidates), "raw_valid": sum(bool(item.get("raw-valid")) for item in candidates), "formal_valid": sum(bool(item.get("formal-valid")) for item in candidates), "best_candidate": best["candidate"] if best else None, "best_ppa_proxy": best["ppa_proxy"] if best else None, "candidates": candidates, "frozen_from_train_only": True}
    return evaluated


def run(root: Path | None = None, generations: int = 1, seed: int = SEED, budget: int = 3) -> dict[str, Any]:
    del root, generations
    budget = max(1, int(budget))
    methods = {}
    for name in ("single-agent", "multi-agent", "random-search"):
        report = run_method(name, TRAIN_TASKS, seed, budget)
        report["holdout"] = evaluate_holdout(report, HOLDOUT_TASKS, seed, budget)
        methods[name] = report
    summary: dict[str, Any] = {}
    for name, report in methods.items():
        train_records = report["records"]
        holdout = list(report["holdout"].values())
        summary[name] = {"train_candidates": len(train_records), "train_raw_valid": sum(bool(item.get("raw-valid")) for item in train_records), "train_formal_valid": sum(bool(item.get("formal-valid")) for item in train_records), "holdout_tasks": len(holdout), "holdout_formal_valid": sum(item["formal_valid"] for item in holdout), "holdout_candidate_count": sum(item["candidate_count"] for item in holdout), "holdout_mean_best_ppa_proxy": round(sum(item["best_ppa_proxy"] for item in holdout if item["best_ppa_proxy"] is not None) / max(1, sum(item["best_ppa_proxy"] is not None for item in holdout)), 8), "holdout_wins": sum(1 for item in holdout if item["best_ppa_proxy"] is not None and item["best_ppa_proxy"] < 1.0)}
    return {"schema": 1, "project": "BlackParrot", "target": "2-core coherent tile adapter", "scope": "portable protocol/cache proxy before full Verilator/Linux/OpenROAD", "blind": True, "seed": seed, "cores": CORES, "budget": {"train_tasks": len(TRAIN_TASKS), "candidates_per_task": budget, "holdout_tasks": len(HOLDOUT_TASKS)}, "openroad_runs": 0, "physical_ppa_claim": False, "formal_claim": "deterministic adapter-level coherence invariant, not full BlackParrot RTL proof", "train_tasks": [task["id"] for task in TRAIN_TASKS], "holdout_tasks": [task["id"] for task in HOLDOUT_TASKS], "summary": summary, "methods": methods, "blind_eval": {"holdout_hidden_from_proposers": True, "proposal_source": "train_records_only", "methods_read_other_results": False}}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--seed", type=int, default=SEED)
    parser.add_argument("--budget", type=int, default=3)
    parser.add_argument("--generations", type=int, default=1)
    parser.add_argument("--output", type=Path, default=ROOT / "evidence/blackparrot_2core_blind.json")
    args = parser.parse_args()
    report = run(ROOT, generations=args.generations, seed=args.seed, budget=args.budget)
    target = args.output if args.output.is_absolute() else ROOT / args.output
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    for name, summary in report["summary"].items():
        print(name, json.dumps(summary, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
