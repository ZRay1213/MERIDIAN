"""Candidate provenance and verification status.

The five fields deliberately separate model quality from compiler and backend
quality.  A repaired candidate can be fully safe and useful while still being
recorded as a miss for raw model generation.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any
import json
import math

STAGES = ("raw-valid", "compiler-repaired", "rtl-valid", "gate-valid", "ppa-win")


def _read(path: Path) -> dict[str, Any] | None:
    try:
        return json.loads(path.read_text()) if path.exists() else None
    except (OSError, json.JSONDecodeError):
        return None


def _formal_flags(formal: dict[str, Any] | None) -> tuple[bool | None, bool]:
    if not formal:
        return None, False
    text = str(formal.get("status", "")).lower()
    repaired = "counterexample" in text or "completed by construction" in text or "compiler" in text
    direct = text == "exact" or text.startswith("integer shear") or text.startswith("raw-valid")
    if repaired:
        direct = False
    return direct, repaired


def _rtl_valid(candidate_dir: Path | None, record: dict[str, Any] | None) -> bool:
    if candidate_dir is None:
        return False
    proof = _read(candidate_dir / "proof.json")
    if not proof:
        return False
    if proof.get("proved") is True or proof.get("negated_identity") == "unsat":
        return True
    if proof.get("accepted") is not None and proof.get("sha256"):
        return True
    return bool(record and record.get("metrics", {}).get("rtl_sha"))


def _gate_valid(candidate_dir: Path | None, record: dict[str, Any] | None) -> bool:
    if candidate_dir is None or record is None:
        return False
    metrics = record.get("metrics", {})
    if not metrics.get("gate_valid"):
        return False
    rtl_log = candidate_dir / "rtl.log"
    test_log = candidate_dir / "test.log"
    return rtl_log.exists() and test_log.exists() and "PASS" in rtl_log.read_text() and "PASS" in test_log.read_text()


def _ppa_cost(metrics: dict[str, Any], reference: dict[str, Any]) -> float | None:
    try:
        area = float(metrics["area"]) / float(reference["area"])
        energy_key = "test_energy" if "test_energy" in metrics and "test_energy" in reference else "energy"
        energy = float(metrics[energy_key]) / float(reference[energy_key])
        period = float(metrics["period"]) / float(reference["period"])
        return (area * energy * period) ** (1 / 3)
    except (KeyError, TypeError, ValueError, ZeroDivisionError):
        return None


def classify_candidate(
    *,
    formal: dict[str, Any] | None = None,
    spec: Any = None,
    candidate_dir: str | Path | None = None,
    record: dict[str, Any] | None = None,
    baseline_metrics: dict[str, Any] | None = None,
    reference_metrics: dict[str, Any] | None = None,
    source: str = "llm",
    physical: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Return JSON-ready status without changing the existing result schema.

    ``reference_metrics`` can point at a strong template instead of the direct
    baseline.  The default PPA decision compares against the direct baseline.
    """
    path = Path(candidate_dir) if candidate_dir is not None else None
    raw_valid, repaired = _formal_flags(formal)
    rtl_valid = _rtl_valid(path, record)
    gate_valid = _gate_valid(path, record)
    metrics = (record or {}).get("metrics", {})
    if physical is not None:
        physical_metrics = physical.get("metrics", {})
        proof = physical.get("proof", {})
        rtl_valid = bool(proof.get("proved") is True or proof.get("negated_identity") == "unsat" or proof.get("accepted") is not None)
        gate_valid = bool(physical_metrics.get("gate_valid")) and bool(physical.get("layout", {}).get("connectivity"))
        if not metrics:
            metrics = physical_metrics
    ref = reference_metrics or baseline_metrics
    ppa_cost = _ppa_cost(metrics, ref) if ref else None
    ppa_win = bool(metrics.get("feasible")) and ppa_cost is not None and ppa_cost < 1.0
    # ``auto`` is a formalized compiler proposal.  It still carries an
    # explicit raw admission result.  Historical template and random arms
    # keep the old tri-state provenance because they did not have a model
    # response to classify.
    if source not in ("llm", "auto"):
        raw_valid = None
        repaired = False
    stage = "raw-valid" if raw_valid else "compiler-repaired" if repaired else "candidate"
    if rtl_valid:
        stage = "rtl-valid"
    if gate_valid:
        stage = "gate-valid"
    if ppa_win:
        stage = "ppa-win"
    return {
        "source": source,
        "raw-valid": raw_valid,
        "compiler-repaired": repaired,
        "rtl-valid": rtl_valid,
        "gate-valid": gate_valid,
        "ppa-win": ppa_win,
        "stage": stage,
        "ppa-cost": None if ppa_cost is None else round(ppa_cost, 8),
        "ppa-reference": "reference" if reference_metrics is not None else "baseline",
        "formal-status": None if formal is None else formal.get("status"),
        "has-spec": spec is not None,
    }


def write_status(path: str | Path, status: dict[str, Any]) -> None:
    path = Path(path)
    if path.suffix != ".json":
        path = path / "status.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(status, indent=2, ensure_ascii=False) + "\n")
