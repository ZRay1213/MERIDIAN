"""Unified candidate provenance, status gates and metric normalization.

The older experiments store model status, backend status and PPA metrics in
different JSON shapes.  This module provides one small manifest that can be
used by arithmetic candidates and complete RTL tops alike.  A status can be
unknown (``None``), declared false, or declared true.  Promotion only uses
declared true gates and never converts an unknown report into a pass.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from hashlib import sha256
import json
from pathlib import Path
from typing import Any, Iterable, Mapping


SCHEMA_VERSION = 1

# Provenance fields are intentionally separate from ordered implementation
# gates.  A compiler repair may still lead to a valid implementation, yet it
# must remain visible as a repaired proposal.
PROVENANCE_FIELDS = ("raw_valid", "compiler_repaired")

GATE_ORDER = (
    "typed_ir_valid",
    "bitvector_proof_valid",
    "sequential_equivalence_valid",
    "rtl_valid",
    "gate_valid",
    "clock_constraint_valid",
    "sta_valid",
    "timing_met",
    "route_valid",
    "pnr_valid",
    "drc_valid",
    "antenna_valid",
    "lvs_valid",
    "psm_valid",
    "ir_em_valid",
    "pvt_sta_valid",
    "workload_valid",
    "dft_valid",
    "package_io_valid",
)

PROFILES: dict[str, tuple[str, ...]] = {
    "research_rtl": ("typed_ir_valid", "rtl_valid"),
    "unit_ppa": (
        "rtl_valid",
        "gate_valid",
        "clock_constraint_valid",
        "sta_valid",
        "timing_met",
        "route_valid",
        "pnr_valid",
    ),
    "full_top_physical": (
        "rtl_valid",
        "gate_valid",
        "clock_constraint_valid",
        "sta_valid",
        "timing_met",
        "route_valid",
        "pnr_valid",
        "drc_valid",
        "antenna_valid",
        "lvs_valid",
    ),
    "full_top_signoff": (
        "rtl_valid",
        "gate_valid",
        "clock_constraint_valid",
        "sta_valid",
        "timing_met",
        "route_valid",
        "pnr_valid",
        "drc_valid",
        "antenna_valid",
        "lvs_valid",
        "psm_valid",
        "ir_em_valid",
        "pvt_sta_valid",
        "dft_valid",
        "package_io_valid",
    ),
    "system_workload": (
        "rtl_valid",
        "gate_valid",
        "clock_constraint_valid",
        "sta_valid",
        "timing_met",
        "route_valid",
        "pnr_valid",
        "workload_valid",
    ),
}

# A profile may use one of several equivalent timing or power metrics.  Every
# tuple is an OR group, while the outer tuple is an AND list.
PROFILE_METRICS: dict[str, tuple[tuple[str, ...], ...]] = {
    "research_rtl": (),
    "unit_ppa": (
        ("stdcell_area_um2", "synth_area_um2"),
        ("energy_per_output_pj", "energy_per_output_j"),
        ("clock_period_ns", "fmax_hz", "fmax_mhz"),
    ),
    "full_top_physical": (
        ("stdcell_area_um2", "synth_area_um2", "macro_area_um2"),
        ("power_total_w", "power_total_mw"),
        ("clock_period_ns", "fmax_hz", "fmax_mhz"),
    ),
    "full_top_signoff": (
        ("stdcell_area_um2", "synth_area_um2", "macro_area_um2"),
        ("power_total_w", "power_total_mw"),
        ("clock_period_ns", "fmax_hz", "fmax_mhz"),
        ("ir_drop_worst_v",),
    ),
    "system_workload": (
        ("stdcell_area_um2", "synth_area_um2", "macro_area_um2"),
        ("cycles",),
        ("outputs",),
        ("throughput_ops_s",),
    ),
}

# These implications catch contradictory declarations while retaining the
# original evidence.  An unknown antecedent or consequent is left unknown.
STATUS_IMPLICATIONS = (
    ("rtl_valid", "typed_ir_valid"),
    ("gate_valid", "rtl_valid"),
    ("clock_constraint_valid", "rtl_valid"),
    ("sta_valid", "clock_constraint_valid"),
    ("timing_met", "sta_valid"),
    ("route_valid", "gate_valid"),
    ("pnr_valid", "route_valid"),
    ("drc_valid", "pnr_valid"),
    ("antenna_valid", "pnr_valid"),
    ("lvs_valid", "pnr_valid"),
    ("psm_valid", "pnr_valid"),
    ("ir_em_valid", "psm_valid"),
    ("pvt_sta_valid", "sta_valid"),
    ("workload_valid", "rtl_valid"),
)

# Canonical metric names.  Values retain their declared units in the name so
# arithmetic-unit mW/pJ reports cannot be silently mixed with full-top W/J.
METRIC_UNITS: dict[str, str] = {
    "synth_area_um2": "um2",
    "stdcell_area_um2": "um2",
    "macro_area_um2": "um2",
    "core_area_um2": "um2",
    "die_area_um2": "um2",
    "clock_period_ns": "ns",
    "fmax_hz": "hz",
    "fmax_mhz": "mhz",
    "setup_wns_ns": "ns",
    "setup_tns_ns": "ns",
    "hold_wns_ns": "ns",
    "hold_tns_ns": "ns",
    "power_total_w": "w",
    "power_internal_w": "w",
    "power_switching_w": "w",
    "power_leakage_w": "w",
    "power_total_mw": "mw",
    "energy_per_output_j": "j",
    "energy_per_output_pj": "pj",
    "wirelength_um": "um",
    "route_vias": "count",
    "route_drc_errors": "count",
    "antenna_violating_nets": "count",
    "antenna_violating_pins": "count",
    "unconstrained_endpoints": "count",
    "cycles": "cycles",
    "outputs": "count",
    "throughput_ops_s": "ops/s",
    "real_sram_macro_instances": "count",
    "ir_drop_worst_v": "v",
}

_ALIASES = {
    "area": "stdcell_area_um2",
    "final_stdcell_area_um2": "stdcell_area_um2",
    "mapped_gate_area_um2": "stdcell_area_um2",
    "final_area_um2": "stdcell_area_um2",
    "wire": "wirelength_um",
    "vias": "route_vias",
    "period": "clock_period_ns",
    "setup": "setup_wns_ns",
    "hold": "hold_wns_ns",
    "max_mhz": "fmax_mhz",
    "energy": "energy_per_output_pj",
    "test_energy": "energy_per_output_pj",
    "total_power_w": "power_total_w",
    "power_internal_w": "power_internal_w",
    "power_switching_w": "power_switching_w",
    "power_leakage_w": "power_leakage_w",
    "route_wirelength": "wirelength_um",
    "route_vias": "route_vias",
    "antenna_violating_nets": "antenna_violating_nets",
    "antenna_violating_pins": "antenna_violating_pins",
}


def _json_hash(value: Any) -> str:
    payload = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
    return sha256(payload).hexdigest()


def file_ref(path: str | Path, *, root: str | Path | None = None) -> dict[str, Any]:
    """Return a stable evidence reference without copying the artifact."""
    target = Path(path)
    if not target.is_file():
        return {"path": str(target), "exists": False}
    data = target.read_bytes()
    try:
        shown = target.resolve().relative_to(Path(root).resolve()) if root else target
    except ValueError:
        shown = target
    return {
        "path": shown.as_posix(),
        "exists": True,
        "bytes": len(data),
        "sha256": sha256(data).hexdigest(),
    }


def normalize_metrics(raw: Mapping[str, Any], *, source: str = "") -> dict[str, Any]:
    """Map legacy metric keys into canonical unit-bearing names.

    Unknown values are retained under ``extra`` so the adapter never throws
    away project-specific information.  No unit conversion is guessed here.
    Callers must use the explicit ``*_w``, ``*_mw``, ``*_j`` or ``*_pj`` keys.
    """
    normalized: dict[str, Any] = {}
    extra: dict[str, Any] = {}
    for key, value in raw.items():
        canonical = _ALIASES.get(key, key)
        if canonical in METRIC_UNITS:
            normalized[canonical] = value
        elif key not in {"feasible", "checks", "name", "gate_valid"}:
            extra[key] = value
    if source:
        normalized["source"] = source
    if extra:
        normalized["extra"] = extra
    return normalized


def _bool_or_none(value: Any) -> bool | None:
    if value is None:
        return None
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)) and value in (0, 1):
        return bool(value)
    raise TypeError(f"status must be bool or null, got {value!r}")


def evaluate_gates(
    status: Mapping[str, Any],
    *,
    profile: str | None = None,
    required_gates: Iterable[str] | None = None,
) -> dict[str, Any]:
    """Evaluate ordered gates while preserving declared and effective state."""
    if profile is not None:
        try:
            required = tuple(PROFILES[profile])
        except KeyError as exc:
            raise ValueError(f"unknown qualification profile {profile!r}") from exc
    else:
        required = tuple(required_gates or GATE_ORDER)
    unknown = [gate for gate in required if gate not in GATE_ORDER]
    if unknown:
        raise ValueError(f"unknown gates {unknown}")
    first_failed: str | None = None
    results: dict[str, dict[str, Any]] = {}
    for gate in required:
        declared = _bool_or_none(status.get(gate))
        passed = declared is True and first_failed is None
        if declared is not True and first_failed is None:
            first_failed = gate
        results[gate] = {
            "declared": declared,
            "effective": passed,
            "blocked_by": first_failed if not passed and first_failed != gate else None,
        }
    return {
        "profile": profile,
        "required_gates": list(required),
        "passed": first_failed is None,
        "first_failed": first_failed,
        "results": results,
    }


def validate_metrics(metrics: Mapping[str, Any], *, profile: str) -> dict[str, Any]:
    """Check the minimum metric set required by a qualification profile."""
    if profile not in PROFILE_METRICS:
        raise ValueError(f"unknown qualification profile {profile!r}")
    missing: list[list[str]] = []
    invalid: list[str] = []
    for group in PROFILE_METRICS[profile]:
        present = [key for key in group if metrics.get(key) is not None]
        if not present:
            missing.append(list(group))
    for key, value in metrics.items():
        if key in METRIC_UNITS and value is not None:
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                invalid.append(key)
                continue
            # Slack and signed deltas can be negative. Counts, dimensions,
            # frequencies, power and energy cannot.
            if key not in {"setup_wns_ns", "setup_tns_ns", "hold_wns_ns", "hold_tns_ns"} and value < 0:
                invalid.append(key)
    return {"passed": not missing and not invalid, "missing": missing, "invalid": invalid}


def validate_status_implications(status: Mapping[str, Any]) -> list[str]:
    """Return contradictory true/false declarations without mutating them."""
    errors: list[str] = []
    for antecedent, consequent in STATUS_IMPLICATIONS:
        left = _bool_or_none(status.get(antecedent))
        right = _bool_or_none(status.get(consequent))
        if left is True and right is False:
            errors.append(f"{antecedent}=true requires {consequent}=true")
    return errors


@dataclass
class CandidateManifest:
    candidate_id: str
    project: str
    workload: dict[str, Any]
    source: dict[str, Any]
    constraints: dict[str, Any]
    status: dict[str, Any]
    metrics: dict[str, Any] = field(default_factory=dict)
    artifacts: dict[str, Any] = field(default_factory=dict)
    profile: str = "research_rtl"
    provenance: dict[str, Any] = field(default_factory=dict)
    notes: list[str] = field(default_factory=list)
    schema_version: int = SCHEMA_VERSION

    def __post_init__(self) -> None:
        if self.schema_version != SCHEMA_VERSION:
            raise ValueError(f"unsupported manifest schema {self.schema_version}")
        if not self.candidate_id or not self.project:
            raise ValueError("candidate_id and project are required")
        if self.profile not in PROFILES:
            raise ValueError(f"unknown qualification profile {self.profile!r}")
        for key in PROVENANCE_FIELDS:
            self.status[key] = _bool_or_none(self.status.get(key))
        for gate in GATE_ORDER:
            self.status[gate] = _bool_or_none(self.status.get(gate))
        self.metrics = normalize_metrics(self.metrics, source=self.metrics.get("source", ""))
        self.validate()

    def validate(self) -> None:
        for key, value in self.metrics.items():
            if key in METRIC_UNITS and value is not None and not isinstance(value, (int, float)):
                raise TypeError(f"metric {key} must be numeric or null")
        if self.status.get("ppa_win") is not None and not isinstance(self.status.get("ppa_win"), bool):
            raise TypeError("ppa_win must be boolean or null")

    @property
    def gate_report(self) -> dict[str, Any]:
        report = evaluate_gates(self.status, profile=self.profile)
        report["metrics"] = validate_metrics(self.metrics, profile=self.profile)
        report["consistency_errors"] = validate_status_implications(self.status)
        report["passed"] = bool(
            report["passed"] and report["metrics"]["passed"] and not report["consistency_errors"]
        )
        if not report["passed"] and report["first_failed"] is None:
            if not report["metrics"]["passed"]:
                report["first_failed"] = "metrics_valid"
            elif report["consistency_errors"]:
                report["first_failed"] = "status_consistency"
        return report

    @property
    def eligible(self) -> bool:
        return bool(self.gate_report["passed"])

    @property
    def ppa_promotable(self) -> bool:
        """A recorded PPA win is promotable only after profile gates pass."""
        return bool(self.status.get("ppa_win") is True and self.eligible)

    @property
    def effective_stage(self) -> str:
        report = self.gate_report
        if report["passed"]:
            return "qualified"
        failed = report["first_failed"]
        return failed or "unknown"

    def to_dict(self) -> dict[str, Any]:
        value = asdict(self)
        value["gate_report"] = self.gate_report
        value["eligible"] = self.eligible
        value["ppa_promotable"] = self.ppa_promotable
        value["effective_stage"] = self.effective_stage
        value["manifest_sha256"] = _json_hash(value)
        return value

    @classmethod
    def from_dict(cls, value: Mapping[str, Any]) -> "CandidateManifest":
        fields = {key: value[key] for key in (
            "candidate_id", "project", "workload", "source", "constraints", "status",
            "metrics", "artifacts", "profile", "provenance", "notes", "schema_version",
        ) if key in value}
        return cls(**fields)

    def write(self, path: str | Path) -> None:
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(self.to_dict(), indent=2, ensure_ascii=False) + "\n")


def manifest_collection(manifests: Iterable[CandidateManifest]) -> dict[str, Any]:
    rows = [manifest.to_dict() for manifest in manifests]
    return {
        "schema_version": SCHEMA_VERSION,
        "manifest_count": len(rows),
        "qualified_count": sum(bool(row["eligible"]) for row in rows),
        "candidates": rows,
    }
