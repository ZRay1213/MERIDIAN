# Hard-case blind suite

`bench_hard_blind_suite.py` runs three independent MERIDIAN adapters with one
seed and one candidate budget. The adapters are OpenTitan Comportable-style
`alert_handler`, Chipyard SmallBoom plus Gemmini-like MatMul, and a BlackParrot
two-core coherent tile.

The three arms are `single-agent`, `multi-agent` and `random-search`. Each
adapter owns its train/holdout split. Holdout contracts are loaded only after
the proposals are frozen. No arm reads another arm's output. The suite checks
these properties in `blind_checks` and refuses to describe proxy results as
physical signoff.

Run the portable blind replay with

```sh
python3 -B experiments/joint_search/discovery/bench_hard_blind_suite.py \
  --seed 20261229 --budget 3 --generations 1 \
  --output experiments/joint_search/discovery/evidence/hard_blind_suite.json
python3 -B -m unittest -v \
  experiments/joint_search/discovery/test_hard_blind_suite.py
```

The current host is macOS. The suite records `full_linux_eda_runner=false`.
`gate-valid` stays false for all three adapters until generated RTL, gate
simulation, and physical connectivity evidence are available from the real
OpenTitan, Chipyard or BlackParrot toolchains. `proxy_gate_valid` and
`ppa_proxy` remain adapter-level diagnostics.
