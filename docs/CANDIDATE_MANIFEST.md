# CandidateManifest

`experiments/joint_search/discovery/candidate_manifest.py` is the common
provenance and status layer for arithmetic candidates and complete RTL tops.
The builder `build_candidate_manifests.py` imports the committed MatMul, FIR,
Conv2D, Ibex, Chipyard and BlackParrot evidence into one collection at
`experiments/joint_search/discovery/evidence/candidate_manifests.json`.
The machine-readable schema is in
`experiments/joint_search/discovery/candidate_manifest.schema.json`.

## Status model

`raw_valid` and `compiler_repaired` describe proposal provenance. They do not
decide implementation promotion. The ordered gates are

```text
typed_ir_valid
bitvector_proof_valid
sequential_equivalence_valid
rtl_valid
gate_valid
clock_constraint_valid
sta_valid
timing_met
route_valid
pnr_valid
drc_valid
antenna_valid
lvs_valid
psm_valid
ir_em_valid
pvt_sta_valid
workload_valid
dft_valid
package_io_valid
```

Each field accepts `true`, `false` or `null`. `null` means the evidence is
missing. It never promotes to a pass. `gate_report` preserves the declared
value and the effective value after earlier failures, which makes a blocked
candidate auditable without deleting later observations.

Qualification profiles keep research PPA and tapeout signoff separate

- `research_rtl` checks Typed IR and RTL
- `unit_ppa` checks mapped gate, timing and route evidence
- `full_top_physical` adds DRC, antenna and LVS
- `full_top_signoff` adds PSM, IR/EM, PVT STA, DFT and package IO
- `system_workload` requires a deterministic workload trace

## Metric units

Metric names carry units. Examples include `stdcell_area_um2`,
`clock_period_ns`, `fmax_hz`, `power_total_w`, `power_total_mw`,
`energy_per_output_pj`, `wirelength_um` and `ir_drop_worst_v`. Legacy keys
such as `area`, `period`, `wire`, `test_energy` and `max_mhz` are normalized by
the builder. Unknown project-specific values are retained under `extra`.

## Rebuild and test

```bash
cd experiments/joint_search/discovery
PYTHONPATH=. python3 build_candidate_manifests.py
PYTHONPATH=. python3 -m unittest -v test_candidate_manifest.py
```

The collection is an evidence index. It does not create missing physical or
Linux artifacts and it does not turn proxy PPA into signoff PPA.
