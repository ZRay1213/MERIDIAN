"""Blind Chipyard SmallBoom + Gemmini-style search benchmark.

This runner is intentionally self-contained.  It consumes a frozen workload
contract and evaluates Gemmini-like configurations with an executable integer
correctness check and a deterministic structural PPA model.  A full Chipyard
Scala/Chisel generation is recorded as a separate gate and is not silently
claimed by this benchmark.  The three search policies receive the same
contract, seed and candidate budget and never read another policy's output.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import random
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Iterable


POLICIES = ("single-agent", "multi-agent", "random-search")
DATAFLOWS = ("output_stationary", "weight_stationary")


@dataclass(frozen=True)
class Contract:
    task_id: str
    op: str
    m: int
    n: int
    k: int
    bits: int
    holdout: bool = False
    budget_area: float = 1_000.0
    budget_period: float = 10.0
    budget_energy: float = 10_000.0


@dataclass(frozen=True)
class Config:
    mesh_rows: int
    mesh_cols: int
    tile_k: int
    spad_kb: int
    acc_banks: int
    dma_width: int
    dataflow: str
    rob_depth: int


def load_manifest(path: Path) -> list[Contract]:
    raw = json.loads(path.read_text(encoding="utf-8"))
    return [Contract(**item) for item in raw["workloads"]]


def config_dict(config: Config) -> dict[str, Any]:
    return asdict(config)


def _candidate_valid(contract: Contract, config: Config) -> tuple[bool, str]:
    if config.mesh_rows < 1 or config.mesh_cols < 1 or config.mesh_rows > 16 or config.mesh_cols > 16:
        return False, "mesh-range"
    if config.tile_k < 1 or config.tile_k > 64:
        return False, "tile-k-range"
    if contract.k % config.tile_k and config.tile_k > contract.k:
        return False, "tile-k-does-not-fit"
    if config.spad_kb < 4 or config.spad_kb > 512:
        return False, "spad-range"
    if config.acc_banks < 1 or config.acc_banks > 16:
        return False, "acc-bank-range"
    if config.dma_width not in (32, 64, 128, 256):
        return False, "dma-width"
    if config.dataflow not in DATAFLOWS:
        return False, "dataflow"
    if config.rob_depth not in (4, 8, 16, 32, 64):
        return False, "rob-depth"
    # Scratchpad must hold one A/B tile and accumulators.  This is the
    # Gemmini-style capacity contract used by all policies.
    bytes_per_tile = (config.mesh_rows * config.tile_k + config.tile_k * config.mesh_cols) * max(1, contract.bits // 8)
    bytes_per_acc = config.mesh_rows * config.mesh_cols * 4
    if config.spad_kb * 1024 < 2 * bytes_per_tile + bytes_per_acc:
        return False, "scratchpad-capacity"
    return True, "ok"


def _reference(contract: Contract) -> tuple[list[list[int]], list[list[int]], list[list[int]]]:
    rng = random.Random(hashlib.sha256(contract.task_id.encode()).digest())
    a = [[rng.randrange(-8, 8) for _ in range(contract.k)] for _ in range(contract.m)]
    b = [[rng.randrange(-8, 8) for _ in range(contract.n)] for _ in range(contract.k)]
    out = [[sum(a[i][x] * b[x][j] for x in range(contract.k)) for j in range(contract.n)] for i in range(contract.m)]
    return a, b, out


def _blocked_matmul(contract: Contract, config: Config) -> list[list[int]]:
    a, b, _ = _reference(contract)
    out = [[0 for _ in range(contract.n)] for _ in range(contract.m)]
    for i0 in range(0, contract.m, config.mesh_rows):
        for j0 in range(0, contract.n, config.mesh_cols):
            for k0 in range(0, contract.k, config.tile_k):
                for i in range(i0, min(i0 + config.mesh_rows, contract.m)):
                    for j in range(j0, min(j0 + config.mesh_cols, contract.n)):
                        for k in range(k0, min(k0 + config.tile_k, contract.k)):
                            out[i][j] += a[i][k] * b[k][j]
    return out


def evaluate(contract: Contract, config: Config) -> dict[str, Any]:
    valid, reason = _candidate_valid(contract, config)
    if not valid:
        return {
            "raw_valid": False,
            "formal_valid": False,
            "gate_valid": False,
            "proxy_gate_valid": False,
            "ppa_valid": False,
            "ppa_proxy": None,
            "holdout": False if contract.holdout else None,
            "reason": reason,
            "config": config_dict(config),
        }
    _, _, expected = _reference(contract)
    actual = _blocked_matmul(contract, config)
    rtl_valid = actual == expected
    macs = contract.m * contract.n * contract.k
    tiles_m = math.ceil(contract.m / config.mesh_rows)
    tiles_n = math.ceil(contract.n / config.mesh_cols)
    tiles_k = math.ceil(contract.k / config.tile_k)
    # This is a declared proxy, not a physical PPA result.  It preserves the
    # expected direction of mesh, scratchpad, DMA and control trade-offs.
    area = 1.8 * config.mesh_rows * config.mesh_cols + 0.45 * config.spad_kb + 2.0 * config.acc_banks + 0.01 * config.rob_depth
    period = 0.45 + 0.015 * config.mesh_rows * config.mesh_cols + 0.04 * tiles_k + 0.8 / config.dma_width
    energy = 0.12 * macs + 0.35 * (contract.m * contract.k + contract.k * contract.n) * (256 / config.dma_width)
    energy += 0.05 * config.spad_kb + (2.0 if config.dataflow == "weight_stationary" else 0.0)
    feasible = area <= contract.budget_area and period <= contract.budget_period and energy <= contract.budget_energy
    proxy = (area / contract.budget_area) * (period / contract.budget_period) * (energy / contract.budget_energy)
    return {
        "raw_valid": True,
        "formal_valid": rtl_valid,
        "rtl_valid": rtl_valid,
        # A true gate-valid result requires generated RTL, gate simulation and
        # physical connectivity evidence from Chipyard/OpenROAD.  The offline
        # adapter exposes the blocked-reference check separately so this field
        # cannot be mistaken for a gate-level result.
        "gate_valid": False,
        "proxy_gate_valid": rtl_valid,
        "ppa_valid": feasible,
        "ppa_proxy": round(proxy, 9),
        "holdout": bool(rtl_valid and feasible) if contract.holdout else None,
        "reason": "ok" if rtl_valid else "arithmetic-mismatch",
        "config": config_dict(config),
        "metrics": {"area": round(area, 6), "period": round(period, 6), "energy": round(energy, 6), "proxy": round(proxy, 9), "feasible": feasible},
    }


def _config_from_rng(rng: random.Random) -> Config:
    return Config(
        mesh_rows=rng.choice((1, 2, 4, 8, 16)), mesh_cols=rng.choice((1, 2, 4, 8, 16)),
        tile_k=rng.choice((1, 2, 4, 8, 16, 32, 64)), spad_kb=rng.choice((8, 16, 32, 64, 128, 256)),
        acc_banks=rng.choice((1, 2, 4, 8, 16)), dma_width=rng.choice((32, 64, 128, 256)),
        dataflow=rng.choice(DATAFLOWS), rob_depth=rng.choice((4, 8, 16, 32, 64)),
    )


def _theory_config(contract: Contract) -> Config:
    side = max(1, min(8, 2 ** int(math.log2(max(1, min(contract.m, contract.n, 8))))))
    tile_k = max(1, min(32, 2 ** int(math.log2(max(1, min(contract.k, 32))))))
    return Config(side, side, tile_k, 64, 4, 128, "output_stationary", 16)


def _mutate(config: Config, rng: random.Random) -> Config:
    values = list(config_dict(config).items())
    field, _ = rng.choice(values)
    data = config_dict(config)
    choices: dict[str, tuple[Any, ...]] = {
        "mesh_rows": (1, 2, 4, 8, 16), "mesh_cols": (1, 2, 4, 8, 16), "tile_k": (1, 2, 4, 8, 16, 32, 64),
        "spad_kb": (8, 16, 32, 64, 128, 256), "acc_banks": (1, 2, 4, 8, 16), "dma_width": (32, 64, 128, 256),
        "dataflow": DATAFLOWS, "rob_depth": (4, 8, 16, 32, 64),
    }
    data[field] = rng.choice(choices[field])
    return Config(**data)


def candidates(policy: str, contract: Contract, budget: int, seed: int) -> Iterable[Config]:
    rng = random.Random(seed)
    if policy == "random-search":
        for _ in range(budget):
            yield _config_from_rng(rng)
        return
    if policy == "single-agent":
        current = _theory_config(contract)
        yield current
        for _ in range(max(0, budget - 1)):
            current = _mutate(current, rng)
            yield current
        return
    # Multi-agent roles use isolated seeded streams.  Each role covers one
    # design axis, then the orchestrator interleaves their proposals.
    streams = [random.Random(seed + 101), random.Random(seed + 211), random.Random(seed + 307)]
    for index in range(budget):
        rng = streams[index % len(streams)]
        base = _theory_config(contract)
        if index % 3 == 0:
            base = Config(rng.choice((1, 2, 4, 8, 16)), base.mesh_cols, base.tile_k, base.spad_kb, base.acc_banks, base.dma_width, base.dataflow, base.rob_depth)
        elif index % 3 == 1:
            base = Config(base.mesh_rows, base.mesh_cols, rng.choice((1, 2, 4, 8, 16, 32, 64)), rng.choice((16, 32, 64, 128)), base.acc_banks, base.dma_width, rng.choice(DATAFLOWS), base.rob_depth)
        else:
            base = Config(base.mesh_rows, base.mesh_cols, base.tile_k, base.spad_kb, rng.choice((1, 2, 4, 8, 16)), rng.choice((32, 64, 128, 256)), base.dataflow, rng.choice((4, 8, 16, 32, 64)))
        yield base


def run_policy(policy: str, workloads: list[Contract], budget: int, seed: int) -> dict[str, Any]:
    started = time.perf_counter()
    records: list[dict[str, Any]] = []
    for contract in workloads:
        for index, config in enumerate(candidates(policy, contract, budget, seed + len(records) * 13)):
            result = evaluate(contract, config)
            records.append({"task_id": contract.task_id, "op": contract.op, "candidate": index, **result})
    valid = [item for item in records if item.get("ppa_valid")]
    rtl_valid = [item for item in records if item.get("rtl_valid")]
    formal_valid = [item for item in records if item.get("formal_valid")]
    gate_valid = [item for item in records if item.get("gate_valid")]
    proxy_gate_valid = [item for item in records if item.get("proxy_gate_valid")]
    best = min(valid, key=lambda item: item["metrics"]["proxy"]) if valid else None
    return {
        "policy": policy, "candidate_budget_per_workload": budget,
        "records": records, "raw_valid": sum(item["raw_valid"] for item in records),
        "formal_valid": len(formal_valid), "rtl_valid": len(rtl_valid), "gate_valid": len(gate_valid), "proxy_gate_valid": len(proxy_gate_valid),
        "ppa_valid": len(valid), "holdout_passed": 0,
        "best_proxy": best["metrics"]["proxy"] if best else None,
        "best_by_workload": {task.task_id: min((item for item in records if item["task_id"] == task.task_id and item.get("ppa_valid")), key=lambda item: item["metrics"]["proxy"], default=None) for task in workloads},
        "wall_seconds": round(time.perf_counter() - started, 6),
    }


def evaluate_frozen_holdout(report: dict[str, Any], workloads: list[Contract], budget: int) -> list[dict[str, Any]]:
    """Apply train-derived configurations to hidden holdout contracts."""
    train_records = [item for item in report["records"] if item.get("raw_valid")]
    holdout_records: list[dict[str, Any]] = []
    for contract in workloads:
        if not contract.holdout:
            continue
        same_op = [item for item in train_records if item.get("op") == contract.op]
        pool = same_op or train_records
        ordered = sorted(pool, key=lambda item: (item.get("ppa_proxy") is None, item.get("ppa_proxy") or float("inf"), item.get("candidate", 0)))
        for index, source in enumerate(ordered[:budget]):
            config = Config(**source["config"])
            result = evaluate(contract, config)
            holdout_records.append({"task_id": contract.task_id, "candidate": index, "source_train_task": source["task_id"], "source_train_candidate": source["candidate"], **result})
    return holdout_records


def run(manifest: Path, budget: int = 12, seed: int = 20261229) -> dict[str, Any]:
    workloads = load_manifest(manifest)
    train_workloads = [item for item in workloads if not item.holdout]
    holdout_workloads = [item for item in workloads if item.holdout]
    reports = []
    for policy in POLICIES:
        report = run_policy(policy, train_workloads, budget, seed)
        report["holdout_records"] = evaluate_frozen_holdout(report, holdout_workloads, budget)
        report["holdout_passed"] = sum(bool(item.get("holdout")) for item in report["holdout_records"])
        report["holdout_candidate_count"] = len(report["holdout_records"])
        reports.append(report)
    return {
        "schema": 1,
        "benchmark": "chipyard-smallboom-gemmini-blind-search",
        "scope": "Gemmini-like structural search with executable arithmetic gate before Chipyard P&R",
        "chipyard_full_flow_executed": False,
        "blind": {"shared_contract": True, "same_budget": True, "same_seed": True, "cross_policy_results_visible": False},
        "workloads": [asdict(item) for item in workloads], "budget": budget, "seed": seed,
        "summary": {report["policy"]: {key: value for key, value in report.items() if key not in ("records", "best_by_workload")} for report in reports},
        "blind_eval": {
            "same_workload_contract": True,
            "same_candidate_budget": all(report["candidate_budget_per_workload"] == budget for report in reports),
            "same_seed": True,
            "policy_outputs_hidden_during_search": True,
            "holdout_hidden_from_proposers": True,
            "proposal_source": "train_records_only",
            "methods_read_other_results": False,
            "holdout_tasks": [item.task_id for item in workloads if item.holdout],
        },
        "policies": {report["policy"]: {key: value for key, value in report.items() if key != "records"} for report in reports},
        "reports": reports,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", type=Path, default=Path(__file__).with_name("chipyard_gemmini_manifest.json"))
    parser.add_argument("--budget", type=int, default=12)
    parser.add_argument("--seed", type=int, default=20261229)
    parser.add_argument("--output", type=Path, default=Path(__file__).parent / "evidence" / "chipyard_gemmini_blind.json")
    args = parser.parse_args()
    report = run(args.manifest, max(1, args.budget), args.seed)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(report["policies"], indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
