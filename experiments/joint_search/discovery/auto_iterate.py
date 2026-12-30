"""Closed-loop search with formal admission and physical PPA feedback.

Each workload gets a direct baseline, a theory-guided candidate, two seeded
random candidates and one mutation selected from the best measured candidate.
Candidates are admitted only after the raw spec, Typed IR, fixed-width proof
and RTL proof all pass.  The P&R backend remains the source of physical PPA.
"""
from __future__ import annotations

import argparse
import copy
import json
import random
import shutil
import traceback
from pathlib import Path
from typing import Any

import backend
import bitvector
import linear
from bounds import bounds as analytical_bounds
from status import classify_candidate
from typed_ir import TypedIR


H_VALUES = (0, 1, -1, 2, -2, 4, -4)


def read(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text())


def save(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n")


def ppa_cost(metrics: dict[str, Any], baseline: dict[str, Any]) -> float | None:
    if not metrics.get("feasible"):
        return None
    try:
        return (
            float(metrics["area"]) / float(baseline["area"])
            * float(metrics["test_energy"]) / float(baseline["test_energy"])
            * float(metrics["period"]) / float(baseline["period"])
        ) ** (1 / 3)
    except (KeyError, TypeError, ValueError, ZeroDivisionError):
        return None


def _shape(q: dict[str, Any]) -> tuple[int, ...]:
    if q["op"] == "matmul":
        return len(q["a"]), len(q["b"]), len(q["b"][0])
    if q["op"] == "fir":
        return len(q["a"]), len(q["b"])
    return len(q["a"]), len(q["a"][0]), len(q["b"]), len(q["b"][0])


def theory_reference(q: dict[str, Any]) -> dict[str, Any]:
    """Return algorithmic floors and throughput ceilings.

    These are protocol and bit-width references.  They are not claims that a
    physical design can attain the same area or energy.
    """
    typed = TypedIR.from_task(q)
    if q["op"] in ("matmul", "fir"):
        b = analytical_bounds(q)
        cycles_lb = int(b["latency_cycles_lb"])
        protocol_cycles_lb = int(b["io_cycles_lb"])
        terms = int(b["terms"])
        result_width = int(b["result_width_bits"])
    else:
        h, w, r, s = _shape(q)
        outputs = (h - r + 1) * (w - s + 1)
        cycles_lb = h * w
        protocol_cycles_lb = max(h * w, outputs)
        terms = outputs * sum(abs(x) != 0 for row in q["b"] for x in row)
        lo = sum(min(-128 * x, 127 * x) for row in q["b"] for x in row)
        hi = sum(max(-128 * x, 127 * x) for row in q["b"] for x in row)
        result_width = 1 + max((-lo - 1).bit_length(), hi.bit_length())
    return {
        "shape": list(_shape(q)),
        "cycles_lower_bound": cycles_lb,
        "protocol_cycles_lower_bound": protocol_cycles_lb,
        "throughput_upper_bound_at_200mhz": round(200_000_000 / cycles_lb, 6),
        "intermediate_width_bits": typed.intermediate_width,
        "result_width_bits": result_width,
        "arithmetic_terms_lower_bound": terms,
    }


def _linear_groups(q: dict[str, Any]) -> list[int]:
    _, cert = backend.generate(q, {"program": [], "tree": 0, "late": False})
    return list(cert["groups"])


def linear_random_spec(q: dict[str, Any], rng: random.Random) -> dict[str, Any]:
    groups = _linear_groups(q)
    residual = list(groups)
    indices = list(range(len(groups)))
    rng.shuffle(indices)
    program: list[list[int]] = []
    for i, j in zip(indices[::2], indices[1::2]):
        h = rng.choice(H_VALUES)
        t = rng.choice((-2, -1, 1, 2, 3))
        if abs(residual[i] - t) > 2048 or abs(residual[j] - h * t) > 2048:
            continue
        residual[i] -= t
        residual[j] -= h * t
        program.append([i, j, h, t])
    return {
        "program": program,
        "residual": residual,
        "tree": rng.randrange(3),
        "late": bool(rng.randrange(2)),
    }


def theory_spec(q: dict[str, Any]) -> dict[str, Any]:
    if q["op"] == "matmul":
        return {"h": 0, "motion": 0, "cut": 0, "order": 0, "tree": 0}
    return {"program": [], "tree": 1, "late": True}


def random_spec(q: dict[str, Any], rng: random.Random) -> dict[str, Any]:
    if q["op"] == "matmul":
        return {
            "h": rng.choice(H_VALUES),
            "motion": rng.randrange(4),
            "cut": rng.randrange(4),
            "order": rng.randrange(256),
            "tree": rng.randrange(4),
        }
    return linear_random_spec(q, rng)


def feedback_spec(
    q: dict[str, Any], spec: dict[str, Any], metrics: dict[str, Any], baseline: dict[str, Any]
) -> dict[str, Any]:
    """Change one scheduling knob based on the measured dominant pressure.

    Wirelength is treated as a first-class pressure.  For a fixed arithmetic
    identity, changing the pair order, cut and reduction tree changes the
    graph embedding and therefore the amount of horizontal and vertical
    movement seen by the router.  The feedback remains mathematical because
    it only changes an equivalent schedule, never the coefficient identity.
    """
    out = copy.deepcopy(spec)
    ratios = {
        "area": float(metrics.get("area", 0)) / float(baseline["area"]),
        "energy": float(metrics.get("test_energy", 0)) / float(baseline["test_energy"]),
        "period": float(metrics.get("period", 0)) / float(baseline["period"]),
    }
    if metrics.get("wire") is not None and baseline.get("wire") is not None:
        ratios["wire"] = float(metrics["wire"]) / float(baseline["wire"])
    pressure = max(ratios, key=ratios.get)
    if q["op"] == "matmul":
        if pressure == "wire":
            out["motion"] = (int(out["motion"]) + 1) % 4
            out["cut"] = (int(out["cut"]) + 1) % 4
            out["order"] = (int(out["order"]) + 53) % 256
        elif pressure == "period":
            out["cut"] = (int(out["cut"]) + 1) % 4
            out["tree"] = (int(out["tree"]) + 1) % 4
        elif pressure == "energy":
            out["motion"] = (int(out["motion"]) + 1) % 4
        else:
            out["h"] = H_VALUES[(H_VALUES.index(int(out["h"])) + 1) % len(H_VALUES)]
            out["order"] = (int(out["order"]) + 17) % 256
    else:
        if pressure == "wire":
            out["tree"] = (int(out.get("tree", 0)) + 1) % 3
            out["late"] = not bool(out.get("late", False))
        elif pressure == "period":
            out["tree"] = 1 if int(out.get("tree", 0)) != 1 else 2
            out["late"] = False
        elif pressure == "energy":
            out["late"] = not bool(out.get("late", False))
        else:
            out["tree"] = (int(out.get("tree", 0)) + 1) % 3
    return out


def raw_invalid_spec(q: dict[str, Any]) -> dict[str, Any]:
    if q["op"] == "matmul":
        return {"h": 99, "motion": 0, "cut": 0, "order": 0, "tree": 0}
    return {"program": [[0, 0, 1, 1]], "residual": [], "tree": 0, "late": False}


def admit(q: dict[str, Any], spec: Any) -> dict[str, Any]:
    """Run all pre-P&R gates without creating a physical design."""
    try:
        ir = TypedIR.from_task(q, spec)
        rtl, certificate = backend.generate(q, spec)
        width = bitvector.prove_bitvector(q, spec, certificate)
        rtl_proof = backend.prove_rtl(q, rtl)
        return {
            "raw-valid": True,
            "compiler-repaired": False,
            "typed_ir": ir.to_dict(),
            "bitvector": width,
            "rtl": rtl_proof,
            "rtl_text": rtl,
            "certificate": certificate,
            "formal": {"status": "raw-valid"},
        }
    except Exception as exc:
        return {
            "raw-valid": False,
            "compiler-repaired": False,
            "formal": {"status": "rejected", "error": f"{type(exc).__name__}: {exc}"},
        }


def candidate_record(name: str, spec: Any, admission: dict[str, Any]) -> dict[str, Any]:
    return {
        "name": name,
        "spec": spec,
        "raw-valid": admission["raw-valid"],
        "compiler-repaired": admission["compiler-repaired"],
        "formal-status": admission["formal"].get("status"),
        "error": admission["formal"].get("error"),
    }


def run_workload(name: str, q: dict[str, Any], root: Path, seed: int) -> dict[str, Any]:
    base = root / name
    backend.init(q, base, backend.CFG["seed"])
    baseline = backend.run_one(base, "baseline", "baseline")
    if not baseline["metrics"].get("feasible"):
        raise RuntimeError(f"baseline failed for {name}")
    baseline_metrics = baseline["metrics"]
    candidates: list[dict[str, Any]] = []
    specs: list[tuple[str, Any]] = [("theory", theory_spec(q))]
    rng = random.Random(seed)
    specs += [(f"random_{i}", random_spec(q, rng)) for i in range(2)]
    specs.append(("raw_invalid", raw_invalid_spec(q)))
    best_spec: dict[str, Any] | None = None
    best_record: dict[str, Any] = baseline
    for name_i, spec in specs:
        admission = admit(q, spec)
        record = candidate_record(name_i, spec, admission)
        if admission["raw-valid"]:
            physical = backend.run_one(base, name_i, spec)
            status = classify_candidate(
                formal=admission["formal"], spec=spec,
                candidate_dir=base / name_i, record=physical,
                baseline_metrics=baseline_metrics, source="auto",
            )
            record.update({
                "status": status,
                "metrics": physical["metrics"],
                "ppa-cost": ppa_cost(physical["metrics"], baseline_metrics),
                "seconds": physical.get("seconds"),
                "bitvector": admission["bitvector"],
            })
            if physical["metrics"].get("feasible") and (
                ppa_cost(physical["metrics"], baseline_metrics) or float("inf")
            ) < (ppa_cost(best_record["metrics"], baseline_metrics) or float("inf")):
                best_record, best_spec = physical, spec
        candidates.append(record)
    if best_spec is None:
        best_spec = specs[0][1]
    feedback = feedback_spec(q, best_spec, best_record["metrics"], baseline_metrics)
    admission = admit(q, feedback)
    record = candidate_record("feedback_1", feedback, admission)
    if admission["raw-valid"]:
        physical = backend.run_one(base, "feedback_1", feedback)
        status = classify_candidate(
            formal=admission["formal"], spec=feedback,
            candidate_dir=base / "feedback_1", record=physical,
            baseline_metrics=baseline_metrics, source="auto",
        )
        record.update({
            "status": status,
            "metrics": physical["metrics"],
            "ppa-cost": ppa_cost(physical["metrics"], baseline_metrics),
            "seconds": physical.get("seconds"),
            "bitvector": admission["bitvector"],
            "feedback-pressure": max(
                ("area", float(best_record["metrics"].get("area", 0)) / float(baseline_metrics["area"])),
                ("energy", float(best_record["metrics"].get("test_energy", 0)) / float(baseline_metrics["test_energy"])),
                ("period", float(best_record["metrics"].get("period", 0)) / float(baseline_metrics["period"])),
                key=lambda x: x[1],
            )[0],
        })
    candidates.append(record)
    feasible = [c for c in candidates if c.get("metrics", {}).get("feasible")]
    measured = [dict(c) for c in feasible]
    best = min(measured, key=lambda x: x["ppa-cost"]) if measured else None
    theory = theory_reference(q)
    if best:
        metrics = best["metrics"]
        best["cycle_gap_to_lower_bound"] = metrics["cycles"] / theory["cycles_lower_bound"]
        best["throughput_vs_upper_bound"] = (
            theory["cycles_lower_bound"] / metrics["cycles"]
        )
    return {
        "workload": name,
        "task": q,
        "theory": theory,
        "baseline": {"metrics": baseline_metrics, "seconds": baseline.get("seconds")},
        "candidates": candidates,
        "best": best,
        "raw_valid_count": sum(c["raw-valid"] for c in candidates),
        "raw_rejected_count": sum(not c["raw-valid"] for c in candidates),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--seed", type=int, default=19073)
    args = parser.parse_args()
    root = args.output.resolve()
    if root.exists():
        raise FileExistsError(root)
    root.mkdir(parents=True)
    tasks = {
        "mm_unseen_m2k4n5": {
            "op": "matmul",
            "a": [[1, -2, 3, 5], [-7, 11, -13, 17]],
            "b": [[2, -3, 5, 7, -11], [13, -17, 19, -23, 29], [-31, 37, -41, 43, -47], [53, -59, 61, -67, 71]],
        },
        "fir_unseen_l27k9": {
            "op": "fir",
            "a": [0] * 27,
            "b": [3, -5, 7, -7, 5, -3, 1, -1, 2],
        },
        "conv_unseen_7x7_k3x2": {
            "op": "conv2d",
            "a": [[0] * 7 for _ in range(7)],
            "b": [[2, -3], [5, -7], [11, -13]],
        },
    }
    results = []
    for index, (name, task) in enumerate(tasks.items()):
        results.append(run_workload(name, task, root, args.seed + index * 101))
    summary = {
        "version": 1,
        "seed": args.seed,
        "admission": ["raw-valid", "typed-ir", "bitvector", "rtl-valid"],
        "ppa": "geometric mean of area, independent test energy and post-route period normalized to direct baseline",
        "theory_scope": "protocol and bit-width lower bounds plus arithmetic work, not a physical PPA theorem",
        "workloads": results,
    }
    save(root / "summary.json", summary)
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
