# Meridian 原生 ASIC 实验复现

本包面向 Linux x86-64。解压到没有空格的目录，在 native 目录运行。请使用清洁的工作副本，避免复用旧输出。当前实验输入为 phys/examples/mixed.json。硬件接受完整的 128 个装载周期，随后执行 LB、MUL、ADD 与结果写回。只适用于受限的有符号 INT8 归约和此次 32 个输出的程序集。

## 环境和入口

OpenROAD e1af4a192d，KLayout Python 0.30.14，Python 3.11，Node 22，Yosys 0.71+245、ABC、Icarus Verilog、yosys-smtbmc、Bitwuzla、Lean 4.8。将工具置于 PATH。若 OpenROAD 路径不同可设置环境变量 OPENROAD。所有 Tcl 由 vm.py 中的 local_run 调用本机二进制执行。Windows 实测使用断网 Linux 虚拟机内相同的 ELF 和 Tcl。发行包不包含 QEMU、内核、Linux 系统或 OpenROAD 安装程序。Linux 本机入口供移植，原始实测记录请看证据包。

~~~bash
cd native
export PYTHONPATH="$(cd ../phys && pwd):$PYTHONPATH"
python3 pipeline.py
python3 pinpower.py parallel-eco serial-eco balanced
~~~

可分开运行 python3 pipeline.py baseline、python3 pipeline.py budget、python3 pipeline.py speed。budget 依赖 baseline 的物理日志和同一批镜像。speed 独立跑模块时序实验，接回整机复核程序时也需要 baseline 的镜像。运行结束后用 python3 timeline.py 导出事件。pinpower.py 读取这些事件，使用 482 对操作数产生 VCD 并以回读的寄生数据估计功耗。程序采用单线程物理后端，软件仿真虚拟机上可能需要较长时间。不同版本的布局器与映射器会改变结果。

## 检查与反馈

- Python 入口按实验阶段串联。学习器、签名约束、IP 和程序生成在 phys。综合与映射读 Nangate45 典型库。物理入口为 flow.tcl。终点检查另起进程执行 audit.tcl，读取 ODB 与 SPEF。
- repair.py 从原始总标准单元面积读取约束，超过 58,000 µm² 时旁路缓存并关闭寄存器堆双读口。只处理已经学到的直接可见内存 A。通过同镜像比对、程序输出及控制时序、有界检查后，再独立评估候选。节省面积会牺牲性能。
- timing.py 在独立乘法器的 setup 失败后切换乘法算法。margin.py 以 30 ps 为实验裕量目标，若不足就将下一次加数提前寄存。常量网遇到 DRT-0305 时重新映射到物理 tie 单元。门级全域仿真覆盖 256 × 256 组输入。integrate.py 将相同运算单元放回实际 SoC。后两种乘法器版本的整机证据覆盖 RTL 到映射门级和有界检查。
- eco.py 比较单元边界和 LEF 宽度。发现 FILLCELL_X2 不一致时，从详细布线数据库排除该填充单元，重建填充并复核信号与电源布线。若前后连线不一致，脚本停止。保留原始缺陷报告。
- devices.py 与 lvs.py 比较单元 MOS 和顶层连接。顶层版图定位依赖 DEF，网络取自 GDS。单元体端按电源约定隐含处理。门级网表和 CDL 有共同的 OpenROAD 数据库来源，另用程序与软模型核验。负例可对任一已有结果运行 python3 lvs.py 目录名/result --controls。时序、DRC、LVS 报错分别记录，不允许通过放宽时钟或删规则消除。
- qualify.py 编码判定，检查外部验证与独立 STA 回读。post.py 负责独立验证和活动记录。必须查看命令退出状态，result/metrics.json 是物理检查子集，fresh/result/metrics.json 为独立回读，qualification.json 汇总。规格仅在给定假设与有限候选结构内自动改写。遇到未知 LVS、时序或 DRC 失败会保留结果供诊断。

## 规则与来源

[OpenROAD 详细布线](https://openroad.readthedocs.io/en/latest/main/openroad/drt/README.html)提供路由及标记。[OpenRCX](https://openroad.readthedocs.io/en/latest/main/openroad/rcx/README.html)提取布线寄生。[KLayout](https://www.klayout.de/doc/code/class_LayoutToNetlist.html)抽取几何连通性。工艺输入来自 [ORFS Nangate45](https://github.com/The-OpenROAD-Project/OpenROAD-flow-scripts/tree/master/flow/platforms/nangate45)。二进制来自 [lln-openroad](https://pypi.org/project/lln-openroad/)。保留各文件原有许可条款。FreePDK45 Python 规则含已知未覆盖项，体端、封装、IR drop、电迁移、工艺角、串扰与制造可行性均需额外签核。
