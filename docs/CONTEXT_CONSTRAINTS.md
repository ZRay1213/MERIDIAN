# Context to backend constraints

`experiments/joint_search/discovery/context_constraints.py` is the single projection from workload context to backend constraints.

The contract carries the operation and shape, top and clock/reset names, clock period, maximum delay, area and power budgets, PDK label, sequential-equivalence mode, and an emitted SDC fragment. Time is stored in picoseconds, area in square micrometres, and power in microwatts.

The projection rejects a delay larger than the clock period before synthesis. `artifacts/Meridian-Context-Constraints.lean` checks the same field projection and proves the structural validity and invalid-delay rejection lemmas. The Lean artifact checks the mathematical contract. It does not certify gate count, placement, routing, timing signoff, or power.

Run the local check with

```text
/Users/zhangrui/.elan/toolchains/leanprover--lean4---v4.33.1/bin/lean artifacts/Meridian-Context-Constraints.lean
python3 -m unittest experiments/joint_search/discovery/test_context_constraints.py
```
