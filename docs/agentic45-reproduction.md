# Meridian 双核物理实验复核方法

## 实验边界

采用 [Agentic-EDA v5 固定版本](https://github.com/lamda-bbo/Agentic-EDA/tree/5a40405afef5398cdf709cdc3823633c84db03d6/solver/v5) 的布局与布线求解器。v5 内部的时序程序用于挑选修复位置。最终比较使用独立的 OpenROAD、OpenRCX 和 OpenSTA，所有功耗都来自相同规则下的引脚活动。没有运行商业工具，也没有对大模型本身进行评分。

每个核复用 [原版整机](ibex-comparison.md) 的 Nangate45 技术文件、标准单元库、时钟和接口约束。采用 5 ns 时钟、1.1 V、25 °C。每个核内部固定裸片边界、行、轨道和信号引脚位置。Ibex 的正方形边长为 389.485 µm，PicoRV32 为 392.04 µm。输入中不携带基线单元坐标、信号连线几何或缓冲树。由映射后 Verilog 重建未布局的 DEF，端口别名仅做标量化。每个求解器都可执行自己的布局、时钟树、尺寸优化和布线。结论针对完整实现流程，无法单独归因给详细路由器。

实验使用 MachSuite 算术投影的 8 项任务，共 55 个标量输出和 276 次有符号乘法。固定每个核的镜像、提交次序、结果和周期。PicoRV32 使用 PCPI 乘法器和四字缓存行，Ibex 使用核内乘法器并关闭适配器缓存。对比两套整机配置时，不能把全部性能差异归因给 CPU。

| 标记 | 处理 |
|---|---|
| OpenROAD | 读取已验收的单区布线档案，复算单元面积和电气违规数 |
| pnr | v5 的原始解，保留求解器自身的优化 |
| eco | 从对应的 pnr 放置出发，对预估驱动需求使用 1.16 倍系数。选合法引脚接入的同功能强驱动单元，或分出小缓冲器。最近空位放置后重新布线 |
| leaneco | 单区的额外探索实验，从 pnr 独立出发。先看两颗核原版的 OpenSTA 违规与 v5 预估之比，再将预估系数调整为 0.96。对实测违规按实际超限比保留 6% 余量，并隔离有天线标记的输入总线 |
| trim | 仅用于 Ibex。从 leaneco 重新提取的实际违规出发，将预估系数设为 0，仅响应 OpenSTA 反馈。检查单个缓冲器增强后的结果 |
| cellfix | 仅用于 PicoRV32 四区。读入首轮修复后 KLayout 的层次化标记，排除有单元内部非天线标记的驱动候选，保留 1.16 倍系数并从相同 pnr 放置重新选择驱动 |

同一核的单区和四区分别为 128 × 32 位和 4 × 32 × 32 位逻辑 RAM。容量均为 512 B，地址高位选区，低位选行。四区使用 [原有反馈实验](ibex-physical-feedback.md) 的映射输入，去除其 42 个额外输入缓冲器并恢复连接。原有全局线长约束、全局电气余量和布线前驱动替换不参与这里的消融。每个核以 pnr 和 eco 两种处理、两种 RAM 分区做四格对照。leaneco 的参数在这两个核上选择，结果属于样本内探索。时序预检可能保守，也会漏检。最终按独立报告逐项判定。没有多随机种子或跨工艺统计。

## 复现

从仓库根目录执行。需要 Python 3.11 或更新版本、C++17、Bash、Node.js、Yosys、yosys-abc、KLayout Python 包和 OpenROAD。参考测量使用 OpenROAD e1af4a192d。命令默认使用本地 Linux OpenROAD。Windows 实测使用 LLVM-MinGW 和 Git Bash 编译运行 v5，通过实验室已有 Linux 虚拟机运行同一 OpenROAD，额外传入 `--vm`。本地虚拟机镜像和第三方程序未打包。请使用空的工作目录，每次重新创建候选都应保留独立的输出目录。

新检出目录需先准备本地 Nangate45 平台库。令环境变量 `NANGATE45` 指向含有这些文件的目录。恢复脚本按内容指纹匹配库文件，按需重复传入 `--platform` 可以从不同目录收集。已有原实验缓存时直接运行 `python benchmarks/agentic_inputs45.py`。脚本还从仓库的三份归档恢复原始 DEF、工艺规则和检查程序，不覆盖指纹不一致的文件。

```bash
git clone --filter=blob:none --sparse https://github.com/lamda-bbo/Agentic-EDA.git ../Agentic-EDA
git -C ../Agentic-EDA sparse-checkout set solver/v5
git -C ../Agentic-EDA checkout 5a40405afef5398cdf709cdc3823633c84db03d6
python benchmarks/agentic_inputs45.py --platform "$NANGATE45"
export PLACE_JOBS=1
work=../apr45
python benchmarks/agentic_build45.py --work "$work"
for core in ibex picorv32
do
  for banks in 1 4
  do
    caseargs=("$core" --banks "$banks" --work "$work")
    python benchmarks/agentic45.py "${caseargs[@]}"
    python benchmarks/agentic_local45.py "${caseargs[@]}" --tag eco
    raw="$work/$core/bank$banks/pnr"
    python phys/stream.py "$raw" final.def --drc
    for tag in pnr eco
    do
      python benchmarks/agentic_audit45.py "${caseargs[@]}" --tag "$tag" --cec
      mode=ppa
      if [[ $tag == pnr && $banks == 1 ]]
      then
        mode=full
      fi
      python benchmarks/agentic_audit45.py "${caseargs[@]}" --tag "$tag" --mode "$mode"
      python benchmarks/agentic_gds45.py "${caseargs[@]}" --tag "$tag"
    done
    python phys/stream.py "$work/$core/bank$banks/eco" final.def --macro-lef "$raw/audit/input/macro.mod.lef" --antenna-only
  done
  python benchmarks/agentic_local45.py "$core" --work "$work" --tag leaneco --guard 0.96 --feedback --antenna
  python benchmarks/agentic_audit45.py "$core" --work "$work" --tag leaneco --cec
  python benchmarks/agentic_audit45.py "$core" --work "$work" --tag leaneco
  python phys/stream.py "$work/$core/bank1/leaneco" final.def --macro-lef "$work/$core/bank1/leaneco/audit/input/macro.mod.lef" --antenna-only
  python benchmarks/agentic_gds45.py "$core" --work "$work" --tag leaneco
done
python benchmarks/agentic_local45.py ibex --work "$work" --tag trim --base leaneco --feedback --guard 0
python benchmarks/agentic_audit45.py ibex --work "$work" --tag trim --cec
python benchmarks/agentic_audit45.py ibex --work "$work" --tag trim
python benchmarks/agentic_gds45.py ibex --work "$work" --tag trim
python benchmarks/agentic_cell45.py --work "$work"
python benchmarks/agentic_local45.py picorv32 --banks 4 --work "$work" --tag cellfix --drc-from eco
python benchmarks/agentic_audit45.py picorv32 --banks 4 --work "$work" --tag cellfix --cec
python benchmarks/agentic_audit45.py picorv32 --banks 4 --work "$work" --tag cellfix
python benchmarks/agentic_gds45.py picorv32 --banks 4 --work "$work" --tag cellfix
python benchmarks/agentic_results45.py --work "$work" --archive
python benchmarks/test_agentic45.py
```

## 如何判读证据

四套选定的实现都在相应的 `audit` 子目录下附有填充后 GDS、DEF、CDL、SPEF 和逐引脚 SAIF 压缩文件。`outputs.json` 记录解压后指纹。检查过程中若已有完整的合并版图但检查进程中断，可在相同的 `agentic_gds45.py` 命令后加 `--resume-stream`，对同一份 GDS 重跑完整 DRC 和 LVS。四区 PicoRV32 的 cellfix 采用这一恢复方式。

* [汇总数据](../results/agentic45/comparison.json)按核、分区数和处理标记索引。每组的 `final.def.gz`、`final.v.gz` 和 `best.layout.gz` 为实际候选。使用 SHA-256 校验解压后的字节。不同编译器、线程和候选重试可能生成不同的线长或网表。重审固定解时可在准备输入后直接解压归档，再执行等价检查与独立评估。
* 对每份布线网表，先比对 DEF 实例、单元类型和逐引脚网络，再用 Yosys 将原始映射输入与候选在全部触发器处切开。ABC 比较相同任意状态下的输出、下一状态、时钟及异步控制。二值布尔证明覆盖这些切点，不能推导出模拟时钟波形正确，亦未证明单区和四区在所有程序上彼此等价。
* 门级活动在每个有效执行周期取样，复位和装载 128 个字的过程不计入功耗。通过每个引脚的 SAIF 记录、寄生参数标注和未连接输出审计后，读取 `workload.rpt` 的总功耗。总能耗 nJ 等于 mW × 周期数 × 5 / 1000。该估计不覆盖门内毛刺和芯片封装。所有结果针对固定工作点。
* 主面积为 OpenROAD 报告的标准单元面积，含井接触，排除填充。另按 LEF 逐实例重算有源单元面积及井接触面积。面积下降不会改变本实验固定的裸片尺寸。
* `screen` 记录 v5 快速估算。`independent` 记录实际布线后的 OpenRCX、OpenSTA 和功耗估算。按 `pinpoint.rpt` 的引脚条目统计电容、转换时间和扇出，按 `lyrdb` 的几何标记统计天线。一个网络可以对应多个标记。
* `before_fill_drc` 和 `before_fill_antenna` 是填充前的诊断，前者使用历史宏 LEF，井接触定义不全。物理验收只认采用匹配的井接触 LEF、填充后的 `filled_drc` 以及 `lvs`。便捷的天线专项仅运行原规则文件中的天线段。检查缺失时保留空白。不可将路由器零冲突当作完整验收。
* 分层 LVS 使用 KLayout 从版图提取标准单元器件及金属连通。完整导出使用 OpenROAD CDL。只导出 PPA 的方案通过已证明的门级网表及 Nangate CDL 端口顺序单独构造参考，保留井接触和填充单元的电源探测。此检查受开放规则集和单工艺角限制。
