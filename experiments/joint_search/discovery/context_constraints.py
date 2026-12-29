"""Deterministic translation from bounded context to backend constraints.

The translation keeps units explicit and produces the same contract for every
backend adapter.  It is intentionally independent of a particular synthesis
tool, so a later Yosys/OpenROAD adapter can consume the contract without
reinterpreting the workload context.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
import hashlib
import json
from pathlib import Path
from typing import Any


def _positive(value: int, name: str) -> int:
    if type(value) is not int or value <= 0:
        raise ValueError(f"{name} must be a positive integer")
    return value


@dataclass(frozen=True)
class DesignContext:
    project: str
    task_id: str
    op: str
    shape: tuple[int, ...]
    top: str
    clock_name: str = "clk"
    reset_name: str = "rst"
    input_width: int = 8
    output_width: int = 32
    clock_period_ps: int = 1000
    max_delay_ps: int | None = None
    area_budget_um2: int | None = None
    power_budget_uw: int | None = None
    pdk: str = "unset"

    def __post_init__(self) -> None:
        if not self.project or not self.task_id or not self.op or not self.top:
            raise ValueError("project, task_id, op and top are required")
        if not self.shape or any(type(x) is not int or x <= 0 for x in self.shape):
            raise ValueError("shape must contain positive integers")
        _positive(self.input_width, "input_width")
        _positive(self.output_width, "output_width")
        _positive(self.clock_period_ps, "clock_period_ps")
        if self.max_delay_ps is not None:
            _positive(self.max_delay_ps, "max_delay_ps")
        if self.area_budget_um2 is not None:
            _positive(self.area_budget_um2, "area_budget_um2")
        if self.power_budget_uw is not None:
            _positive(self.power_budget_uw, "power_budget_uw")

    @classmethod
    def from_dict(cls, value: dict[str, Any]) -> "DesignContext":
        fields = dict(value)
        fields["shape"] = tuple(int(x) for x in fields["shape"])
        return cls(**fields)

    def to_dict(self) -> dict[str, Any]:
        value = asdict(self)
        value["shape"] = list(self.shape)
        return value


@dataclass(frozen=True)
class ConstraintContract:
    schema: int
    context: dict[str, Any]
    clock_period_ps: int
    max_delay_ps: int
    area_budget_um2: int | None
    power_budget_uw: int | None
    equivalence: dict[str, Any]
    synthesis: dict[str, Any]
    sdc: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    def digest(self) -> str:
        payload = json.dumps(self.to_dict(), sort_keys=True, separators=(",", ":")).encode()
        return hashlib.sha256(payload).hexdigest()


def context_to_constraint(context: DesignContext) -> ConstraintContract:
    """Project context into one tool-independent backend contract."""
    delay = context.max_delay_ps or context.clock_period_ps
    if delay > context.clock_period_ps:
        raise ValueError("max_delay_ps cannot exceed clock_period_ps")
    sdc = (
        f"create_clock -name {context.clock_name} "
        f"-period {context.clock_period_ps / 1000:g} [get_ports {context.clock_name}]\n"
        f"set_input_delay 0 -clock {context.clock_name} [all_inputs]\n"
        f"set_output_delay {delay / 1000:g} -clock {context.clock_name} [all_outputs]"
    )
    return ConstraintContract(
        schema=1,
        context=context.to_dict(),
        clock_period_ps=context.clock_period_ps,
        max_delay_ps=delay,
        area_budget_um2=context.area_budget_um2,
        power_budget_uw=context.power_budget_uw,
        equivalence={
            "mode": "sequential",
            "reset": context.reset_name,
            "latency": "contracted",
            "arithmetic": "bit-vector exact modulo declared widths",
        },
        synthesis={
            "top": context.top,
            "pdk": context.pdk,
            "clock_name": context.clock_name,
            "reset_name": context.reset_name,
            "units": {"time": "ps", "area": "um2", "power": "uW"},
        },
        sdc=sdc,
    )


def validate_constraint(contract: ConstraintContract) -> list[str]:
    """Return structural errors before invoking synthesis or P&R."""
    errors: list[str] = []
    if contract.clock_period_ps <= 0:
        errors.append("clock_period_ps must be positive")
    if contract.max_delay_ps <= 0:
        errors.append("max_delay_ps must be positive")
    if contract.max_delay_ps > contract.clock_period_ps:
        errors.append("max_delay_ps exceeds clock_period_ps")
    if contract.area_budget_um2 is not None and contract.area_budget_um2 <= 0:
        errors.append("area_budget_um2 must be positive")
    if contract.power_budget_uw is not None and contract.power_budget_uw <= 0:
        errors.append("power_budget_uw must be positive")
    return errors


def write_constraint(context: DesignContext, path: str | Path) -> ConstraintContract:
    contract = context_to_constraint(context)
    errors = validate_constraint(contract)
    if errors:
        raise ValueError("invalid constraint contract: " + ", ".join(errors))
    payload = contract.to_dict()
    payload["contract_sha256"] = contract.digest()
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return contract
