# 实验证据目录

2026-12-18 17:37（UTC+8）停止。原版与面积版整机停在详细布线首轮 20% 和 30%。当时分别有 0、4,959 个临时标记，不能据此判断最终 DRC。完整控制台日志和输入网表已归档。虚拟机结束前没有导出中途数据库，整机无最终版图、寄生文件或布线后 STA、DRC、LVS 结论。详见 stop.json。

- full 和 cost 分别为原版和缓存旁路、单读口版整机，console.log 是实际 OpenROAD 控制台记录。缺少 result/final.spef 或 final.gds 时，不能将全局布线估计视作布线后结果。文件中可能包含较早的 OpenROAD 警告，请按最终状态和独立复查判定。
- ctrl 是独立小控制器，包括两次金属故障注入。parallel、serial、balanced 是独立乘法器，时钟 0.62 ns。目录后缀 -eco 代表仅重新填充的版图，lineage.json 保存详细布线数据库哈希与逐段比较。parallel 保留真实的 WELL.4 故障和负时序。balanced/before-hilomap.log 保留常量网被拒的记录。
- result/ 包含各自的版图、网表、寄生、路由、STA、DRC 和 LVS 数据。post.setup.rpt 和 post.hold.rpt 是路径报告。lvs.json 记录晶体管与顶层比较。fresh/result/ 为独立进程重读 ODB 与 SPEF 后的复核。annotation.json 区分空载和未解释的寄生缺口。未标注的原始驱动数量也保留在 annotation.rpt。
- pinpower/result/ 为模块独立功耗。VCD 来自真实程序轨迹的 482 对乘法操作数，含 2 拍复位和每次 1 拍等待，不含整机空闲和装载。0.62 ns 下并行版存在负余量，该数据只能作活动模型对照。没有对模拟延时或毛刺进行功耗签核。
- soc/baseline、soc/area、soc/serial、soc/balanced 是四版整机前端和验证。soc/*/flow/results/Abin/ 有实际 RTL 和镜像，commits.csv 为每个输出对应的程序周期。trace/ 下保留 ISSUE、PRODUCT、BUS 和 RETIRE。gate_pre 是面积版映射后单独运行的 Icarus 四态验证。
- proof/system.csv 记录 ABC 的实际检查帧数和故障注入。每类程序选择一个样例，只把最后一个权重字节设为符号量。Lean 的 all_events 针对发现的有限内存模型和指定抽象之间的等价。SMT 只对局部协议作 21 帧检查。它们均不构成完整处理器对全部程序的证明。
- SHA256.json 为本压缩包的文件校验清单。证据保留原实验目录，单独的复现包包含可运行脚本与工艺输入。
