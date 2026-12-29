"""Run the three hard-case adapters under one blind, equal-budget protocol.

Each adapter owns its train/holdout split and candidate generator.  This
orchestrator only passes a seed and a budget, then stores the returned evidence
without exposing one policy's records to another policy.  The adapters are
portable pre-P&R fallbacks, so the suite never upgrades a proxy gate or proxy
PPA value into a physical signoff claim.
"""

from __future__ import annotations

import argparse
import json
import platform
import sys
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import bench_blackparrot_2core as blackparrot  # noqa: E402
import bench_opentitan_comportable as opentitan  # noqa: E402
import chipyard_gemmini_bench as chipyard  # noqa: E402


def run(*, seed: int = 20261229, budget: int = 3, generations: int = 1) -> dict[str, Any]:
    """Run all adapters with one shared seed and equal per-task budget."""
    budget = max(1, int(budget))
    generations = max(1, int(generations))
    ot_report = opentitan.run(ROOT, generations=generations, budget=budget, seed=seed + 11)
    cy_report = chipyard.run(
        ROOT / "chipyard_gemmini_manifest.json", budget=budget, seed=seed + 23
    )
    bp_report = blackparrot.run(ROOT, generations=generations, seed=seed + 37, budget=budget)

    blind_checks = {
        "opentitan_holdout_hidden": bool(
            ot_report["blind_eval"]["holdout_contract_hidden_from_generators"]
        ),
        "opentitan_cross_policy_isolation": bool(
            ot_report["blind_eval"]["candidate_generators_do_not_read_other_method_outputs"]
        ),
        "chipyard_cross_policy_isolation": not bool(
            cy_report["blind"]["cross_policy_results_visible"]
        ),
        "blackparrot_holdout_hidden": bool(
            bp_report["blind_eval"]["holdout_hidden_from_proposers"]
        ),
        "blackparrot_cross_policy_isolation": bool(
            not bp_report["blind_eval"]["methods_read_other_results"]
        ),
    }
    physical_claims = {
        "opentitan_physical_ppa": bool(ot_report.get("physical_ppa_claim", False)),
        "chipyard_full_flow": bool(cy_report.get("chipyard_full_flow_executed", False)),
        "chipyard_physical_ppa": bool(cy_report.get("physical_ppa_claim", False)),
        "blackparrot_openroad": bool(bp_report.get("openroad_runs", 0)),
        "blackparrot_physical_ppa": bool(bp_report.get("physical_ppa_claim", False)),
    }
    return {
        "schema": 1,
        "benchmark": "meridian-hard-case-blind-suite",
        "protocol": {
            "shared_seed": seed,
            "equal_candidate_budget_per_task": budget,
            "generations": generations,
            "methods": ["single-agent", "multi-agent", "random-search"],
            "holdout_evaluated_after_proposals": True,
        },
        "environment": {
            "python": platform.python_version(),
            "platform": platform.platform(),
            "full_linux_eda_runner": False,
        },
        "blind_checks": blind_checks,
        "all_blind_checks_pass": all(blind_checks.values()),
        "physical_claims": physical_claims,
        "physical_claims_all_false": not any(physical_claims.values()),
        "projects": {
            "opentitan_comportable": ot_report,
            "chipyard_smallboom_gemmini": cy_report,
            "blackparrot_2core": bp_report,
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--seed", type=int, default=20261229)
    parser.add_argument("--budget", type=int, default=3)
    parser.add_argument("--generations", type=int, default=1)
    parser.add_argument(
        "--output", type=Path, default=ROOT / "evidence" / "hard_blind_suite.json"
    )
    args = parser.parse_args()
    report = run(seed=args.seed, budget=args.budget, generations=args.generations)
    if args.output.is_absolute():
        target = args.output
    elif args.output.parts[:3] == ("experiments", "joint_search", "discovery"):
        # Permit the documented command to run from the repository root.
        target = Path.cwd() / args.output
    else:
        target = ROOT / args.output
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({"blind": report["all_blind_checks_pass"], "physical_claims": report["physical_claims"]}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
