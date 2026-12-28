"""Promotion gates for recursive improvement of the search system.

The improvement loop may propose changes to candidates, policies, context
retrieval or evaluators.  Only candidate and policy changes can be promoted
automatically.  Changes to the evaluator require explicit review because they
can invalidate all earlier measurements.
"""

from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Any


SCOPES = ("candidate", "search_policy", "context_policy", "evaluator")


@dataclass(frozen=True)
class ImprovementProposal:
    proposal_id: str
    scope: str
    base_revision: str
    changes: tuple[str, ...]
    artifact_hashes: tuple[str, ...]
    holdout_passed: bool
    regressions: int
    resource_ratio: float
    human_reviewed: bool = False
    review_id: str = ""
    approval_artifact: str = ""


@dataclass(frozen=True)
class PromotionDecision:
    accepted: bool
    reason: str
    proposal_id: str
    scope: str


def evaluate_promotion(
    proposal: ImprovementProposal,
    *,
    current_revision: str,
    max_resource_ratio: float = 1.25,
) -> PromotionDecision:
    if proposal.scope not in SCOPES:
        return PromotionDecision(False, "unknown scope", proposal.proposal_id, proposal.scope)
    if proposal.base_revision != current_revision:
        return PromotionDecision(False, "stale base revision", proposal.proposal_id, proposal.scope)
    if not isinstance(proposal.holdout_passed, bool):
        return PromotionDecision(False, "invalid holdout result", proposal.proposal_id, proposal.scope)
    if not proposal.changes or not all(isinstance(item, str) and item.strip() for item in proposal.changes):
        return PromotionDecision(False, "missing change or artifact provenance", proposal.proposal_id, proposal.scope)
    if not proposal.artifact_hashes or not all(isinstance(item, str) and item.strip() for item in proposal.artifact_hashes):
        return PromotionDecision(False, "missing change or artifact provenance", proposal.proposal_id, proposal.scope)
    if not proposal.holdout_passed:
        return PromotionDecision(False, "held-out workload gate failed", proposal.proposal_id, proposal.scope)
    if not isinstance(proposal.regressions, int) or isinstance(proposal.regressions, bool) or proposal.regressions < 0:
        return PromotionDecision(False, "invalid regression count", proposal.proposal_id, proposal.scope)
    if proposal.regressions:
        return PromotionDecision(False, "regression detected", proposal.proposal_id, proposal.scope)
    if not math.isfinite(proposal.resource_ratio) or proposal.resource_ratio < 0:
        return PromotionDecision(False, "invalid resource ratio", proposal.proposal_id, proposal.scope)
    if proposal.resource_ratio > max_resource_ratio:
        return PromotionDecision(False, "resource budget exceeded", proposal.proposal_id, proposal.scope)
    if proposal.scope == "evaluator" and (not proposal.human_reviewed or not proposal.review_id.strip() or not proposal.approval_artifact.strip()):
        return PromotionDecision(False, "evaluator changes require human review and approval evidence", proposal.proposal_id, proposal.scope)
    return PromotionDecision(True, "promotion gates passed", proposal.proposal_id, proposal.scope)
