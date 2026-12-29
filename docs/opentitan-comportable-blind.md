# OpenTitan Comportable IP 盲测

`bench_opentitan_comportable.py` 提供一个离线、可复现的
`alert_handler` Comportable-style adapter。它把 alert aggregation、class
priority、per-class escalation counter 和 cycle protocol 变成一个可执行
contract。这个 runner 是 OpenTitan 接入的 admission 层，结果中的
`ppa_proxy` 是结构代理，`gate-valid` 在真实 RTL 仿真和综合尚未接入时保持
`false`，不会被写成 OpenTitan 的物理 PPA。

## 盲测协议

- 三种方法使用同一个 train contract、随机种子和每代候选预算。
- holdout contract 只在 runner 内部创建。候选 generator 看不到它，也不读取
  其他方法的结果。
- `raw-valid` 检查 contract schema 和结构前置条件。
- `formal-valid` 使用两步 directed basis 的穷举组合和固定随机 trace，比较
  reference 与 candidate 的状态、active class、escalation 和 fatal 输出。
- `gate-valid` 预留给 Icarus/Yosys 或 OpenTitan dvsim 证据。
- `ppa_proxy` 用 alert 数、counter 位宽和 reduction tree 的结构代价估计。

运行命令如下。

```sh
python3 -B experiments/joint_search/discovery/bench_opentitan_comportable.py \
  --budget 4 --generations 2 --seed 24117 \
  --output experiments/joint_search/discovery/evidence/opentitan_comportable_blind.json
python3 -B -m unittest -v experiments/joint_search/discovery/test_opentitan_comportable.py
```

真实 OpenTitan 工具链可用后，下一步是把 `rtl_text` 替换为
`alert_handler` 的生成 RTL，并将 `formal_check` 的通过结果接到
OpenTitan `dvsim`、connectivity FPV、lint 和 gate-level regression。离线
runner 的 evidence 仍可作为工具缺失时的 fallback，不能替代这些签核。
