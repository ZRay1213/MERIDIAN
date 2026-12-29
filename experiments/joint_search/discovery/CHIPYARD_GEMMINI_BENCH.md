# Chipyard SmallBoom + Gemmini blind benchmark

This benchmark evaluates three search policies under one frozen contract.

* `single-agent` mutates one theory-guided configuration stream.
* `multi-agent` interleaves isolated algorithm, schedule and backend streams.
* `random-search` samples the same number of configurations from a fixed seed.

The contract is in `chipyard_gemmini_manifest.json`. Every candidate is checked
with the same scratchpad, mesh and DMA constraints, then runs an integer blocked
MatMul reference. The reported `ppa_proxy` is a deterministic structural proxy
for area, period and energy. It is not a Chipyard or OpenROAD PPA result.

```bash
python3 experiments/joint_search/discovery/chipyard_gemmini_bench.py \
  --budget 12 --seed 20261229 \
  --output experiments/joint_search/discovery/evidence/chipyard_gemmini_blind.json
```

The result records `raw_valid`, `formal_valid`, `gate_valid`, `ppa_proxy` and
`holdout`. `formal_valid` and `proxy_gate_valid` are the executable integer
equivalence checks in this fallback runner. `gate_valid` remains false until
generated RTL, gate simulation and physical connectivity evidence are
available from Chipyard/OpenROAD. A future Linux job can replace the fallback
evaluator with Chisel/FIRRTL, Verilator, Yosys and OpenROAD while preserving
the manifest and blind policy interface. The runner does not read other
policy results.
