# Meridian 中的 PicoRV32 与 Ibex 整机对照

**两套单核整机均已完成原生详细布线和寄生回读，在 5 ns 约束下通过建立和保持检查。两套都未通过全部物理验收。** 独立 GDS 规则检查发现天线违规，电气检查还存在电容和转换时间超限。

**存储适配器会改变两种整机的性能排序。** 关闭适配器缓存时，Ibex 方案比 PicoRV32 方案少用 16.61% 的周期。两者都开启四字缓存行后，PicoRV32 方案比 Ibex 方案少用 48.78% 的周期。主实验保留项目原有配置，另做四组 RTL 对照来分离这个因素。

[物理实现进度与布线后验收](../results/ibex_compare/physical.md) · [机器可读总表](../results/ibex_compare/summary.json) · [交叉实验数据](../results/ibex_compare/link-ablation.json)

## 布线后的实测结果

| 同一工作负载，Nangate45，5 ns | PicoRV32 | Ibex |
|---|---:|---:|
| 详细布线完成 / 路由器剩余违规 | 是 / 0 | 是 / 0 |
| 总线长 / 过孔 | 1,047,709 µm / 306,963 | 994,996 µm / 309,158 |
| 提取网络总数 | 40,536 | 39,281 |
| 多端网络逐名匹配 SPEF | 33,722 / 33,722 | 32,974 / 32,974 |
| 电阻段 / 耦合电容 | 205,407 / 566,324 | 205,655 / 567,691 |
| 建立 / 保持裕量 | +1.963295 / +0.085193 ns | +0.506819 / +0.081019 ns |
| 建立 / 保持 TNS | 0 / 0 ns | 0 / 0 ns |
| 单元面积 | 66,048 µm² | 65,396 µm² |
| SAIF 标注引脚 | 122,041 | 122,979 |
| 执行功耗估计 | 18.28012 mW | 17.25056 mW |
| 55 个输出的执行能耗估计 | 1,244.60 nJ | 2,381.27 nJ |
| 无向量功耗估计 | 22.1 mW | 36.2 mW |
| KLayout 天线标记 / 其他规则标记 | 6 / 0 | 10 / 0 |
| 电容 / 转换时间超限 | 277 / 2 | 316 / 1 |
| VDD 和 VSS 连通 | 通过 | 通过 |
| 分层 LVS 覆盖端子 / 网络 | 292,467 / 41,244 | 289,884 / 39,978 |
| 断路 / 短路 / 缺失端子 | 0 / 0 / 0 | 0 / 0 / 0 |
| CDL 对照最终 Verilog 实例 | 34,238 / 34,238 | 33,457 / 33,457 |
| 布线后 Icarus 回放，提交值和周期均匹配 | 55 / 55 | 55 / 55 |
| 总体验收 | 未通过 | 未通过 |

**平均功耗和批次能耗给出不同结论。** Ibex 的布线后单元面积小 0.99%，总线长短 5.03%，平均执行功耗低 5.63%。执行时间为 2.03 倍，批次能耗高 91.33%。功耗由最终门级网表按周期采样，依据引脚活动、库和寄生模型估计，未计入毛刺、加载和复位区间。无向量估计会把两者的功耗排序反过来。两次独立启动 OpenROAD，分别读取提取结果和重新打开最终数据库并加载相同 SPEF，得到相同的最差裕量和 TNS。

最差路径也有差别。PicoRV32 最差建立路径从 rstn 到 done，最差保持路径为寄存器之间的数据路径。Ibex 两项均由异步复位释放的恢复和移除检查决定。这两组裕量不能直接外推为核内最大频率。

PicoRV32 有 6,814 条仅含单个端子的网络、706 个未接输出，Ibex 分别为 6,307 条和 695 个。核查未标注的驱动端后，两份寄生报告的未解释缺失项和部分标注项均为零。独立功耗回放中未标注的引脚也逐个对应到没有接线的输出。门级回放采用零延迟模型，时序由静态分析单独检查，未做 SDF 动态回标。

### 如何读两套检查结果

OpenROAD 的详细布线检查回答布线是否完成，OpenRCX 和 OpenSTA 用实际互连负载判断时序。KLayout 的 DRC 比较版图几何与规则，分层 LVS 则检查单元晶体管和连线是否与电路相符。两者可以给出不同结论。这里两套设计连接均正确，过大的金属与栅极面积比仍会触发天线规则。

| 证据 | PicoRV32 | Ibex |
|---|---|---|
| 详细布线与提取 | [OpenROAD 日志](../results/ibex_compare/picorv32/native45/retry10/result-pos8/run.log) | [OpenROAD 日志](../results/ibex_compare/ibex/native45/retry10/result-pos8/run.log) |
| 布线后功耗与超限引脚 | [独立读回结果](../results/ibex_compare/picorv32/native45/activity-power.json) | [独立读回结果](../results/ibex_compare/ibex/native45/activity-power.json) |
| 连通性 | [分层 LVS](../results/ibex_compare/picorv32/native45/retry10/result-pos8/lvs.json) | [分层 LVS](../results/ibex_compare/ibex/native45/retry10/result-pos8/lvs.json) |
| 规则标记 | [KLayout 数据库](../results/ibex_compare/picorv32/native45/retry10/result-pos8/final.lyrdb) | [KLayout 数据库](../results/ibex_compare/ibex/native45/retry10/result-pos8/final.lyrdb) |

### 物理检查为何出现不同结果

本次技术 LEF 不含天线规则，宏单元 LEF 没有 ANTENNAGATEAREA 条目。OpenROAD 两份报告的天线违规计数都是零。独立 KLayout 检查使用 GDS 实际几何和 FreePDK45 的 300 倍面积比限制。逐个将多边形与 DEF 金属线和过孔对齐后，16 个标记均唯一匹配到顶层输入网络。

| 关联网络 | 图层和标记 | 最高面积比 |
|---|---|---:|
| [PicoRV32](../results/ibex_compare/picorv32/native45/antenna-markers.json) 的 clk、rstn | M4 上 4 个，M5 上 2 个 | 643.4 |
| [Ibex](../results/ibex_compare/ibex/native45/antenna-markers.json) 的 clk、load、index[1]、index[3]、index[5]、index[6] | M5 上 5 个，M6 上 2 个，M7 上 3 个 | 1,742.6 |

电气违规按引脚和规则类型分别计数。PicoRV32 共 279 项，涉及 277 个引脚。Ibex 共 317 项，涉及 316 个引脚。PicoRV32 最差负载为 g3165/Z 的 99.69 fF，Ibex 为 g942/Z 的 95.21 fF，两者限制均为 60.65 fF。

**仅依赖全局布线估计会漏掉一大批超限引脚。** 将全局布线预测与最终 SPEF 检查按引脚对齐，PicoRV32 先前预测的 56 项电容超限保留 54 项，最终新增 223 项。Ibex 先前预测的 117 项保留 106 项，最终新增 210 项。这里是同一份网表的阶段对比，不能推断其他设计上的检出率。下一轮物理修复应优先核对输入引脚到首级单元的走线、时钟入口及实际提取负载最大的驱动器。当前没有把这些候选修复计为通过结果。

## 同一份工作负载怎样进入两种整机

[输入](../benchmarks/generated/machsuite_compatible.json) 是项目生成的 MachSuite 兼容算例。8 个任务展开为 55 个输出，共 276 对有符号 8 位乘数。每个输出单独复位并加载 128 个字，软件逐项计算点积。处理器执行字节读、乘、加，以地址 96 的整字写回作为完成信号。总周期只统计解除复位到完成的区间。每次加载的 128 拍没有计入能耗。

两条链路各自查询同一个软件模型 59 次，分别执行 4,418 次历史检查，得到相同的单状态存储策略 A。私有 512 B RAM、无并发、数据位宽和时钟接口由实验给定。适配器缓存行长度由配置选择。两边共享输入数值、输出次序、存储语义和物理约束，各自保存适配启动地址的程序镜像。

本批归约最长 16 项。原始归档的 supplied.tiles 沿用了 192 项的通用上界。Ibex 的向量窗口从字节地址 256 和 384 起始，实际只支持各 128 字节，超出会重叠或越界。新前端显式检查窗口范围，并在生成的元数据中记录该上限。归档保留试验时的原始指纹。

| 实现 | 计算和接口 | 主实验中的适配器 |
|---|---|---|
| [PicoRV32](../results/ibex_compare/picorv32/flow/results/Abin/soc.sv) | PicoRV32 通过 PCPI 调用专用有符号 8 位乘法器，关闭内建乘法器 | LINE=4，四字填充 |
| [Ibex](../results/ibex_compare/ibex/flow/results/Abin/soc.sv) | Ibex 2.1.0 的 ibex_core、触发器寄存器堆和指令及数据请求仲裁，使用 RV32MSlow，关闭核内指令缓存 | LINE=0，单字直通 |

## 交叉实验

每行只切换同一个核的 joint_link 参数，保留该核的原始程序镜像和软件预期。四组各通过 55 次提交和 276 次乘法的逐项检查。PicoRV32 在 PCPI 应答时采样，Ibex 在译码时记录两个源操作数，在实际寄存器写回时采样结果。

| 处理器 | 适配器 | 矩阵乘 41 项 | 卷积 9 项 | 点积 5 项 | 总周期 |
|---|---|---:|---:|---:|---:|
| PicoRV32 | 直通 | 17,538 | 9,252 | 6,317 | 33,107 |
| PicoRV32 | 四字 | 8,015 | 3,375 | 2,227 | 13,617 |
| Ibex | 直通 | 14,684 | 7,524 | 5,400 | 27,608 |
| Ibex | 四字 | 14,234 | 7,002 | 5,350 | 26,586 |

四字填充为 PicoRV32 节省 58.87% 周期，为 Ibex 节省 3.70%。两核还存在乘法器、指令入口及总线仲裁差异。因而 2.03 倍的主实验周期比只描述选定系统。交叉配置只做 RTL 测量，以下 PPA 与物理实现仅覆盖主实验。

[首个 Ibex 输出](../results/ibex_compare/ibex/adapter/line0/rtl.log) 的四次乘法为 3×7、−7×−7、0×−4、7×−1。写回序列为 21、49、0、−7，累加得到 63。Ibex 在第 423 拍提交 0x0000003f，[PicoRV32](../results/ibex_compare/picorv32/adapter/line4/rtl.log) 在第 215 拍提交相同结果。

## 从 RTL 到物理网表

旧版手工改写的 Ibex 综合网表把 done 和全部 result 位固定为零。撤回旧面积 58,991.884 µm²、旧延时 3.97289 ns 及对应的放置与时序数据。旧文件仅供定位问题。当前使用 [sv2v v0.0.13](https://github.com/zachjs/sv2v/releases/tag/v0.0.13) 转换原始 SystemVerilog，再由 Yosys 0.63 映射。物理输入使用 LOGIC0_X1 实现一个固定低电平的 D 引脚。两份网表都检查了 76 个互不别名的信号引脚，并分别用 Icarus 回放 55 次，提交值和周期逐项匹配。

| 主实验 | PicoRV32 | Ibex |
|---|---:|---:|
| RTL 和布线前门级回放 | 55/55，55/55 | 55/55，55/55 |
| 总周期 / 5 ns 下执行时间 | 13,617 / 68.085 µs | 27,608 / 138.040 µs |
| 综合与尺寸调整后面积 | 62,591.928 µm² | 61,764.402 µm² |
| 寄存器 / 组合单元 | 6,962 / 24,641 | 6,477 / 24,206 |
| 内部 / 翻转 / 漏电功耗，mW | 9.567 / 0.485 / 1.163 | 8.957 / 0.352 / 1.148 |
| 工作负载活动估计总功耗 | 11.215 mW | 10.458 mW |
| 批次能耗估计 | 763.594 nJ | 1,443.601 nJ |
| 时钟树综合后建立 / 保持裕量 | +1.964856 / +0.082717 ns | +0.621201 / −0.190654 ns |
| 全局布线后建立 / 保持裕量 | +1.948583 / +0.085719 ns | +0.564012 / +0.047721 ns |
| 全局布线后单元面积 | 66,048 µm² | 65,396 µm² |

Ibex 综合后面积低 1.32%，活动功耗低 6.75%，但批次能耗高 89.05%。功耗使用综合网表的活动统计。Ibex 有一个未标注的固定输入 g30611/D 和 6 处综合阶段电容超限。综合阶段复位按时钟边沿释放时，Ibex 最差移除裕量为 −0.21064 ns。两组综合时序均包含复位路径，不能用时钟周期减去最差裕量来推断数据通路最高频率。

物理实现统一使用 5 ns 时钟，输入延时范围 0.35 至 1.25 ns，输出延时范围 −0.05 至 1 ns，初始利用率 42%。Ibex 时钟树综合后有 385 个保持违规端点，TNS 为 −15.871650 ns。OpenROAD 插入了 4 个保持缓冲器，随后全局布线估计的两种 TNS 均为零。最终判断以详细布线、寄生回读及独立版图检查为准。

全局布线后的电气报告仍显示 [PicoRV32](../results/ibex_compare/picorv32/native45/result/grt.limits.rpt) 有 56 处电容超限，[Ibex](../results/ibex_compare/ibex/native45/result/grt.limits.rpt) 有 117 处电容和 6 处转换时间超限。Ibex 此阶段最差建立与保持检查分别是复位恢复和移除检查。时序裕量为正并不保证电气约束满足。

[独立目录复现](../results/ibex_compare/clean-replay.json) 从相同输入重新学习并生成两套整机，复核了程序镜像、输出、RTL、提交记录、存储有界检查、综合 PPA 和首次布线输入。每核 10 项一致。此复核覆盖首次运行的 Tcl，下面记录后续对布线层范围的修正。

## 形式化证据和反例

旧的整机有界检查深度为 4，而 live 在 age 达到 128 才为真。撤回这项处理器安全结论。Ibex 顶层 trap 汇集核内重大告警和链路错误，也不能代表所有体系结构异常。

组合证明只检查策略 A 的状态转移与选择函数。新增 [42 拍检查](../benchmarks/prove_fabric45.py) 直接提取两份生成 RTL 内的 joint_link、存储控制、FIFO、寄存器通道和 RAM。符号变量覆盖任一字地址、两个 32 位数据和全部 15 种非零字节掩码。复位时加载目标字，随后读、按掩码写、再读。检查初值、合并后的值、错误信号及第 39 拍前的完成情况。没有覆盖任意事务序列或整个处理器。

| 实验 | PicoRV32 的四字适配器 | Ibex 的直通适配器 |
|---|---:|---:|
| 正常设计 42 拍 | 通过 | 通过 |
| 数据改变且部分写入的完成覆盖 | 第 31 拍 | 第 23 拍 |
| 注入写数据最低位翻转 | 第 30 拍发现反例 | 第 22 拍发现反例 |

[Ibex 反例](../results/ibex_compare/ibex/proof/read_write_read/inverted_bit.log) 在字索引 2 先加载 0x177f0047，再以掩码 0x7 写入 0x58ff80d2。正确读回值为 0x17ff80d2，故障版本为 0x17ff80d3。可直接检查 [Ibex 波形](../results/ibex_compare/ibex/proof/read_write_read/inverted_bit.vcd) 和 [PicoRV32 波形](../results/ibex_compare/picorv32/proof/read_write_read/inverted_bit.vcd)。

## 工具分工和验收

[OpenROAD 详细布线器](https://openroad.readthedocs.io/en/latest/main/openroad/drt/README.html) 使用 TritonRoute 完成引脚接入、轨道分配、布线与违规修复。这里用 QEMU 执行原生 Linux OpenROAD e1af4a192d。

首次运行沿用了另一组 OpenLayout 实验的详细布线层配置。全局布线已使用 metal10，详细布线却只允许到 metal9。两边完成引脚接入后都在加载引导线时报 DRT-0155。PicoRV32 的报错网络为 net337，Ibex 为 n[1623]。恢复时分别读取原始 grt.odb，保持信号层 metal2 至 metal10、时钟层 metal4 至 metal10。参见 [PicoRV32 恢复脚本](../results/ibex_compare/picorv32/native45/retry10/input/run.tcl) 与 [Ibex 恢复脚本](../results/ibex_compare/ibex/native45/retry10/input/run.tcl)。新建流程已移除中途收窄层范围的命令。

[Qrouter](https://opencircuitdesign.com/qrouter/reference.html) 可从已有放置和网络信息独立布线。前次 WASM 尝试没有交付这两份有效网表的可验收布线 DEF，日志中的重复报错条数不能解释为最终未连通网络数。

[OpenRCX](https://openroad.readthedocs.io/en/latest/main/openroad/rcx/README.html) 提取互连寄生并写 SPEF，OpenSTA 回读后检查建立、保持、总负裕量和电气约束。KLayout 将 DEF 与单元版图合并成 GDS，运行 FreePDK45 规则。项目的分层 LVS 检查单元晶体管、金属连通、供电网络和 CDL，再交叉比对 CDL 与最终 Verilog。最后用同一程序镜像回放布线后门级网表。详细布线器零违规不能单独满足上述条件。所有结果用于研究，未覆盖代工厂签核和多工艺角。

## 复现

[PicoRV32 布线归档](../artifacts/Meridian-picorv32-Nangate45.zip) 和 [Ibex 布线归档](../artifacts/Meridian-ibex-Nangate45.zip) 包含最终 GDS、DEF、CDL、Verilog、SPEF、OpenDB、活动文件及全局布线数据库。归档路径相对仓库根目录。使用 Python 3.11 运行 `python benchmarks/verify45.py` 可以直接检查两份归档、结果摘要和门级记录的一致性。检查成功只表示记录一致，两套实现的物理违规仍完整保留。

使用独立输出目录保留当前检查点。依赖包括 Python 3.11、Icarus、Yosys 和 yosys-smtbmc、Bitwuzla、Node、YoWASP Yosys、sv2v、Nangate45 文件、原生 OpenROAD 和 KLayout Python。SV2V 与 YOSYS_JS 可分别指定转换器和 YoWASP bundle 路径。Windows 下可为 route 命令额外传入 --vm-root 指向含 vmcheckpoint.py 的 Linux 虚拟机目录。

```sh
python benchmarks/run_ibex_compare.py logic --out results/replay45
python benchmarks/adapter45.py --out results/replay45
python benchmarks/route45.py prepare picorv32 --out results/replay45
python benchmarks/route45.py prepare ibex --out results/replay45
python benchmarks/route45.py route picorv32 --out results/replay45
python benchmarks/route45.py route ibex --out results/replay45
python benchmarks/spef45.py --out results/replay45
python benchmarks/activity45.py picorv32 --out results/replay45
python benchmarks/activity45.py ibex --out results/replay45
python benchmarks/antenna45.py picorv32 --out results/replay45
python benchmarks/antenna45.py ibex --out results/replay45
python benchmarks/compare45.py --out results/replay45
```

route 命令在存在违规时返回非零状态。若已完成导出并写出 checks.json，可继续运行后面的取数命令。独立运行的 QEMU 任务可通过 `python benchmarks/post45.py --watch` 等待导出和自动验收。运行前核验 [输入指纹](../results/ibex_compare/ibex/native45/manifest.json)。
