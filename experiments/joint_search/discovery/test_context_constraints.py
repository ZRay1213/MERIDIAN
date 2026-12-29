import json
import subprocess
import unittest
from pathlib import Path

try:
    from .context_constraints import DesignContext, context_to_constraint, validate_constraint
except ImportError:
    from context_constraints import DesignContext, context_to_constraint, validate_constraint


ROOT = Path(__file__).resolve().parents[3]


class ContextConstraintTests(unittest.TestCase):
    def setUp(self):
        self.context = DesignContext(
            project="chipyard",
            task_id="smallboom_mm16",
            op="matmul",
            shape=(16, 16, 16),
            top="TestDriver",
            clock_period_ps=2000,
            max_delay_ps=1800,
            area_budget_um2=100000,
            power_budget_uw=50000,
            pdk="sky130A",
        )

    def test_projection_is_deterministic_and_units_are_explicit(self):
        contract = context_to_constraint(self.context)
        self.assertEqual(contract.clock_period_ps, 2000)
        self.assertEqual(contract.max_delay_ps, 1800)
        self.assertEqual(contract.synthesis["units"]["time"], "ps")
        self.assertEqual(contract.synthesis["units"]["area"], "um2")
        self.assertEqual(validate_constraint(contract), [])
        self.assertEqual(contract.digest(), context_to_constraint(self.context).digest())
        self.assertIn("create_clock", contract.sdc)

    def test_delay_above_clock_is_rejected(self):
        bad = DesignContext(
            project="chipyard", task_id="bad", op="fir", shape=(16, 3), top="Top",
            clock_period_ps=1000, max_delay_ps=1001,
        )
        with self.assertRaises(ValueError):
            context_to_constraint(bad)

    def test_lean_projection_file_checks_when_toolchain_is_available(self):
        lean = Path.home() / ".elan/toolchains/leanprover--lean4---v4.33.1/bin/lean"
        if not lean.exists():
            self.skipTest("Lean toolchain is not installed")
        result = subprocess.run(
            [str(lean), str(ROOT / "artifacts/Meridian-Context-Constraints.lean")],
            capture_output=True, text=True, check=False,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)


if __name__ == "__main__":
    unittest.main()
