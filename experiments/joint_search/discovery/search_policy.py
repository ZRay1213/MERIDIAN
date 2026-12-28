"""Budgeted search and Pareto selection for the agentic hardware loop."""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any


CANDIDATE_ROLES = ("algorithm", "schedule", "backend")
AUDIT_ROLES = ("critic",)
ROLES = CANDIDATE_ROLES + AUDIT_ROLES
METRICS = ("area", "energy", "period")


@dataclass
class SearchBudget:
    model_calls: int
    backend_runs: int
    wall_seconds: int
    parallelism: int = 1
    audit_calls: int = 0

    def reserve(
        self,
        *,
        model_calls: int = 0,
        backend_runs: int = 0,
        wall_seconds: int = 0,
        audit_calls: int = 0,
    ) -> bool:
        if min(model_calls, backend_runs, wall_seconds) < 0:
            raise ValueError("budget reservations must be non-negative")
        if audit_calls < 0:
            raise ValueError("budget reservations must be non-negative")
        if (
            model_calls > self.model_calls
            or backend_runs > self.backend_runs
            or wall_seconds > self.wall_seconds
            or audit_calls > self.audit_calls
        ):
            return False
        self.model_calls -= model_calls
        self.backend_runs -= backend_runs
        self.wall_seconds -= wall_seconds
        self.audit_calls -= audit_calls
        return True


@dataclass(frozen=True)
class Candidate:
    candidate_id: str
    role: str
    status: str
    metrics: dict[str, float]
    feasible: bool
    parent: str | None = None
    context_hash: str = ""
    artifact_hashes: tuple[str, ...] = ()

    def vector(self) -> tuple[float, ...]:
        return tuple(float(self.metrics.get(metric, math.inf)) for metric in METRICS)


def dominates(left: Candidate, right: Candidate) -> bool:
    """Return true only for feasible candidates that are no worse in all PPA terms."""
    if not left.feasible or not right.feasible:
        return False
    a, b = left.vector(), right.vector()
    return all(x <= y for x, y in zip(a, b)) and any(x < y for x, y in zip(a, b))


class ParetoArchive:
    def __init__(self) -> None:
        self.records: dict[str, Candidate] = {}

    def add(self, candidate: Candidate) -> bool:
        self.records[candidate.candidate_id] = candidate
        return candidate.candidate_id in {item.candidate_id for item in self.frontier()}

    def frontier(self) -> list[Candidate]:
        values = [candidate for candidate in self.records.values() if candidate.feasible]
        return [candidate for candidate in values if not any(dominates(other, candidate) for other in values if other != candidate)]

    def best_scalar(self) -> Candidate | None:
        feasible = [candidate for candidate in self.frontier() if candidate.feasible]
        return min(feasible, key=lambda candidate: sum(candidate.vector())) if feasible else None


@dataclass
class SearchScheduler:
    """UCB scheduler that prefers unexplored roles and then measured reward."""

    exploration: float = 0.7
    observations: dict[str, list[float]] = field(default_factory=lambda: {role: [] for role in ROLES})

    def __post_init__(self) -> None:
        unknown = set(self.observations) - set(ROLES)
        if unknown:
            raise ValueError(f"unknown search roles: {sorted(unknown)}")
        for role in ROLES:
            self.observations.setdefault(role, [])

    def choose(self, *, include_audit: bool = False) -> str:
        roles = ROLES if include_audit else CANDIDATE_ROLES
        for role in roles:
            if not self.observations[role]:
                return role
        total = sum(len(self.observations[role]) for role in roles)
        scores: dict[str, float] = {}
        for role in roles:
            values = self.observations[role]
            mean = sum(values) / len(values)
            bonus = self.exploration * math.sqrt(math.log(total + 1) / len(values))
            scores[role] = mean + bonus
        return max(roles, key=lambda role: (scores[role], -ROLES.index(role)))

    def choose_audit(self) -> str:
        return "critic"

    def record(self, role: str, reward: float) -> None:
        if role not in ROLES:
            raise ValueError(f"unknown search role: {role}")
        if not math.isfinite(reward):
            raise ValueError("reward must be finite")
        self.observations[role].append(float(reward))

    def snapshot(self) -> dict[str, list[float]]:
        return {role: list(values) for role, values in self.observations.items()}

    def best_role(self) -> str | None:
        observed = {role: values for role, values in self.observations.items() if values and role in CANDIDATE_ROLES}
        if not observed:
            return None
        return max(observed, key=lambda role: (sum(observed[role]) / len(observed[role]), -CANDIDATE_ROLES.index(role)))
