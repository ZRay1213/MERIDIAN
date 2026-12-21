# Meridian × OpenLayout 布线实验

[原始测量表](../results/openlayout/metrics.csv) · [JSON](../results/openlayout/metrics.json) · [证据包与校验值](../results/openlayout/packages.json) · [复现入口](../native/route_compare.py)

## 如何比较

这次使用 [OpenLayout 的 route.tcl](https://github.com/fenggev56/OpenLayout/blob/8edb8a9c85fa87ac49ed7d80300b2762955f8658/openlayout/scripts/route.tcl) 和 [指标解析器](https://github.com/fenggev56/OpenLayout/blob/8edb8a9c85fa87ac49ed7d80300b2762955f8658/openlayout/metrics.py)。上游代码按 SHA-256 和提交固定，许可证为 [GPLv3](https://github.com/fenggev56/OpenLayout/blob/8edb8a9c85fa87ac49ed7d80300b2762955f8658/LICENSE)。本实验比较两套 Tcl 配置在同一 OpenROAD 上的行为，未运行外部模型、自动调参代理或商业工具，未使用 GitHub Actions。关于平台设计，见 [OpenLayout 论文](https://arxiv.org/abs/2611.18517)。

每个设计内固定初始门级网表、时钟约束、工艺库、布局与 CTS 数据库。原版整机 full 和面积优化版 cost 是不同微架构，跨架构比较采用相同程序镜像。ctrl 控制器和 balanced 九周期乘法器单独布线。两个模块的详细布线使用 3 线程，两版整机使用 4 线程。全局布线使用 1 线程生成独立的整机检查点。本机通过隔离的 x86 Linux 来宾运行原生 OpenROAD e1af4a192d。复现脚本也支持直接在 Linux 执行。OpenROAD 的并行调度、二进制版本和浮点实现都可能影响轨迹。

| 配置 | 直接输入 | 实验变量 | 观测边界 |
|---|---|---|---|
| place | 入库网表 | Meridian 基线，信号 M2–10，时钟 M4–10 | 全局布线与估计 RC |
| native | place 的 grt.odb | 原配置，详细布线至多 12 轮 | 详细布线、提取与 SPEF 检查 |
| olgrt | 同一设计的 cts.odb | 信号 M2–9，时钟 M3–7，预留系数 0.30，修复电气与时序后再次全局布线 | 全局布线与估计 RC |
| olresume | olgrt 的 grt.odb | 从保存的导引继续，详细布线迭代参数 8 | 最终 ODB 与 SPEF、门级回放、独立 DRC 与 LVS |
| ol | 同一设计的 cts.odb | 连续执行 OpenLayout 默认布线配置 | 详细布线、提取与 SPEF 检查 |
| olhN | 同一设计的 cts.odb | 只改变保持修复目标，N 的单位为 ps，ol 对应 50 ps | 详细布线、提取与 SPEF 检查 |
| cap20 | 同一设计的 cts.odb | 给 repair_design 加上 -cap_margin 20 | 重布后的电容、面积和程序结果 |
| capfix | olgrt 的 grt.odb 与超限报告 | 仅把有明确等价驱动单元的超限输出从 X1 调至 X2 或从 X2 调至 X4，再做合法化和全局布线 | 重布后的电容、面积、引脚连接与程序结果 |

capfix2 至 capfix6 分别从上一轮数据库继续，读取新出现的超限引脚。原版在原定 6 轮后尚有 g1735/Z 超限 1.93 fF，随后增加最多 3 轮探索，结果以 capfix7 至 capfix9 区分。hybrid 从 cap20 的结果开始执行相同检查，最多再调整三轮。脚本对比 Liberty 引脚方向和输出函数，核对 DB 与 STA 中的单元类型，比较修改前后的门级引脚、顶层赋值和全部程序提交。在时序满足的候选中按剩余超限数、单元面积和轮号依次择优。普通库约束下电容超限为零即停止。无法匹配引脚或逻辑时退出并保留结果。各轮重布均可能新引入其他超限，引脚数不一定单调下降。

上游脚本的适配包括库路径、加载工艺 RC、将 -group_count 更新为 -group_path_count、输出文件名、关闭迷宫调试日志和为整机增加可重启检查点。详细布线后沿用 Meridian 的填充、天线和电源连通性检查，排除之前确认有问题的新增 FILLCELL_X2 填充。OpenRCX 写出 SPEF 后用 OpenSTA 重新读入，并启动独立进程再读一次 final.odb 与 final.spef。时序表报告 TT 单角最差有符号裕量，正值表示满足对应约束。设置的保持修复目标仅约束优化器，最终实测值需要另行判定。单元面积来自 report_design_area，单位为 µm²，数值按日志精度取整。


## 整机详细布线和反馈

两个默认分支分别从 olgrt 恢复，均完成详细布线、填充、寄生提取、静态时序、独立 DRC、分层 LVS 与门级重放。两版 DRT 末轮都为 0，建立和保持 TNS 均为 0，供电网连通，门级结果及提交周期各有 32/32 匹配。**两份默认版图均未通过全部物理约束。** 下面按分支独立计分。

| 架构 | 单元面积 µm² | 线长 µm | 建立 / 保持 ps | 独立 DRC | LVS | 电容 / 转换时间超限 | 功耗 mW | 批次能量 µJ |
|---|---:|---:|---:|---:|---|---:|---:|---:|
| 原版 | 66,174 | 1,026,707 | 2199.434 / 79.146 | 7 | 通过 | 190 / 1 | 17.666 | 1.641 |
| 面积版 | 55,692 | 891,773 | 2230.998 / 71.312 | 4 | 通过 | 181 / 0 | 14.984 | 4.020 |

功耗按单元引脚活动估计。原版共 18,582 个周期，面积版共 53,654 个周期。面积版的单元面积减少 15.8%，执行周期为原版的 2.89 倍，批次能量变化 +144.9%。5 ns 时钟下，能量按功耗乘以这批程序的累计执行时间计算，不计装载与复位。SAIF 由零延迟门级逻辑采样生成，不含真实门延迟导致的毛刺、封装或板级开销。原网名标注仅直接匹配 76 个端口，保留在 workload_mW 列。pin_mW 使用同一批活动展开到端口和单元引脚，原版直接匹配 122,408 个，面积版直接匹配 101,091 个。未标注项逐引脚与网表中的悬空输出核对。对照见 [原版](../results/openlayout/full/pin_power/result/pin_power.json) 和 [面积版](../results/openlayout/cost/pin_power/result/pin_power.json)。

### 从 KLayout 规则标记到金属改线

OpenROAD 内部天线检查两版均报 0。独立 KLayout 规则在原版标出 M3 的 3 个和 M5 的 4 个多边形，面积版在 M4 标出 4 个。脚本按位置将多边形归属到具体 DEF 路段。原版把 clk 的部分 M3 移到 M5，将四条索引线的 M5 分段移至 M6，在原有导体之间保留间距。面积版的 M4 垂直长线经 M5 接到 M6。两种修复都保留单元、端点及原始版图，另写一份可逆的 DEF 差异清单。检查包括新 GDS 规则检查、连通性提取与原 CDL 比较、从新 DEF 重新生成 CDL、检查电源连通性、提取 SPEF 和复查时序。改线未重新运行详细布线器，新分支未沿用原 DRT 结果。

| 架构 | 改线网络 | 新增过孔 | 独立 DRC | LVS | 建立 / 保持 ps | 电气违规 | 总电容变化的网 |
|---|---|---:|---:|---|---:|---:|---:|
| 原版 | clk, index[1], index[3], index[4], index[6] | 50 | 0 | 通过 | 2201.686 / 79.146 | 191 | 187 |
| 面积版 | clk, index[3], index[6] | 12 | 0 | 通过 | 2230.998 / 71.280 | 181 | 450 |

未改动 DEF 的独立导入对照在两版均复现原 SPEF 全部逐网总电容。只比较两份 SPEF 的同名网络和相同端点分组。原版 OpenRCX 处理 40,687 条网，SPEF 含 33,872 组 D_NET，面积版分别为 33,806 和 27,956。差额由无接收端的网解释。单元引脚活动标注与 SPEF 寄生标注分别统计。查看 [原版编辑记录](../results/openlayout/full/antenna/result/edits.json) 和 [面积版编辑记录](../results/openlayout/cost/antenna/result/edits.json)。

### 电气反例怎样改变候选

| 架构 | GRT 命中 / 实测电容违规 | 漏报 | 召回率 | 每轮替换数 | 重布后的 GRT 违规 | 原 SPEF 违规序列 | 末轮面积 µm² |
|---|---:|---:|---:|---|---|---|---:|
| 原版 | 12 / 190 | 178 | 6.3% | 190 → 1 | 1 → 1 | 191 → 1 → 0 | 66,249 |
| 面积版 | 24 / 181 | 157 | 13.3% | 181 → 2 | 0 → 0 | 181 → 2 → 0 | 55,755 |

漏报指同一输出引脚在 GRT 阶段没有触发最大电容检查，在提取后超限。两版均无假阳性。原版 g7592/ZN 同时电容和转换时间超限，在驱动替换队列中只计一次。同一份 ODB 和 SPEF 重放的[高精度报告](../results/openlayout/full/pin_power/result/pinpoint.rpt)给出转换时间 0.198910 ns，库约束 0.198535 ns，裕量 -0.000375 ns。保留原报告的 VIOLATED 标记，即便两位小数显示为负零。

替换分支从默认全局布线数据库开始。对布线后超限的输出，逐个核对 Liberty 引脚和逻辑函数，选择同功能更强驱动，重新合法化、全局布线并在新网表上重放程序。用未修改版图的 SPEF 再测一次，把仍超限的输出作为下一轮输入。原版在原 SPEF 下清零后，新 GRT 仍报告 g1788/Z 超出 3.80 fF，于是增加探索轮次，优先按旧 SPEF 修复，若旧 SPEF 不再报错就按 GRT 报告修复。**旧 SPEF 的测试固定了寄生参数。新网表需要重新详细布线和提取，且尚未与金属改线合并。** [分支测量表](../results/openlayout/feedback.csv)中的空字段代表未测量，post_route_qualified 保持为 false。

### 连接比较与反例

两版最终 Verilog 各有 33 条顶层输出直接赋值。CDL 使用输出端口名，比较器验证一一对应的直接连线后再核对引脚。刻意交换 result[0] 和 result[1] 后，各检出 6 处实例连接差异。重导入 DEF 还会重新编号悬空输出。仅当两边的占位网都只出现一次、都不在顶层端口集合中、所在实例与引脚位置一致时才接受重编号。另将悬空节点替换为 VSS，检查比较器会否拒绝。详见[别名对照](../results/openlayout/full/olresume/result/alias_control.json)、[DEF 重读对照](../results/openlayout/full/antenna/reextract/result/assessment.json)。

## 验证与边界

- 控制器用实际 RTL meridian_guard 对照网表。Yosys SAT 分别证明同步复位后状态一致，以及任意一致状态在任意输入下的输出与下一拍状态一致。时钟缓冲按理想时钟处理，未使用的地址和长度端口绑定为零。把 g18 的 wvalid 接成 ram_ready 后，求解器找到反例。见 [触发输入与输出](../results/openlayout/ctrl/ol/proof/miswire/witness.json)。
- 乘法器用 Icarus 在布线后网表上穷举 65,536 个有符号 INT8 输入对，同时检查积、完成脉冲和九周期延迟。每个配置使用同一集合。
- 整机全局布线阶段的程序检查使用按 Liberty 函数求值的零延迟门级模拟器，32 路并行重放程序，对照每个程序的 gold 与参考提交周期。活动统计按单次提交前的有效周期累计。详细布线完成后另用 Icarus 交叉检查门级网表。
- GRT 的线长、时序和电容来自预估寄生。detected 是修复前按该分支阈值触发的计数，limits 是重布后按普通库约束重新检查的剩余数。GRT 不提供详细布线 DRC、SPEF 或 LVS 结论。capfix 的重新合法化与重布本身也可能改变布线，因此单次对比不能把全部效果归因于驱动强度。
- SPEF 行另含详细布线器的末轮违规数、KLayout 的 FreePDK45 独立规则检查、分层 LVS、CDL 与逻辑网表对照及注释覆盖。LVS 在单元层比较三端 MOS 的类型、尺寸与连接，顶层从 GDS 导体和过孔恢复网络，体端按库约定。SPEF 未注释项只豁免经网表核对的无接收端网络或缺失输出。规则覆盖、工艺角、串扰、封装及电源可靠性仍有边界，不能据此宣称晶圆厂签核。
- 每个配置为单次确定输入实验。未测量跨随机种子的方差。控制器的同一快照回放用来检验恢复机制，不作为独立样本。CSV 的空字段表示该阶段未测量。

## 本地重放

先按[基础依赖说明](reproduction.md)准备 Linux、Python 3.11、KLayout、OpenROAD、Yosys、Icarus、Node 和项目依赖。在仓库根目录运行以下命令。离线复查只需第一条命令。完整运行需要资源文件和 EDA 工具。使用不含空格的路径，保留 Python 的断言检查。

~~~bash
python3 verify_openlayout.py
python3 assets.py
cd native
export PYTHONPATH="$(cd ../phys && pwd):$PYTHONPATH"
for k in ctrl balanced full cost
do
  python3 route_compare.py "$k" place
done
for k in ctrl balanced
do
  for s in native ol
  do
    python3 route_compare.py "$k" "$s" --threads 3
    python3 route_compare.py "$k" verify --lane "$s"
  done
done
for s in olh0 olh40 olh45 olh55 olh60
do
  python3 route_compare.py balanced "$s" --threads 3
  python3 route_compare.py balanced verify --lane "$s"
done
for k in full cost
do
  python3 route_compare.py "$k" olgrt
  python3 route_compare.py "$k" cap20
  python3 cap_feedback.py "$k"
  python3 cap_feedback.py --hybrid "$k"
  python3 route_compare.py "$k" olresume --threads 4
  python3 route_compare.py "$k" verify --lane olresume || [ "$?" -eq 2 ] || exit 1
  python3 route_feedback.py "$k" || [ "$?" -eq 2 ] || exit 1
done
python3 cap_feedback.py --extend full
python3 route_metrics.py
python3 select_route.py
python3 verify_selected.py full cap20
python3 verify_selected.py full capfix7
python3 verify_selected.py cost capfix5
~~~

整机 verify 和 route_feedback 的返回码 2 代表物理检查未全部通过，保留报告继续诊断。命令 python3 route_feedback.py full --inspect-only 可直接汇总本次本地运行中的分支。其他错误应停止并排查。生成目录为 native/round2，各实验分目录独立，已有目录不会被覆盖。先完成的 GRT 行可以单独运行 route_metrics.py 汇总。若一条实际运行的检查未通过，保留该分支日志并单独复查。[候选选择](../results/openlayout/selected.json)只在有全局布线零溢出记录、普通约束零超限、非负建立与保持裕量、32 个程序匹配的分支中按面积、全局线长和配置名排序。原生基线保留作比较。面积优先是本轮的实验选择，不能代替详细布线后的物理验证。配置与原始证据的关联由 SHA-256、每个压缩包中的 inventory.json 和仓库的 verify_openlayout.py 一起检查。
Incomplete exploratory branches retain their input and status files but are excluded from the measured table and evidence archives. The offline audit skips them explicitly.
