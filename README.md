# Meridian

Meridian studies whether a workload, an executable memory model and a partial hardware contract are enough to generate and check stateful RTL without a complete reference implementation.

本实验从有符号 INT8 的 dot、matmul、conv2d 和 FIR 任务出发，生成程序镜像、内存契约、监视器及计算与存储联合 RTL。在同一批镜像上检查 PicoRV32、乘法器、AXI、两项 FIFO 和 512 B 存储的实际程序输出。物理实现使用原生 OpenROAD、Nangate45、OpenRCX、OpenSTA 和 KLayout。

[实验报告](docs/Meridian-ASIC.pdf) · [测量表](docs/Meridian-ASIC-Results.csv) · [复现说明](docs/reproduction.md) · [实验记录](results/)

## 实验边界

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
