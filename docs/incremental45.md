# Meridian 从局部反馈到整片验收

本轮各取一对单区 Nangate45 整机。Ibex 的 closure 和 PicoRV32 的 postfix 是已知失败版，两个 contact 为通过版。每对改动 12 条信号网，逻辑、程序、5 ns 约束、器件位置与供电不变。研究对象是**验证固定候选所需的代价**。没有把自动搜索新走线或等待人工反馈的时间计入。

[联合入口](../benchmarks/incremental45.py) · [18 行消融表](../results/incremental45/schedule/ablation.csv) · [调度与口径](../results/incremental45/schedule/README.md) · [局部验证](../results/incremental45/local/README.md) · [寄生实验](../results/incremental45/rc/README.md) · [原始 PPA](openroad-local45.md)

## 反馈从什么时候开始计时

| 阶段和边界 | Ibex | PicoRV32 |
|---|---:|---:|
| 实测，已有填充版 GDS，局部检查修复前版，三次阶段中位数之和 | 10.34 s | 10.42 s |
| 实测，证明与未填充候选就绪，导出 GDS 至首次判退 | 21.71 s | 19.25 s |
| 实测，联合入口从读候选起，含连接核对、重做证明和活动仿真，至首次判退 | 106.26 s | 111.61 s |
| 旧流程归档，证明、原完整审计及物理检查至失败返回 | 1,327.50 s | 1,314.43 s |
| 两个版本的原阶段合计，旧流程显式复用 | 2,606.79 s | 2,719.21 s |
| 两个版本的分段回放，局部检查加自动调度 | 1,395.30 s | 1,513.96 s |
| 对旧流程的两版回放降幅 | **46.5%** | **44.3%** |
| 分段回放，三项全开且已有完全匹配的父版 SPEF | 1,481.22 s | 1,617.78 s |
| 三项全开的两版回放降幅 | 43.2% | 40.5% |

首三行分别来自三个独立实验，不能相减当作纯工具耗时。联合入口使用两名工作线程并行做 Yosys/ABC 证明与 Node 门级活动，每颗核每个设置一次。历史阶段来自已有工作机记录。回放模型按两组逻辑实测首版墙钟的均值加独立测得的预检时间，估计首个拒绝为 96.53 与 91.50 秒，未包含入口连接核对等开销。最终验收按已有同输入的整片墙钟计，DRC 与 LVS 并行段只算一次。本轮核对了原全量证据，没有重跑 18 次完整物理流程。工作机有并发任务，单次秒数仅说明量级。

## 证据、代价与边界

- 未填充预筛的 26 条间距标记逐层次、逐坐标匹配。Ibex 的 index1 与 index3 短路、两核最终候选的零标记和连通性也与独立检查一致。局部检查从原始版对各候选定位窗口，不读取后续修复。每颗核只有一个已知失败，不能凭此估计未知设计上的误拒率或漏检率。
- 两核合计八次受控逻辑请求，关闭复用到开启复用，派发从 8 次减为 4 次，重复派发从 4 次减为 0 次，真实子进程从 16 个减为 8 个。分别耗时 163.87 → 67.96 秒和 145.42 → 72.15 秒。旧流程已显式复用相同逻辑，自动化没有再减少它的派发数。这里没有统计模型思考、服务排队或聊天中的轮询，也没有把返回有效反例的工具列为无效。
- 纯布线修改的局部增量提取由原生 OpenRCX 在新、旧两个窗口独立提取，再按差分更新旧版完整 SPEF。两个局部提取在来宾内合计 42.284 和 60.640 秒，历史全量单次 146 和 218 秒。含冷启动的宿主预览用时 85.92 和 103.82 秒。比对 33,017 与 33,753 张寄生网络，有 10 与 4 条网的电容值存在微差，拓扑和电阻一致。预览不签发验收结论。
- 先拒绝父版就不会产生它的完整寄生文件。三项全开需提供同版已有 SPEF。没有匹配文件时跳过预览，局部通过的终版仍须全量提取。现有两例都不值得在终验前无条件串接预览。底层阶段提速不能直接解释为整个流程提速。

## 联合入口

两核都把增量预览独立读回整机。每核 7 份报告共 14 份与原始全量版本逐字节一致，包含时序路径、约束、寄生标注、电气、活动和功耗。回写 DEF、GDS 字节有差异，KLayout 按 M1 至 M10 和 V1 至 V9 做几何异或，两核 38 层差异均为空。独立 STA 另用 440.00 和 473.57 秒，图形复核另用 73.30 和 62.58 秒。这些研究复核的时间与面向候选的快速预览分开计算。

在仓库根目录配置 phys、native、KLayout Python 包路径及 Yosys、ABC、Node 和 OpenROAD。输入目录按核与候选名存放已规范化的 final.def 和对应的 final.v，输出目录必须是新目录。示例中的局部验证以本项目固定的两套原版为基准。Windows 来宾需要现有 journal/native 环境，原生 Linux 移除 --vm。

~~~powershell
python benchmarks/incremental45.py ibex closure contact --eco ../openeco45 --out ../ibex-fresh --vm
python benchmarks/incremental45.py picorv32 postfix contact --eco ../openeco45 --out ../pico-fresh --vm
~~~

入口为每个候选新建独立目录。输入内容或工具变化时重新计算。局部出现反例就写入 screen 和 report.json 并继续读取下一候选。局部无异常或预检工具失败则转原完整验收。加 --preview-from 及已有父版名可选启用诊断，要求该父版完整审计目录在场。预览失败回到整片验收。最后一个候选需要返修时进程返回 2，工具失败或证据不完整不产生通过结论。新候选使用 openroad_loop45.validate 原入口。该分支复用了已有实现，本轮联合跑验证的是下述归档回放分支。

## 如何复查已报告的数字

~~~powershell
python benchmarks/verify_incremental45.py
python benchmarks/inc_schedule45_restore.py
python benchmarks/test_incremental45.py
python benchmarks/inc_rc45_tests.py
python benchmarks/inc_local45_test.py
python benchmarks/inc_schedule45_test.py
~~~

第一条使用仓库压缩包独立重建两份预览、比对新全量 SPEF，核对整机时序和联合运行的两次决策。第二条校验归档几何、逻辑和消融计时。三个组件的独立重放方法见上方各自说明。

[联合运行日志](../results/incremental45/integrated/)中 local-scheduler 对应首次联动，with-preview 为第二次联动并重新合并局部寄生。两次都重新执行了证明、活动生成、版图导出和局部检查。下列命令要求工作机原始完整目录。--replay 只允许冻结的两对版本，核对实际输入、约束、功耗和报告后复用整片物理验收。--replay-rc 只接受这两次原生 OpenRCX 的已核对输出。复核归档所用秒数不能代替整片计算时间。

~~~powershell
python benchmarks/incremental45.py ibex closure contact --replay --out ../ibex-replay
python benchmarks/incremental45.py picorv32 postfix contact --replay --out ../pico-replay
python benchmarks/incremental45.py ibex closure contact --replay --preview-from closure --replay-rc ../inc_rc45 --out ../ibex-merge
python benchmarks/incremental45.py picorv32 postfix contact --replay --preview-from postfix --replay-rc ../inc_rc45 --out ../pico-merge
~~~
