# BlackParrot 2-core blind benchmark

`bench_blackparrot_2core.py` defines a fixed two-core coherent-tile contract
for a portable MERIDIAN experiment. It contains train workloads for a
coherence store buffer, tiled MatMul and streamed FIR, plus hidden holdouts
for false sharing, a larger MatMul tile and a stride-miss FIR.

The three arms use the same three proposal slots per train workload.

- `single-agent` uses a serial whole-context heuristic.
- `multi-agent` uses isolated `algorithm`, `protocol` and `backend` proposals.
- `random-search` samples the same configuration space from a fixed seed.

The holdout evaluator freezes proposals derived from train records before it
loads the holdout contracts. It does not read another arm's records. Each
candidate records `raw-valid`, `compiler-repaired`, `formal-valid`,
`gate-valid` and `ppa_proxy` fields. `gate-valid` remains false because this
adapter does not silently claim a BlackParrot Verilator, Linux boot or
OpenROAD run.

Run the portable replay with

```sh
python3 -B experiments/joint_search/discovery/bench_blackparrot_2core.py \
  --seed 260217 --budget 3 \
  --output experiments/joint_search/discovery/evidence/blackparrot_2core_blind.json
python3 -B -m unittest -v experiments/joint_search/discovery/test_blackparrot_2core.py
```

The proxy uses a two-core MESI-like/BedRock contract, cache size, associativity,
line size, MSHR count, request queue, arbitration, prefetch and bank count.
It is a deterministic admission and relative PPA proxy. Full BlackParrot
RTL simulation, Linux boot, synthesis and P&R require the external
BlackParrot toolchain and are a separate integration stage.
