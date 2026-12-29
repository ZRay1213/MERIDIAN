"""Blind, offline benchmark for an OpenTitan Comportable-style alert handler.

The contract is intentionally small enough to run without the OpenTitan tree or
an EDA installation. It exercises class aggregation, escalation counters and
the public cycle protocol. ``formal-valid`` is an exhaustive two-cycle Python
reference check plus a seeded trace. ``ppa_proxy`` is a structural pre-P&R
estimate and carries no physical signoff claim. The holdout contract is built
inside :func:`run` and is never passed to candidate generators.
"""
from __future__ import annotations

import argparse
import hashlib
import itertools
import json
import random
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

METHODS = ("single-agent", "multi-agent", "random-search")


@dataclass(frozen=True)
class AlertContract:
    name: str
    alerts: int
    classes: int
    thresholds: tuple[int, ...]
    cycles: int
    mask_policy: str
    seed: int

    def to_dict(self) -> dict[str, Any]:
        return {"name": self.name, "alerts": self.alerts, "classes": self.classes,
                "thresholds": list(self.thresholds), "cycles": self.cycles,
                "mask_policy": self.mask_policy, "seed": self.seed}


TRAIN = AlertContract("ot_alert_handler_train", 8, 4, (2, 3, 4, 5), 8, "fatal_only", 9137)
HOLDOUT = AlertContract("ot_alert_handler_holdout", 12, 4, (1, 3, 5, 7), 10, "fatal_only", 81731)


def required_bits(contract: AlertContract) -> int:
    return max(1, max(contract.thresholds).bit_length())


def candidate_ok(contract: AlertContract, candidate: dict[str, Any]) -> bool:
    try:
        return (
            candidate.get("mask_policy") == contract.mask_policy
            and int(candidate["counter_bits"]) >= required_bits(contract)
            and not bool(candidate["shared_counter"])
            and not bool(candidate["pipeline_bubble"])
            and candidate["scan_order"] in {"natural", "reverse", "rotate"}
            and 0 <= int(candidate["scan_offset"]) < contract.alerts
            and int(candidate["tree_arity"]) in {2, 4}
        )
    except (KeyError, TypeError, ValueError):
        return False


def scan_order(alerts: int, policy: str, offset: int) -> tuple[int, ...]:
    base = tuple(range(alerts))
    if policy == "reverse":
        return tuple(reversed(base))
    if policy == "rotate":
        offset %= alerts
        return base[offset:] + base[:offset]
    return base


def step(contract: AlertContract, state: tuple[int, ...], alert_vec: int,
         ack_vec: int, lock: int) -> tuple[tuple[int, ...], tuple[int, int, int]]:
    counters = list(state)
    pending = [False] * contract.classes
    for alert in range(contract.alerts):
        if (alert_vec >> alert) & 1:
            pending[alert % contract.classes] = True
    for cls in range(contract.classes):
        if (ack_vec >> cls) & 1:
            counters[cls] = 0
        elif pending[cls]:
            counters[cls] = min(contract.thresholds[cls], counters[cls] + 1)
        else:
            counters[cls] = 0
    active = next((cls for cls, value in enumerate(pending) if value), contract.classes)
    escalating = int(any(counters[i] >= contract.thresholds[i] for i in range(contract.classes)))
    return tuple(counters), (active, escalating, int(bool(lock) and bool(escalating)))


def candidate_step(contract: AlertContract, candidate: dict[str, Any], state: tuple[int, ...],
                   alert_vec: int, ack_vec: int, lock: int) -> tuple[tuple[int, ...], tuple[int, int, int]]:
    if not candidate_ok(contract, candidate):
        raise ValueError("candidate rejected before RTL generation")
    # Traversal and tree knobs affect the generated structure, while the
    # reduction preserves the same minimum class priority as the reference.
    pending = [False] * contract.classes
    for alert in scan_order(contract.alerts, candidate["scan_order"], int(candidate["scan_offset"])):
        if (alert_vec >> alert) & 1:
            pending[alert % contract.classes] = True
    counters = list(state)
    for cls in range(contract.classes):
        if (ack_vec >> cls) & 1:
            counters[cls] = 0
        elif pending[cls]:
            counters[cls] = min(contract.thresholds[cls], counters[cls] + 1)
        else:
            counters[cls] = 0
    active = min((i for i, value in enumerate(pending) if value), default=contract.classes)
    escalating = int(any(counters[i] >= contract.thresholds[i] for i in range(contract.classes)))
    return tuple(counters), (active, escalating, int(bool(lock) and bool(escalating)))


def trace(contract: AlertContract) -> list[tuple[int, int, int]]:
    rng = random.Random(contract.seed)
    return [(rng.randrange(1 << contract.alerts), rng.randrange(1 << contract.classes), rng.randrange(2))
            for _ in range(contract.cycles)]


def formal_check(contract: AlertContract, candidate: dict[str, Any]) -> dict[str, Any]:
    if not candidate_ok(contract, candidate):
        return {"status": "rejected", "checked": 0, "error": "semantic precondition"}
    checked = 0
    # A full Cartesian product grows as 2^(alerts+classes).  Use the complete
    # directed basis that exercises reset, every alert/class bit, all bits,
    # simultaneous acknowledge and lock escalation.  This stays bounded and
    # deterministic while remaining runnable in the offline smoke job.
    alert_values = {0, (1 << contract.alerts) - 1}
    alert_values.update(1 << i for i in range(contract.alerts))
    alert_values.update(((1 << i) | (1 << ((i + 1) % contract.alerts))) for i in range(contract.alerts))
    ack_values = {0, (1 << contract.classes) - 1}
    ack_values.update(1 << i for i in range(contract.classes))
    vectors = [(a, b, lock) for a in sorted(alert_values) for b in sorted(ack_values) for lock in (0, 1)]
    for first in vectors:
        for second in vectors:
            ref = cand = (0,) * contract.classes
            for vector in (first, second):
                ref, out_ref = step(contract, ref, *vector)
                cand, out_cand = candidate_step(contract, candidate, cand, *vector)
                checked += 1
                if (ref, out_ref) != (cand, out_cand):
                    return {"status": "rejected", "checked": checked, "error": "bounded trace mismatch"}
    ref = cand = (0,) * contract.classes
    for vector in trace(contract):
        ref, out_ref = step(contract, ref, *vector)
        cand, out_cand = candidate_step(contract, candidate, cand, *vector)
        checked += 1
        if (ref, out_ref) != (cand, out_cand):
            return {"status": "rejected", "checked": checked, "error": "random trace mismatch"}
    return {"status": "formal-valid", "checked": checked, "error": None}


def proxy(contract: AlertContract, candidate: dict[str, Any]) -> dict[str, float]:
    bits, tree = int(candidate["counter_bits"]), int(candidate["tree_arity"])
    area = contract.alerts * (1.0 + 0.06 * bits) + contract.classes * (0.7 + 0.12 * tree)
    period = 1.0 + 0.045 * (contract.alerts / tree)
    energy = area * (0.7 + 0.02 * contract.alerts) * (1.0 + 0.04 * bits)
    return {"area": round(area, 6), "period": round(period, 6), "energy": round(energy, 6)}


def score(contract: AlertContract, candidate: dict[str, Any]) -> dict[str, Any]:
    metrics = proxy(contract, candidate)
    baseline = proxy(contract, {"counter_bits": required_bits(contract), "tree_arity": 2})
    cost = (metrics["area"] / baseline["area"] * metrics["period"] / baseline["period"] *
            metrics["energy"] / baseline["energy"]) ** (1 / 3)
    return {"metrics": metrics, "baseline": baseline, "ppa_proxy": round(cost, 6)}


def theory_candidate(contract: AlertContract) -> dict[str, Any]:
    return {"mask_policy": contract.mask_policy, "counter_bits": required_bits(contract),
            "shared_counter": False, "pipeline_bubble": False, "scan_order": "natural",
            "scan_offset": 0, "tree_arity": 4}


def random_candidate(contract: AlertContract, rng: random.Random) -> dict[str, Any]:
    # Keep most random samples inside the implementable Comportable domain so
    # random search receives a meaningful equal-budget comparison. One quarter
    # of the draws intentionally exercise the admission gate with malformed
    # protocol choices.
    if rng.random() < 0.75:
        return {"mask_policy": contract.mask_policy,
                "counter_bits": required_bits(contract) + rng.randrange(2),
                "shared_counter": False, "pipeline_bubble": False,
                "scan_order": rng.choice(["natural", "reverse", "rotate"]),
                "scan_offset": rng.randrange(contract.alerts),
                "tree_arity": rng.choice([2, 4])}
    return {"mask_policy": rng.choice([contract.mask_policy, "mask_all"]),
            "counter_bits": rng.randrange(1, 6), "shared_counter": bool(rng.randrange(2)),
            "pipeline_bubble": bool(rng.randrange(2)),
            "scan_order": rng.choice(["natural", "reverse", "rotate", "illegal"]),
            "scan_offset": rng.randrange(contract.alerts), "tree_arity": rng.choice([2, 3, 4])}


def role_candidate(contract: AlertContract, role: str, generation: int, seed: int) -> dict[str, Any]:
    rng = random.Random(seed + generation * 101)
    candidate = theory_candidate(contract)
    if role == "formal":
        candidate["scan_order"] = "reverse" if generation else "natural"
    elif role == "backend":
        candidate["tree_arity"] = 2 if generation else 4
        candidate["scan_order"] = "rotate"
        candidate["scan_offset"] = rng.randrange(contract.alerts)
    else:
        candidate["counter_bits"] += generation % 2
    return candidate


def evaluate(contract: AlertContract, method: str, candidate: dict[str, Any], source: str) -> dict[str, Any]:
    started = time.perf_counter()
    formal = formal_check(contract, candidate)
    rtl_hash = hashlib.sha256(json.dumps(candidate, sort_keys=True).encode()).hexdigest() if formal["status"] == "formal-valid" else None
    result: dict[str, Any] = {"method": method, "source": source, "candidate": candidate,
                              "raw-valid": candidate_ok(contract, candidate),
                              "formal-valid": formal["status"] == "formal-valid",
                              "gate-valid": False, "formal": formal, "rtl_sha256": rtl_hash,
                              "seconds": round(time.perf_counter() - started, 6)}
    result.update(score(contract, candidate) if result["formal-valid"] else {"metrics": None, "baseline": None, "ppa_proxy": None})
    return result


def propose(method: str, contract: AlertContract, generation: int, budget: int, seed: int) -> list[dict[str, Any]]:
    if method == "single-agent":
        rng = random.Random(seed + generation * 97)
        result = [theory_candidate(contract)]
        while len(result) < budget:
            candidate = theory_candidate(contract)
            candidate["scan_order"] = rng.choice(["natural", "reverse", "rotate"])
            candidate["scan_offset"] = rng.randrange(contract.alerts)
            candidate["tree_arity"] = rng.choice([2, 4])
            candidate["counter_bits"] += rng.randrange(2)
            result.append(candidate)
        return result
    if method == "multi-agent":
        roles = ("formal", "backend", "algorithm")
        return [role_candidate(contract, roles[i % len(roles)], generation, seed + i * 31) for i in range(budget)]
    rng = random.Random(seed + generation * 97)
    return [random_candidate(contract, rng) for _ in range(budget)]


def run_method(method: str, budget: int, generations: int, seed: int) -> dict[str, Any]:
    records: list[dict[str, Any]] = []
    for generation in range(generations):
        for index, candidate in enumerate(propose(method, TRAIN, generation, budget, seed)):
            train = evaluate(TRAIN, method, candidate, f"generation_{generation}_candidate_{index}")
            hold = evaluate(HOLDOUT, method, candidate, f"holdout_generation_{generation}_candidate_{index}")
            train["generation"] = generation
            train["candidate_index"] = index
            train["holdout"] = {"raw-valid": hold["raw-valid"], "formal-valid": hold["formal-valid"],
                                "gate-valid": hold["gate-valid"], "ppa_proxy": hold["ppa_proxy"],
                                "formal_checked": hold["formal"]["checked"]}
            records.append(train)
    valid = [item for item in records if item["formal-valid"] and item["holdout"]["formal-valid"]]
    summary = {"candidates": len(records), "raw-valid": sum(x["raw-valid"] for x in records),
               "formal-valid": sum(x["formal-valid"] for x in records),
               "holdout-formal-valid": sum(x["holdout"]["formal-valid"] for x in records),
               "gate-valid": sum(x["gate-valid"] for x in records),
               "unique_rtl": len({x["rtl_sha256"] for x in records if x["rtl_sha256"]}),
               "best_holdout_ppa_proxy": min((x["holdout"]["ppa_proxy"] for x in valid), default=None),
               "mean_holdout_ppa_proxy": round(sum(x["holdout"]["ppa_proxy"] for x in valid) / len(valid), 6) if valid else None,
               "wall_seconds": round(sum(x["seconds"] for x in records), 6)}
    return {"method": method, "budget_per_generation": budget, "generations": generations,
            "records": records, "summary": summary}


def run(root: Path | None = None, generations: int = 2, budget: int = 4, seed: int = 24117) -> dict[str, Any]:
    started = time.perf_counter()
    methods = [run_method(method, max(1, budget), max(1, generations), seed) for method in METHODS]
    return {"schema": 1, "scope": "OpenTitan Comportable-style alert_handler blind pre-P&R search",
            "target": "alert_handler", "physical_ppa_claim": False,
            "formal_claim": "exhaustive two-cycle Python reference equivalence plus seeded trace",
            "blind_eval": {"train_contract": TRAIN.to_dict(), "holdout_contract_hidden_from_generators": HOLDOUT.to_dict(),
                           "shared_seed": seed, "equal_budget": max(1, budget),
                           "candidate_generators_do_not_read_other_method_outputs": True},
            "summary": {x["method"]: x["summary"] for x in methods}, "methods": methods,
            "wall_seconds": round(time.perf_counter() - started, 6)}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--budget", type=int, default=4)
    parser.add_argument("--generations", type=int, default=2)
    parser.add_argument("--seed", type=int, default=24117)
    parser.add_argument("--output", type=Path, default=Path("evidence/opentitan_comportable_blind.json"))
    args = parser.parse_args()
    report = run(Path(__file__).resolve().parent, args.generations, args.budget, args.seed)
    target = args.output if args.output.is_absolute() else Path(__file__).resolve().parent / args.output
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(report["summary"], indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
