# Closed-loop workload iteration

`auto_iterate.py` is the first executable version of the formal admission and
PPA feedback loop. It uses three workloads whose shapes are absent from the
archived discovery tasks

| Workload | Shape |
| --- | --- |
| MatMul | 2 x 4 x 5 |
| FIR | frame 27, taps 9 |
| Conv2D | image 7 x 7, kernel 3 x 2 |

For each workload the runner performs a direct baseline, one theory-guided
candidate, two seeded random candidates and one normalized PPA feedback
mutation. Every
candidate is admitted in this order

1. The raw structured spec is checked without repair.
2. Typed IR records the signed numeric and stream contract.
3. The fixed-width range proof rejects narrowed nodes and products.
4. RTL equivalence and the workload-specific proof run.
5. Only an admitted candidate enters synthesis, routing, timing and gate-level activity measurement.
6. The candidate cost is the geometric mean of area, independent test energy and post-route period normalized to the direct baseline.
7. The feedback controller mutates one schedule or decomposition knob using the largest normalized PPA pressure.

The compact result is in [evidence/auto_iteration.json](evidence/auto_iteration.json). The archived JSON also keeps the first diagnostic feedback pass. After checking that the controller must use normalized PPA ratios, `feedback_normalized` was rerun for all three workloads. The final comparison uses the normalized pass and the best feasible candidate.

| Workload | Theory cost | Best random | Best closed loop | Winner | Cycles / lower bound |
| --- | ---: | ---: | ---: | --- | ---: |
| MatMul 2 x 4 x 5 | 0.9837 | 1.0078 | 0.9837 | theory | 38 / 33 |
| FIR 27 x 9 | 0.8098 | 0.9029 | 0.8098 | theory and feedback tie | 27 / 27 |
| Conv2D 7 x 7 x 3 x 2 | 0.9268 | 0.9533 | 0.9266 | feedback | 49 / 49 |

The random column is the best of two independent candidates for that task. One
malformed candidate per workload was rejected at raw admission and never
entered P&R. All admitted candidates per workload reached RTL and gate
validity in this run. No compiler repair was used, which keeps this round a
clean test of the admission gate and feedback controller.

The theory reference is an algorithmic floor for protocol cycles, result width
and arithmetic work. It is not a physical PPA theorem. The MatMul best design
uses 38 cycles against a 33-cycle causal lower bound. FIR and Conv2D reach the
streaming cycle floor. At 200 MHz the measured throughput ratio to the cycle
ceiling is 33/38 for MatMul and 1.0 for the two linear workloads.

The current round uses deterministic compiler-generated proposals so the loop
can be audited without an LLM. An LLM can supply the structured raw spec at the
same admission boundary. Its raw-valid and compiler-repaired outcomes can then
be compared with the seeded random control under the same P&R budget.

The experiment is one seed and three workloads. It supports a mechanism claim
about the loop and does not establish a generalization or statistical claim.
