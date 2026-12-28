# 开源复杂芯片项目横向实验

本轮调研把 MERIDIAN 放到开源芯片设计生态中对比。取样覆盖后端、SoC 生成器、复杂安全 SoC、Linux 级 CPU、FPGA/ASIC SoC builder 和加速器生态。

## 项目分层

| 项目 | 端到端位置 | 适合 MERIDIAN 的实验 |
|---|---|---|
| [OpenROAD-flow-scripts](https://github.com/The-OpenROAD-Project/OpenROAD-flow-scripts) | Yosys 到 OpenROAD、RCX、KLayout、GDS | 数学分解和调度候选进入相同 RTL-GDS flow，比较真实 QoR |
| [OpenLane 2](https://github.com/efabless/openlane2) | Python flow orchestration，集成 OpenROAD、Yosys、Magic、Netgen、KLayout | 比较不同 flow policy、缓存和失败恢复 |
| [OpenTitan](https://github.com/lowRISC/opentitan) | 复杂 Root of Trust SoC，包含规格、IP、DV、形式化和构建流程 | 测试 contract/evidence agent、形式化归因和安全属性保持 |
| [Chipyard](https://github.com/ucb-bar/chipyard) | Chisel、Rocket/BOOM/CVA6、Gemmini/NVDLA、FireSim、Hammer、FireMarshal | 测试 workload 到 SoC 配置、加速器映射和软件反馈 |
| [CVA6](https://github.com/openhwgroup/cva6) | 可配置 RV32/RV64 Linux 级 CPU | 测试同一 RTL 多配置的跨任务迁移和 PPA 反馈 |
| [LiteX](https://github.com/enjoy-digital/litex) | Python SoC builder、总线、CPU、FPGA/ASIC backend | 测试 DSL/生成器 agent、接口契约和快速模拟 |
| [Gemmini](https://github.com/ucb-bar/gemmini) | Chipyard 中的 systolic-array 矩阵乘加速器生成器 | 直接承接 MERIDIAN 的 MatMul 搜索、数据流和调度实验 |
| [Caravel Harness](https://caravel-harness.readthedocs.io/en/latest/quick-start.html) | 用户项目、pad/harness、GDS 合并 | 测试从 block signoff 到顶层 IO/harness 的闭环 |

ORFS 的官方描述覆盖综合、floorplan、placement、CTS、routing、finishing、GDS 和 DRC/LVS。Chipyard 同时提供 RTL simulation、FireSim、Hammer VLSI flow 和 Linux workload generation。CVA6 的同一 RTL 可以生成从微控制器到 Linux application core 的多个配置。LiteX 则把平台、SoC target、Verilog 生成、约束、BIOS 和 device tree 放进一个 Python builder。

## 当前浅克隆和轻量测试

实验使用浅克隆固定提交，源码存放在 `/private/tmp/meridian_open_projects`，不写入 MERIDIAN 仓库。

| 项目 | commit | 轻量测试 | 结果 |
|---|---|---|---|
| ORFS | `2a86cf5` | `make -n DESIGN_CONFIG=./designs/nangate45/gcd/config.mk synth` | 通过。完整 flow 需要 Linux 工具和 PDK |
| OpenLane 2 | `a7b0e6d` | `python3 -m compileall -q openlane` | 通过。CLI 需要 `cloup` 等依赖 |
| OpenTitan | `92acf52` | `python3 -m compileall -q util hw` | 通过。`make_new_dif.py --help` 还需要 `hjson` |
| Chipyard | `a7946ed` | `git diff --check` | 通过。完整 Chisel/Scala/FireSim 需要额外工具链 |
| CVA6 | `bc70d82` | `python3 -m compileall -q core util` | 通过。完整仿真需要 `uv`、Verilator 或商业 simulator |
| LiteX | `71ac211` | `python3 -m compileall -q litex` 与 `litex_setup.py --help` | 通过 |

这些结果是源码和入口兼容性测试。它们没有被写成 Linux kernel 或完整 P&R 已通过。OpenROAD 和 OpenLane 的重型运行需要 Linux、PDK、工具版本和独立工作目录。

## MERIDIAN 应该如何接入

```text
workload / security contract
          ↓
project adapter
  ORFS / OpenLane / Chipyard / OpenTitan / CVA6 / LiteX
          ↓
single-agent or multi-agent proposal
          ↓
typed IR → bit-vector → RTL/formal → simulator
          ↓
proxy Pareto and RTL fingerprint dedup
          ↓
only frontier candidates enter synthesis / P&R
          ↓
STA / RCX / DRC / LVS / power / software replay
          ↓
holdout promotion and RSI ledger
```

不同项目需要不同 adapter。ORFS/OpenLane adapter 负责 RTL、SDC、LIB/LEF、flow config 和结果解析。Chipyard adapter 负责 Chisel config、FIRRTL/Verilog、software workload 和 Hammer。OpenTitan adapter 负责 IP spec、DV target、formal/lint/regression 证据。CVA6 adapter 负责 target config、ISA profile、Linux/Zephyr workload 和仿真。LiteX adapter 负责 Python target、平台约束、CSR/device tree 和 Verilator/FPGA backend。

## Single-agent 与 multi-agent 的芯片实验

当前回放在 6 个 MatMul、FIR、Conv2D 任务上做两代迭代，使用相同的 3 个 proposal 槽和 1 个 critic audit。结果写在 [`multi_agent_rsi_replay.json`](../experiments/joint_search/discovery/evidence/multi_agent_rsi_replay.json)。

| 模式 | 候选 | raw-valid | unique RTL | critic | 总上下文 | 单 agent 最大上下文 | 预 P&R 时间 |
|---|---:|---:|---:|---:|---:|---:|---:|
| single-agent | 36 | 36 | 21 | 12/12 | 288 KB | 24 KB | 约 1.36 s |
| multi-agent | 36 | 36 | 21 | 12/12 | 288 KB | 8 KB | 约 2.04 s |

多智能体在这个小任务上没有质量提升，原因是 admission 很快，进程隔离开销超过并行收益。它把单个 agent 的上下文峰值降到三分之一。这个结果支持按任务规模路由，而不是默认启用多智能体。

## 下一组真实后端实验

1. 在 ORFS 的 Nangate45 `gcd` 和 `ibex` 上用同一 RTL 运行 single-agent、multi-agent 和随机搜索。
2. 在 Chipyard 的 Gemmini 小矩阵配置上迁移 MERIDIAN 的 MatMul 分解和调度规则。
3. 在 OpenTitan 的一个 Comportable IP 上只做规格、lint、formal 和仿真，不直接改安全属性。
4. 在 CVA6 的两个 target config 上做相同 workload，观察配置迁移和 PPA 变化。
5. 把 RTL fingerprint 和 proxy Pareto 放在 P&R 前，只对每题 1–2 个 frontier candidate 做后端。
6. 用固定 Linux runner 记录工具版本和结果哈希。P&R、RCX、DRC/LVS 和功耗数据保持在独立 job，避免多 agent 争抢同一 ODB。
