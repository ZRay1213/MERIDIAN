# Formal and backend optimization loop

MERIDIAN should treat a hardware candidate as a sequence of independently
checked obligations. A low PPA number is never promoted if an earlier
obligation is missing.

## Candidate state

The existing `status.py` records the model-facing states
`raw-valid`, `compiler-repaired`, `rtl-valid`, `gate-valid` and `ppa-win`.
The backend ledger extends the same candidate with the following gates

| gate | evidence | promotion rule |
| --- | --- | --- |
| typed-ir-valid | serialized TypedIR with widths, signedness, shape and stream protocol | every arithmetic and memory node has a declared type |
| bitvector-proof-valid | SMT bit-vector proof certificate | no overflow, truncation or address alias counterexample |
| sequential-equivalence-valid | RTL miter or cycle-accurate reference proof | reset, stall and output-valid traces agree |
| gate-valid | Yosys `check -assert` and mapped-cell netlist | no unmapped `$lut`, `$mem` or blackbox other than declared macros |
| clock-constraint-valid | SDC loads without missing-clock warnings | generated clock ports and I/O delays are present |
| sta-valid | post-route timing report | WNS/TNS and unconstrained endpoints are recorded |
| pnr-valid | checkpointed placement, CTS and detailed route | the route completed under the same budget |
| drc/lvs/psm-valid | KLayout/OpenROAD/Netgen reports | each report is independently clean |
| workload-valid | deterministic simulation trace | the requested boot or workload completes |
| ppa-win | normalized area, timing and power | beats the frozen baseline at the same budget |

`compiler-repaired` is retained as provenance. A repair can be safe, yet it
cannot be reported as a raw model success. The promotion state is the first
failed gate in the ordered list.

## Context as a constraint object

Every search episode should carry one immutable context object. It includes
the target technology, clock port and period, I/O delay, utilization and route
budget, macro LEF/Liberty/GDS/CDL paths, power-net names, macro pin polarity,
reset and stall protocol, workload shape and the allowed compiler repair set.
The same context is passed to synthesis, formal checking and physical design.
This prevents a candidate from receiving a PPA score under a different SRAM,
clock or power-grid assumption.

## Mathematical decomposition loop

1. Parse the workload into TypedIR. Infer range bounds and the minimum safe
   signed intermediate width.
2. Generate a decomposition and schedule. Candidate rewrites include adder
   tree shape, Horner or transposed FIR form, convolution tiling, banking and
   retiming. The rewrite must preserve the TypedIR protocol.
3. Prove each arithmetic identity over fixed-width bit-vectors. Prove memory
   addresses are in range and that bank-select bits do not alias.
4. Generate RTL and run raw syntax, compiler and sequential-equivalence gates.
5. Map to the target library and reject any unmapped cell or undeclared macro.
6. Run placement, CTS, route and signoff checks with the immutable context.
7. Feed PPA and violation classes back to the search policy. A congestion or
   timing violation changes the next decomposition or banking choice, while a
   proof failure rejects the candidate immediately.
8. Promote only a candidate with a certificate bundle. The bundle contains
   TypedIR, proof hashes, RTL hash, gate report, SDC, route checkpoint, DRC,
   LVS, PSM and workload trace.

## What the current SmallBoom replay proves

The bounded replay generated the full SmallBoom `ChipTop`, mapped a valid gate
netlist and placed 80 real Sky130 SRAM macro instances. It did not prove the
full SRAM capacity or any post-route property. The guest ran out of practical
memory during placement and had no Linux payload. Its status therefore stops
at `macro-place-valid` and cannot enter the PPA leaderboard.

The next useful experiment is a two-level sweep. First run the complete core
with one cache bank and a reduced scratchpad to obtain route and STA feedback.
Then increase bank count while keeping the same clock, utilization, macro
views and search budget. This isolates the mathematical banking decision from
guest capacity and makes the feedback suitable for automated optimization.
