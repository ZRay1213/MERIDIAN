# Meridian

Meridian studies whether a workload, an executable memory model and a partial hardware contract are enough to generate and check stateful RTL without a complete reference implementation.

本实验从有符号 INT8 的 dot、matmul、conv2d 和 FIR 任务出发，生成程序镜像、内存契约、监视器及计算与存储联合 RTL。在同一批镜像上检查 PicoRV32、乘法器、AXI、两项 FIFO 和 512 B 存储的实际程序输出。物理实现使用原生 OpenROAD、Nangate45、OpenRCX、OpenSTA 和 KLayout。

[实验报告](docs/Meridian-ASIC.pdf) · [测量表](docs/Meridian-ASIC-Results.csv) · [复现说明](docs/reproduction.md) · [端到端流程](docs/end-to-end.md) · [开源芯片项目矩阵](docs/open-source-chip-design-matrix.md) · [Signoff 状态](docs/signoff-status.md) · [实验记录](results/)

## LLM 提案、形式验证和后端反馈

[单任务优化与复现](experiments/joint_search/discovery/README.md) · [高难案例盲测](docs/hard-blind-suite.md) · [Typed IR 和形式化入口](experiments/joint_search/discovery/TYPED_IR.md) · [自动迭代闭环](experiments/joint_search/discovery/AUTO_ITERATION.md) · [Context/Search/RSI 设计](docs/context-search-rsi.md) · [14 题同预算对照](experiments/joint_search/discovery/RESULTS.md) · [独立矩阵分解探索](experiments/joint_search/discovery/explore/README.md) · [3584 维投影门级验证](experiments/joint_search/discovery/DEPLOYMENT.md)

[统一 CandidateManifest 和状态门控](docs/CANDIDATE_MANIFEST.md) · [统一证据索引](experiments/joint_search/discovery/evidence/candidate_manifests.json)

本地 Qwen2.5-Coder 在 MatMul 和 FIR 上提案，再把冻结的规则迁移到新形状及首次加入的 Conv2D。全组没有显示稳定优势。事后从 FIR 和卷积中提取的等幅系数归约原语，在两个额外算例上较各自完整模板库降低 9.95% 和 9.48% 的综合代价。

## MatMul 与 FIR 联合搜索

[生成器和八题对照](experiments/joint_search/README.md) · [逐题结果](experiments/joint_search/evidence/summary.csv) · [从已验证电路提取可复用规则](experiments/joint_search/RESEARCH.md)

独立计算单元在相同接口和时序约束下联合搜索算术结构、寄存器调度、放置和布线参数。三组 FIR 超过各自旧库最优，四组 MatMul 没有超过。完整反馈相对同预算随机搜索的综合代价平均低 1.20%，尚未显示稳定优势。

## OpenLayout 布线对照 · 2026-12-21

[整体框架图](docs/Meridian-framework-overview.svg) · [图文报告](docs/Meridian-OpenLayout.pdf) · [复现与边界](docs/openlayout.md) · [逐配置测量](results/openlayout/metrics.csv) · [证据压缩包](artifacts/openlayout/)

### 默认配置的布线后实测

| 架构 | 单元面积 µm² | 线长 µm | 建立 / 保持 ps | 独立 DRC | LVS | 电容 / 转换时间超限 | 功耗 mW | 批次能量 µJ |
|---|---:|---:|---:|---:|---|---:|---:|---:|
| 原版 | 66,174 | 1,026,707 | 2199.434 / 79.146 | 7 | 通过 | 190 / 1 | 17.666 | 1.641 |
| 面积版 | 55,692 | 891,773 | 2230.998 / 71.312 | 4 | 通过 | 181 / 0 | 14.984 | 4.020 |

两版末轮详细布线违规均为 0，门级程序各 32/32 通过。独立 KLayout 在原版和面积版分别找到 7 个和 4 个天线标记。改线分支重新生成 GDS、提取寄生参数、复查 DRC 和分层 LVS，两版规则标记都降到 0，仍分别有 191 和 181 条电气违规。另一个分支在固定原 SPEF 下评估驱动替换。**目前没有同一份整机版图通过全部物理约束。** 见[分支记录](results/openlayout/feedback.csv)和[对照方法](docs/openlayout.md)。功耗由 5 ns 时钟下的有效执行周期和引脚活动估计。

### 全局布线阶段的参数比较

两版整机均在原生 OpenROAD 上测试了 OpenLayout 的布线配置。固定各自的网表、布局和时钟树，观察重布后的最大电容限制。定点分支每轮只提高超限驱动单元的驱动强度，在同一版设计内保持逻辑功能和连接不变。

| 整机 | Meridian | OpenLayout 默认 | 定点修复后的超限序列 | 默认 → 定点修复面积 µm² | 独立门级程序 |
|---|---:|---:|---|---:|---:|
| 原版 | 34 | 12 | 11 → 11 → 4 → 3 → 4 → 1 → 0 | 66,174 → 66,190 | 32/32 |
| 面积版 | 45 | 24 | 7 → 7 → 5 → 4 → 0 | 55,692 → 55,709 | 32/32 |

首次探索给定 6 轮。原版第 6 轮尚有一处超限，追加的第 7 轮消除了这处超限。另一条分支使用 20% 的电容裕量。原版直接降至 0 个超限，面积版需要再调整两个驱动单元。定点分支在相同检验阈值下分别节省 628 和 522 µm²。以上都是全局布线估计。整机详细布线跟踪默认配置，不能将多条分支的结果拼成一次完整通过。

控制器完成了两份布线后网表相对 RTL 的状态转移证明和错误接线反例。INT8 乘法器的 7 个配置均通过提取后时序、独立 DRC、分层 LVS 和 65,536 对有符号输入穷举。执行 python3 verify_openlayout.py 可以离线核对压缩包、原始报告和测量表。

## 2026-12-18 历史记录

**2026-12-18 17:37（UTC+8）按要求停止实验。** 两版整机均完成时钟树、全局布线、引脚接入和轨道分配。原版在首轮详细布线 20% 时记录 0 个临时标记，面积版在 30% 时记录 4,959 个临时标记。两者都不是最终 DRC。关闭隔离虚拟机时未导出中途 ODB，重跑需从输入网表开始。见[截止状态](results/stop.json)、[原版日志](results/full/console.log)、[面积版日志](results/cost/console.log)及[全部实验档案](artifacts/README.md)。

原版和面积版在全局布线后的估计 setup / hold 余量分别为 +2.195 / +0.078 ns 和 +2.233 / +0.082 ns。整机 SPEF、布线后时序和版图检查均未生成。以下完成的闭环覆盖独立乘法器及整机前端。

| 整机架构 | 映射面积 µm² | 执行周期 | RTL 和映射门级匹配 |
|---|---:|---:|---:|
| 原版 | 62,573.57 | 18,582 | 32/32 |
| 缓存旁路、单读口 | 52,553.62 | 53,654 | 32/32 |
| 逐位乘法 | 62,042.11 | 22,182 | 32/32 |
| 预寄存加数 | 62,415.30 | 22,182 | 32/32 |

面积版由 58,000 µm² 的实验上限触发。原始存储语义限定为直接可见模型 A。两种乘法修复在 0.62 ns 的独立压力实验中选择，整机保持 5 ns 约束。每个程序重新加载的 128 拍不计入执行周期。

| 独立乘法器 | 完成延迟 | 布线后 setup / hold | KLayout DRC | 分层 LVS |
|---|---:|---:|---:|---|
| 并行，填充修复后 | 1 拍 | −390.72 / +57.90 ps | 0 | 通过 |
| 逐位 | 9 拍 | +4.03 / +54.24 ps | 0 | 通过 |
| 预寄存加数 | 9 拍 | +65.95 / +49.76 ps | 0 | 通过 |

[失败样本](results/parallel/result/final.drc.json)保留了路由器未检出的 WELL.4。[修复记录](results/parallel-eco/lineage.json)检查替换异常填充单元前后信号与电源连接不变。三版布线后网表分别用全部 65,536 对 INT8 输入验证。单元层抽取三端 MOS，比较类型、尺寸和连接，顶层利用 GDS 金属与过孔重建连通组。体端按单元约定处理，FreePDK45 规则集有已知覆盖缺口。实验没有完成晶圆厂签核。

## 复查与运行

~~~bash
python3 verify.py
~~~

端到端证据审计可以在不重跑布局布线的情况下读取归档结果，并明确区分已通过、部分完成、缺失和阻塞阶段。

~~~bash
python3 verify.py
python3 verify_openlayout.py
python3 tools/signoff_audit.py
~~~

审计报告会写入 `results/signoff_audit.json` 和 `docs/signoff-status.md`。报告保留当前整机物理结果中的电气、天线和多角、IR/EM、DFT、封装缺口。

上面的命令只检查入库证据的一致性。旧实验包中的重复库和 STA 二进制按校验清单另行恢复。重新运行需 Linux、Python 3.11、KLayout Python 0.30.14、Node 22、Yosys、ABC、Icarus、Bitwuzla、Lean 4.8 和 OpenROAD e1af4a192d。先恢复有 SHA-256 约束的外部工艺与库文件。前端映射阶段使用 WebAssembly 版 STA，物理阶段运行原生 OpenROAD。

~~~bash
python3 assets.py
npm install --prefix phys/flow --no-save --ignore-scripts @bjorn3/browser_wasi_shim@0.4.2
cd native
export PYTHONPATH="$(cd ../phys && pwd):$PYTHONPATH"
python3 pipeline.py
python3 pinpower.py parallel-eco serial-eco balanced
~~~

[工作负载](phys/examples/mixed.json) → [规格学习](phys/discover.py) → [程序与 RTL](phys/frontend.py) → [控制器](native/pipeline.py) → [布局布线与提取](native/flow.tcl) → [单元提取](native/devices.py) → [整机连通性](native/lvs.py) → [分项判定](native/qualify.py)。

原始测量在 Windows 主机的离线 QEMU Linux 虚拟机内运行。仓库提供原生 Linux 入口。第三方 RTL 原有版权和许可信息保留在 [system.sv.in](phys/ip/system.sv.in)，工艺与工具的外部输入见 [校验清单](assets.lock.json)。

