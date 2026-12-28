import tempfile
import unittest
import math
from pathlib import Path

try:
    from .context_store import ContextStore
    from .rsi_gate import ImprovementProposal, evaluate_promotion
    from .search_policy import Candidate, ParetoArchive, SearchBudget, SearchScheduler
except ImportError:
    from context_store import ContextStore
    from rsi_gate import ImprovementProposal, evaluate_promotion
    from search_policy import Candidate, ParetoArchive, SearchBudget, SearchScheduler


class ContextTests(unittest.TestCase):
    def test_packet_is_bounded_and_rooted(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "spec.json").write_text("{" + "x" * 200 + "}")
            (root / "counterexample.log").write_text("counterexample")
            store = ContextStore(root)
            ref = store.register("spec.json", kind="spec", tags=("contract", "fir"), priority=1)
            high = store.register("counterexample.log", kind="counterexample", tags=("fir",), priority=5)
            packet = store.packet(
                task_id="f1",
                objective="minimize area",
                contract_digest="contract-hash",
                refs=[ref, high],
                budget={"model_calls": 2},
                max_bytes=40,
            )
            self.assertEqual(packet.references[0].sha256, high.sha256)
            self.assertIn(high.ref_id, packet.loaded)
            self.assertLessEqual(sum(len(text.encode("utf-8")) for text in packet.loaded.values()), 40)
            with self.assertRaises(ValueError):
                store.register(root.parent / "outside", kind="other")


class SearchTests(unittest.TestCase):
    def test_budget_and_pareto_frontier(self):
        budget = SearchBudget(2, 1, 10)
        self.assertTrue(budget.reserve(model_calls=1, backend_runs=1, wall_seconds=4))
        self.assertFalse(budget.reserve(backend_runs=1))
        archive = ParetoArchive()
        archive.add(Candidate("bad", "backend", "rtl-valid", {"area": 0.1, "energy": 0.1, "period": 0.1}, False))
        archive.add(Candidate("a", "algorithm", "gate-valid", {"area": 2, "energy": 2, "period": 2}, True))
        archive.add(Candidate("b", "schedule", "gate-valid", {"area": 1, "energy": 2, "period": 2}, True))
        self.assertEqual([item.candidate_id for item in archive.frontier()], ["b"])

    def test_scheduler_explores_each_role(self):
        scheduler = SearchScheduler()
        choices = []
        for _ in range(3):
            role = scheduler.choose()
            choices.append(role)
            scheduler.record(role, 0.0)
        self.assertEqual(choices, ["algorithm", "schedule", "backend"])
        self.assertEqual(scheduler.choose_audit(), "critic")
        scheduler.record("critic", 0.0)
        scheduler.record("algorithm", 0.2)
        self.assertEqual(scheduler.snapshot()["algorithm"], [0.0, 0.2])


class RSITests(unittest.TestCase):
    def test_evaluator_change_requires_review(self):
        proposal = ImprovementProposal("p1", "evaluator", "r1", ("change scorer",), ("sha",), True, 0, 1.0)
        decision = evaluate_promotion(proposal, current_revision="r1")
        self.assertFalse(decision.accepted)
        self.assertIn("human review", decision.reason)

    def test_candidate_promotion_requires_holdout(self):
        proposal = ImprovementProposal("p2", "candidate", "r1", ("new rtl",), ("sha",), False, 0, 1.0)
        self.assertFalse(evaluate_promotion(proposal, current_revision="r1").accepted)

    def test_promotion_rejects_invalid_provenance_and_budget(self):
        base = dict(
            proposal_id="p3",
            scope="candidate",
            base_revision="r1",
            changes=("new rtl",),
            artifact_hashes=("sha",),
            holdout_passed=True,
            regressions=0,
            resource_ratio=1.0,
        )
        for update in ({"changes": ("",)}, {"resource_ratio": math.nan}, {"resource_ratio": -1}, {"regressions": -1}):
            proposal = ImprovementProposal(**{**base, **update})
            self.assertFalse(evaluate_promotion(proposal, current_revision="r1").accepted)

    def test_evaluator_requires_review_record(self):
        base = dict(
            proposal_id="p4",
            scope="evaluator",
            base_revision="r1",
            changes=("new evaluator",),
            artifact_hashes=("sha",),
            holdout_passed=True,
            regressions=0,
            resource_ratio=1.0,
            human_reviewed=True,
        )
        self.assertFalse(evaluate_promotion(ImprovementProposal(**base), current_revision="r1").accepted)
        accepted = ImprovementProposal(**{**base, "review_id": "review-1", "approval_artifact": "approval-sha"})
        self.assertTrue(evaluate_promotion(accepted, current_revision="r1").accepted)


if __name__ == "__main__":
    unittest.main()
