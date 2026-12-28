# MERIDIAN 端到端芯片设计流程

MERIDIAN 的核心对象是一条从工作负载到可检查版图的证据链。输入是可执行的 workload、内存语义和部分硬件契约。系统学习或固定状态规则，生成程序、RTL 和观察器，再把同一批程序带到综合、布局布线、寄生提取、时序、功耗估计、门级回放和版图连通性检查。

## 一条主流程

```text
workload + contract
        ↓
spec discovery / executable model
        ↓
program + typed IR + RTL + monitor
        ↓
simulation → bounded formal → mapped netlist replay
        ↓
floorplan → CTS → global/detail route → RCX
        ↓
STA + electrical checks + power estimate + LVS/DRC
        ↓
PPA feedback and a new candidate
```

仓库中的主入口仍然是

```text
phys/examples/mixed.json
  → phys/discover.py
  → phys/frontend.py
  → native/pipeline.py
  → native/flow.tcl
  → native/devices.py / native/lvs.py
  → native/qualify.py
```

LLM 规则发现和 Typed IR 位于 `experiments/joint_search/discovery/`。它们是候选生成与形式化准入层，不能替代后端的真实网表、寄生和版图证据。

## 当前已经闭合的部分

- 受限的 signed INT8 dot、MatMul、Conv2D 和 FIR 归约可以生成程序、RTL 和预期结果。
- PicoRV32 与 Ibex 的已归档程序回放有逐项输出匹配记录。
- Typed IR、位向量范围检查、组合关系检查和 bounded sequential equivalence 已有入口与负例。
- 映射网表、后布线 SPEF、单角 setup/hold、活动功耗估计、门级程序回放、LVS 与独立 GDS 规则检查都有归档证据。
- OpenLayout 与现有物理反馈脚本会保留候选、修复动作、哈希和未解决违规，`verify.py` 与 `verify_openlayout.py` 可以离线审计这些记录。

## 目前的真实边界

当前整机证据可以支持“研究流跑通”和“具体配置在给定约束下完成了后布线与连通性检查”。它还不能支持 tapeout signoff。已知缺口包括

1. 最终整机仍有电容或转换时间违规，独立 GDS 仍有天线标记。
2. STA 目前是单角记录，没有版本化的多电压多工艺角签核。
3. 电源网格连通性有记录，IR drop 和 EM signoff 尚未形成报告。
4. 门级程序回放存在，SDF 标注时序回放尚未作为独立准入条件。
5. 没有 scan、ATPG、测试时钟和覆盖率证据。
6. 没有真实 IO、ESD、pad ring、封装、键合和板级约束。

这些状态由 `python3 tools/signoff_audit.py` 从仓库现有证据生成 [signoff-status.md](signoff-status.md) 和 `results/signoff_audit.json`。审计只读取证据，不把邻近结果推断为通过。

## 下一步的闭环顺序

1. 固定目标工艺、库版本、时钟和 PVT 矩阵，把每个角的 SDC、LIB、网表和 SPEF 哈希写入 manifest。
2. 先修复电容、转换时间和天线，再对同一份 GDS 重跑 RCX、STA、LVS 和门级 SDF 回放。
3. 建立 PDN 约束，输出 IR drop、EM 和电源网络连通性报告。
4. 加入 scan/ATPG 与测试模式，区分功能时序和测试时序。
5. 在 IO 与封装确定后补 pad、ESD、package 和顶层电源完整性检查。
6. 最后冻结 RTL、工具、PDK、脚本和证据清单，生成带哈希的 release manifest。

## 运行入口

```bash
python3 verify.py
python3 verify_openlayout.py
python3 tools/signoff_audit.py
python3 -m unittest -v tests.test_signoff_audit
```
