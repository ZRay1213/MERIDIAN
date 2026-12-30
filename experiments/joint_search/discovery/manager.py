"""Minimal manager and specialist interface for the staged backend.

The manager owns the candidate state and the resource lease.  Specialists are
small bounded tools.  They return structured records and never mutate a
CandidateManifest directly.
"""

from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path
import random
from typing import Any, Literal

from auto_iterate import admit, feedback_spec, random_spec, theory_spec
import backend
from runtime import ResourceScheduler


ManagerMode = Literal["fast", "physical", "signoff"]


@dataclass(frozen=True)
class RunRequest:
    base: Path
    key: str
    task: dict[str, Any]
    spec: Any | None = None
    strategy: str = "theory"
    seed: int = 0
    mode: ManagerMode = "physical"
    baseline_metrics: dict[str, Any] | None = None
    parent_metrics: dict[str, Any] | None = None

    def resolved_spec(self) -> Any:
        if self.spec is not None:
            return self.spec
        if self.strategy == "theory":
            return theory_spec(self.task)
        if self.strategy == "random":
            return random_spec(self.task, random.Random(self.seed))
        raise ValueError(f"strategy {self.strategy!r} needs an explicit spec or parent feedback")


class DesignSpecialist:
    """Generate a small structured proposal without touching the backend."""

    def proposal(self, task: dict[str, Any], strategy: str, seed: int = 0) -> Any:
        if strategy == "theory":
            return theory_spec(task)
        if strategy == "random":
            return random_spec(task, random.Random(seed))
        raise ValueError(f"unknown design strategy {strategy!r}")

    def propose(self, request: RunRequest) -> Any:
        if request.spec is not None:
            return request.spec
        if request.strategy in ("theory", "random"):
            return self.proposal(request.task, request.strategy, request.seed)
        if request.strategy == "feedback":
            if request.parent_metrics is None or request.baseline_metrics is None:
                raise ValueError("feedback strategy needs parent and baseline metrics")
            parent = request.parent_metrics.get("spec")
            if parent is None:
                raise ValueError("feedback strategy needs the parent spec")
            return feedback_spec(request.task, parent, request.parent_metrics, request.baseline_metrics)
        raise ValueError(f"unknown design strategy {request.strategy!r}")


class FormalSpecialist:
    """Run Typed IR, fixed-width proof and RTL admission."""

    def check(self, task: dict[str, Any], spec: Any) -> dict[str, Any]:
        return admit(task, spec)

    def admit(self, request: RunRequest, spec: Any) -> dict[str, Any]:
        return backend.run_one(request.base, request.key, spec, mode="fast")


class BackendSpecialist:
    """Run resource-heavy physical or signoff work."""

    def measure(self, request: RunRequest, spec: Any, mode: ManagerMode, scheduler: ResourceScheduler) -> dict[str, Any]:
        if mode not in ("physical", "signoff"):
            raise ValueError(f"backend specialist cannot run mode {mode!r}")
        return backend.run_one(request.base, request.key, spec, mode=mode, scheduler=scheduler)


class HardwareManager:
    """Own one candidate lifecycle and expose a small orchestration surface."""

    def __init__(
        self,
        *,
        design: DesignSpecialist | None = None,
        formal: FormalSpecialist | None = None,
        backend_tool: BackendSpecialist | None = None,
        scheduler: ResourceScheduler | None = None,
    ) -> None:
        self.design = design or DesignSpecialist()
        self.formal = formal or FormalSpecialist()
        self.backend = backend_tool or BackendSpecialist()
        self._scheduler = scheduler

    def run(self, request: RunRequest) -> dict[str, Any]:
        spec = self.design.propose(request)
        scheduler = self._scheduler or ResourceScheduler(request.base)
        baseline_output = None
        if request.mode != "fast" and request.key != "baseline" and not (request.base / "geometry.json").is_file():
            baseline_request = RunRequest(
                base=request.base,
                key="baseline",
                task=request.task,
                spec="baseline",
                strategy="theory",
                seed=request.seed,
                mode="physical",
            )
            baseline_output = self.run(baseline_request)
            if not baseline_output.get("physical", {}).get("stage_success"):
                return {"key": request.key, "strategy": request.strategy, "mode": request.mode,
                        "spec": spec, "baseline": baseline_output, "error": "baseline failed"}
        fast = self.formal.admit(request, spec)
        output: dict[str, Any] = {
            "key": request.key,
            "strategy": request.strategy,
            "mode": request.mode,
            "spec": spec,
            "fast": fast,
        }
        if baseline_output is not None:
            output["baseline"] = baseline_output
        if request.mode == "fast" or not fast.get("stage_success"):
            return output
        physical = self.backend.measure(request, spec, request.mode, scheduler)
        output[request.mode] = physical
        return output

    def run_many(self, requests: list[RunRequest]) -> list[dict[str, Any]]:
        """Run requests in declaration order while sharing one resource pool."""
        return [self.run(request) for request in requests]


def load_task(path: str | Path) -> dict[str, Any]:
    return json.loads(Path(path).read_text(encoding="utf-8"))
