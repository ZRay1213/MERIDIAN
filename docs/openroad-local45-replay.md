# 重放 OpenROAD 局部反馈实验

本实验以 Nangate45 上两套已布线的单区 RAM 整机为起点。OpenROAD 原生布局、时钟树、详细布线和原始超限报告来自 [Ibex 与 PicoRV32 档案](ibex-comparison.md)。Meridian 在 DEF 和结构 Verilog 上完成局部接触重连、分支隔离及同逻辑单元替换。原生 OpenROAD 读回变更后的 DEF，检查布局和布线状态，放置填充单元，执行 OpenRCX 和 OpenSTA。局部连线由 Meridian 生成，不能将这个组合称作 OpenROAD 默认修复算法。

## 输入与可复现范围

- 原始输入分别在 results/ibex_compare 下两颗核各自的 native45 目录。布局起点由 checks.json 指向，网表取 input/top.v。电容引脚来自 retry10/pin_power/result/pinpoint.rpt，天线网来自 antenna-markers.json。没有用仅凭 LEF 返回的零天线数。
- 使用基准目录的 5 ns SDC、Nangate45 Liberty、技术 LEF、宏 LEF、RCX 规则和 RAM 程序镜像。每颗核内部与 v5 比较相同的映射后网表和提交序列。物理时钟树、优化单元、连线和填充随方案变化。活动来自门级回放，功耗是单角估计。
- 原生工具为 OpenROAD e1af4a192d。Yosys、ABC、Node.js、KLayout Python 接口和本地来宾配置沿用 [v5 复现实验](agentic45-reproduction.md)。下文的 --vm 通过已有 Windows 工作机的 journal/native/vmcheckpoint.py 启动一核来宾。原生 Linux 已安装同版本 OpenROAD 时可以去掉 --vm。虚拟机镜像不在仓库中。
- 新代码针对该 DEF 语法、网格、库、端口和两套整机。复用同一核的已测量结果做回放属于调试实验，不能当作新设计上的盲测。历史失败样本单独归档，保留每轮数据，不把早期不完整的寄生标注用于选优。

## 判断依据

| 触发信号 | 产生的动作 | 接受条件 |
|---|---|---|
| 电容或转换时间超限 | 选满足负载的同逻辑强驱动单元，优先占用邻近空位 | 布局合法、功能等价、重新提取后通过电气检查 |
| 引脚无合法接入点、局部拥挤 | 寻找原有分支接入点，或在可分割的信号树上插入缓冲器 | 端点分组保持连通，未将违规转移到上游 |
| 输入网天线标记 | 在对应端口附近加入隔离单元，保持端口位置不变 | 填充后 GDS 全规则检查无天线及其他标记 |
| 驱动端只有部分寄生标注 | 拆分线内分支点、去重叠线与悬空支路，恢复属于缓冲输入侧的接收端 | 允许有明确解释的空输出与无接收端网络，未解释与部分标注均为零 |
| 过孔包围层间距不足 | 调整包围方向，或沿线移动过孔并接回下层 | 布线后重新提取，完整 DRC 及 LVS 通过 |

OpenROAD 的 design_is_routed 与网表等价不能代替金属层连通检查。同一网的重叠线在图形上可能相连，寄生图仍可能漏接。物理验收使用独立读回的 GDS 和由已证明网表生成的 CDL。时钟树中的空载输出逐个分配独立的悬空端子，不能把多个空载输出连在一起。

## 重跑方法

先在仓库根目录核对已归档证据。所需 Python 路径包括 phys 和 native。只做离线校验时不需启动布局布线。

~~~powershell
python benchmarks/test_openroad_local45.py
python benchmarks/verify_openroad45.py
~~~

对已有父候选的反馈迭代，--from-tag 读取其 DEF、门级网表和独立审计。--tag 使用一个独立输出目录。以下命令对应电气收敛阶段。父候选需要在工作目录内有解压后的文件和审计结果。规则库和来宾程序需使用原实验环境。库文件可用基准 inputs.json 中的哈希核对。

~~~powershell
python benchmarks/openroad_loop45.py ibex --work ../openeco45 --from-tag rc2 --tag closure --heal --vm --check-layout
python benchmarks/openroad_loop45.py picorv32 --work ../openeco45 --from-tag rc1 --tag closure --heal --vm --check-layout
python benchmarks/openroad_loop45.py picorv32 --work ../openeco45 --from-tag closure --tag postfix --vm --check-layout
~~~

PicoRV32 的 closure 是故意保留的中间失败样本。新版脚本在电气条件未满足时返回非零，报告中有下一次调用的输入。--heal 用于修复本次试验暴露的线内分支问题，读取同一核的 r4 和 taps 档案。后续轮次不应重复执行已经完成的同一分支修正。

从更早的局部搜索起点重放时，先使用 openroad_local45.py 的 --tag r4，再用 --pending r4 --tag taps 扩展引脚接入选择。--finish taps 配合 --feedback 读取早期独立测量补充的驱动点。Ibex 使用 r1、PicoRV32 使用 r2。用于定位问题的早期候选由开发期间的不同代码版本生成，精确重放应使用归档的对应候选及输入哈希。各轮网表均与同一份原始 input/top.v 比较。工作目录内各核下的 gold.v 就是该文件。

### 用物理检查报告继续修复

执行上面的 --check-layout 后，Ibex 的 closure 和 PicoRV32 的 postfix 都会在物理验收处返回非零。保留两个目录。Ibex 的 LVS 反馈移动了一组过孔，再根据 DRC 调整接触点。PicoRV32 直接修正 DRC。几何修复不改结构网表，必须先验证网表和活动文件哈希才能复用证明与活动。两套都重新填充、提取并检查实际输出。

~~~powershell
python benchmarks/eco_short45.py ibex --work ../openeco45 --from-tag closure --tag bridge
python benchmarks/eco_contact45.py ../openeco45/ibex/closure ../openeco45/ibex/bridge ../openeco45/ibex/contact
python benchmarks/eco_recheck45.py ibex --work ../openeco45 --base closure --tag contact --vm
python benchmarks/eco_contact45.py ../openeco45/picorv32/postfix ../openeco45/picorv32/postfix ../openeco45/picorv32/contact
python benchmarks/eco_recheck45.py picorv32 --work ../openeco45 --base postfix --tag contact --vm
python benchmarks/feedback_cost45.py --apr ../apr45 --eco ../openeco45
python benchmarks/openroad_compare45.py --work ../openeco45 --ibex contact --picorv32 contact --archive
~~~

这些命令里的标签记录本次实验实际走过的分支。引脚、超限值、隔离位置、违规过孔位置来自布局、时序或物理检查报告。适配器没有实现对任意工艺和任意类型违规的策略选择。初次调试中由人工选择修复类别和触发时机，保留了被否决的候选。原始单区布局和网表的压缩副本放在每颗核的 original 子目录，最终文件在 contact 子目录。

只有两颗核的两条路线均满足验收条件，比较器才会输出完整配对表。面积从填充前后 DEF 和实际 LEF 面积复算，包含井接触，排除填充。新增单元按实例集合差统计，驱动替换按同名实例的 master 变化统计。功耗按实际活动估算，批次能量等于毫瓦数乘以周期数再乘以 0.005。
