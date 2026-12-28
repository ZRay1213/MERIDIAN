"""Typed intermediate representation for verified arithmetic workloads.

The IR is deliberately declarative. It carries the numeric contract and stream
protocol beside the algebraic program, so a backend never has to infer signedness
or latency assumptions from a free-form RTL string.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Literal
import json
import math
import sys

_PARENT = str(Path(__file__).resolve().parents[1])
if _PARENT not in sys.path:
    sys.path.insert(0, _PARENT)
import matmul
import linear
import fir

Op = Literal["matmul", "fir", "conv2d"]


@dataclass(frozen=True)
class IntType:
    width: int
    signed: bool = True

    def __post_init__(self) -> None:
        if type(self.width) is not int or self.width < 1:
            raise ValueError("integer width must be positive")
        if type(self.signed) is not bool:
            raise TypeError("signed must be boolean")

    def to_dict(self) -> dict[str, Any]:
        return {"width": self.width, "signed": self.signed}

    @classmethod
    def from_dict(cls, value: dict[str, Any]) -> "IntType":
        return cls(width=int(value["width"]), signed=bool(value["signed"]))


@dataclass(frozen=True)
class StreamProtocol:
    clock: str = "clk"
    reset: str = "rst"
    input_valid: str = "in_valid"
    output_valid: str = "out_valid"
    stall_rule: str = "in_valid=0 holds state and clears output_valid"
    reset_rule: str = "synchronous reset clears state and output_valid"
    output_rule: str = "result is sampled only when output_valid=1"

    def to_dict(self) -> dict[str, str]:
        return {
            "clock": self.clock,
            "reset": self.reset,
            "input_valid": self.input_valid,
            "output_valid": self.output_valid,
            "stall_rule": self.stall_rule,
            "reset_rule": self.reset_rule,
            "output_rule": self.output_rule,
        }

    @classmethod
    def from_dict(cls, value: dict[str, Any]) -> "StreamProtocol":
        fields = {k: value[k] for k in cls.__dataclass_fields__ if k in value}
        return cls(**fields)


def _shape(task: dict[str, Any]) -> tuple[int, ...]:
    op = task.get("op")
    a, b = task.get("a"), task.get("b")
    if op == "matmul":
        return (len(a), len(b), len(b[0]))
    if op == "fir":
        return (len(a), len(b))
    if op == "conv2d":
        return (len(a), len(a[0]), len(b), len(b[0]))
    raise ValueError(f"unsupported operation {op!r}")


def _intermediate_width(task: dict[str, Any]) -> int:
    op = task["op"]
    if op == "matmul":
        _, k, _ = _shape(task)
        # The exact bound for a signed sum of k INT8 products.  This is a
        # contract width, not a promise that every RTL node uses this width.
        lo = min((-128) * (-128), 127 * 127)
        hi = max((-128) * (-128), 127 * 127)
        lower, upper = k * lo, k * hi
        return max(2, 1 + max((-lower - 1).bit_length(), upper.bit_length()))
    _, taps, _, _ = linear._layout(task)
    return fir._width(taps)


def _preconditions(task: dict[str, Any]) -> list[str]:
    op = task["op"]
    if op == "matmul":
        return [
            "A and B are rectangular signed INT8 matrices",
            "inner dimensions agree",
            "each output sum fits signed INT32",
            "the declared stream protocol is preserved",
        ]
    if op == "fir":
        return [
            "the coefficient vector is fixed at compile time",
            "the input frame has at least as many samples as taps",
            "each output window fits signed INT32",
            "the declared stream protocol is preserved",
        ]
    return [
        "the image and kernel are rectangular single-channel matrices",
        "the kernel fits the image and uses valid cross-correlation",
        "each output window fits signed INT32",
        "the declared stream protocol is preserved",
    ]


def _expression(task: dict[str, Any], spec: Any) -> dict[str, Any]:
    if task["op"] == "matmul":
        return {"kind": "bilinear", "program": spec}
    return {
        "kind": "linear",
        "coefficients": list(linear._layout(task)[1]),
        "program": spec,
    }


def _schedule(spec: Any) -> dict[str, Any]:
    if not isinstance(spec, dict):
        return {"template": spec}
    keys = ("tree", "late", "cut", "motion", "order")
    return {key: spec[key] for key in keys if key in spec}


@dataclass(frozen=True)
class TypedIR:
    op: Op
    shape: tuple[int, ...]
    input_type: IntType
    output_type: IntType
    intermediate_width: int
    expression: dict[str, Any]
    schedule: dict[str, Any]
    protocol: StreamProtocol = field(default_factory=StreamProtocol)
    preconditions: tuple[str, ...] = ()
    version: int = 1

    def __post_init__(self) -> None:
        if self.op not in ("matmul", "fir", "conv2d"):
            raise ValueError(f"unsupported operation {self.op!r}")
        if not self.shape or any(type(x) is not int or x < 1 for x in self.shape):
            raise ValueError("shape must contain positive integers")
        if self.output_type != IntType(32, True):
            raise ValueError("the current backend requires signed INT32 outputs")
        if self.intermediate_width < 1:
            raise ValueError("intermediate width must be positive")

    @classmethod
    def from_task(cls, task: dict[str, Any], spec: Any = None) -> "TypedIR":
        op = task.get("op")
        if op not in ("matmul", "fir", "conv2d"):
            raise ValueError("task operation is unsupported")
        return cls(
            op=op,
            shape=_shape(task),
            input_type=IntType(8, True),
            output_type=IntType(32, True),
            intermediate_width=_intermediate_width(task),
            expression=_expression(task, spec),
            schedule=_schedule(spec),
            preconditions=tuple(_preconditions(task)),
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "version": self.version,
            "op": self.op,
            "shape": list(self.shape),
            "input_type": self.input_type.to_dict(),
            "output_type": self.output_type.to_dict(),
            "intermediate_width": self.intermediate_width,
            "expression": self.expression,
            "schedule": self.schedule,
            "protocol": self.protocol.to_dict(),
            "preconditions": list(self.preconditions),
        }

    @classmethod
    def from_dict(cls, value: dict[str, Any]) -> "TypedIR":
        return cls(
            version=int(value.get("version", 1)),
            op=value["op"],
            shape=tuple(int(x) for x in value["shape"]),
            input_type=IntType.from_dict(value["input_type"]),
            output_type=IntType.from_dict(value["output_type"]),
            intermediate_width=int(value["intermediate_width"]),
            expression=dict(value["expression"]),
            schedule=dict(value["schedule"]),
            protocol=StreamProtocol.from_dict(value["protocol"]),
            preconditions=tuple(value.get("preconditions", ())),
        )

    def write(self, path: str | Path) -> None:
        Path(path).write_text(json.dumps(self.to_dict(), indent=2, ensure_ascii=False) + "\n")


def build_typed_ir(task: dict[str, Any], spec: Any = None) -> dict[str, Any]:
    """Compatibility helper used by JSON-oriented callers."""
    return TypedIR.from_task(task, spec).to_dict()
