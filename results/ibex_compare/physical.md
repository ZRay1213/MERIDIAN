# 两套整机的物理实现记录

Nangate45，5 ns，初始利用率 42%。空缺项表示没有该阶段的有效报告。时序裕量以 ns 计。

| 检查项目 | PicoRV32 | Ibex |
|---|---:|---:|
| 已进入阶段 | DONE | DONE |
| 布线前门级回放 | 通过 | 通过 |
| 时钟树综合后建立裕量 | 1.964856 | 0.621201 |
| 时钟树综合后保持裕量 | 0.082717 | -0.190654 |
| 时钟树综合后面积 µm² | 66048 | 65393 |
| 全局布线后建立裕量 | 1.948583 | 0.564012 |
| 全局布线后保持裕量 | 0.085719 | 0.047721 |
| 全局布线后面积 µm² | 66048 | 65396 |
| 全局布线后电气约束违规 | 56 | 123 |
| 详细布线各轮违规数 | 26527 → 16915 → 16115 → 2320 → 303 → 71 → 9 → 9 → 0 | 27546 → 17502 → 15528 → 2667 → 538 → 158 → 33 → 17 → 14 → 2 → 2 → 0 |
| 详细布线检查 | 通过 | 通过 |
| 未布线多端网络 | 0 | 0 |
| 线长 µm | 1047709 | 994996 |
| 过孔 | 306963 | 309158 |
| 提取网络 | 40536 | 39281 |
| 电阻段 | 205407 | 205655 |
| 电容 | 205407 | 205655 |
| 耦合电容 | 566324 | 567691 |
| SPEF 网络 | 33722 | 32974 |
| 逐名匹配的多端网络 | 33722 | 32974 |
| 未解释的寄生缺失 | 0 | 0 |
| 部分标注 | 0 | 0 |
| 回读后建立裕量 | 1.963295 | 0.506819 |
| 回读后保持裕量 | 0.085193 | 0.081019 |
| 建立 TNS | 0 | 0 |
| 保持 TNS | 0 | 0 |
| 电气约束违规 | 279 | 317 |
| 最大电容超限 | 277 | 316 |
| 转换时间超限 | 2 | 1 |
| OpenROAD 天线违规网络（LEF 缺少规则） | 0 | 0 |
| KLayout 天线标记 | 6 | 10 |
| KLayout 其余规则标记 | 0 | 0 |
| 电源连通 | 通过 | 通过 |
| GDS 规则违规 | 6 | 10 |
| LVS 断路 | 0 | 0 |
| LVS 短路 | 0 | 0 |
| LVS 缺失端子 | 0 | 0 |
| 分层 LVS | 通过 | 通过 |
| CDL 与布线后网表相符 | 通过 | 通过 |
| 布线后门级回放 | 通过 | 通过 |
| 布线后单元面积 µm² | 66048 | 65396 |
| 无向量功耗估计 mW | 22.1 | 36.2 |
| 活动标注引脚 | 122041 | 122979 |
| 工作负载功耗 mW | 18.28012 | 17.25056 |
| 工作负载能耗 nJ | 1244.60197 | 2381.267302 |
| 全部物理检查 | 未通过 | 未通过 |

全局布线使用估计寄生。回读时序使用详细布线后由 OpenRCX 提取的 SPEF。工作负载功耗使用最终网表上全部 55 条输出产生的活动数据，以单独的 OpenROAD 进程重新加载数据库、SPEF 和 SAIF。

## PicoRV32

[OpenROAD 日志](picorv32/native45/retry10/result-pos8/run.log) · [输入指纹](picorv32/native45/manifest.json)

[初次失败](picorv32/native45/result/run.log) · [恢复脚本](picorv32/native45/retry10/input/run.tcl) · [恢复指纹](picorv32/native45/retry10/resume.json)

[物理检查明细](picorv32/native45/checks.json)

[建立时序](picorv32/native45/retry10/result-pos8/post.setup.rpt) · [保持时序](picorv32/native45/retry10/result-pos8/post.hold.rpt) · [电气约束](picorv32/native45/retry10/result-pos8/post.limits.rpt) · [规则检查](picorv32/native45/retry10/result-pos8/final.drc.json) · [分层 LVS](picorv32/native45/retry10/result-pos8/lvs.json) · [门级回放](picorv32/native45/retry10/result-pos8/gate.log)

[活动功耗](picorv32/native45/activity-power.json) · [独立回读](picorv32/native45/retry10/pin_power/result/run.log)

[天线标记定位](picorv32/native45/antenna-markers.json)  clk 有 5 个标记，rstn 有 1 个标记

[寄生参数覆盖](picorv32/native45/spef-coverage.json)

[版图、SPEF 和网表归档](../../artifacts/Meridian-picorv32-Nangate45.zip) · [逐文件校验值](picorv32/native45/archive.json)

## Ibex

[OpenROAD 日志](ibex/native45/retry10/result-pos8/run.log) · [输入指纹](ibex/native45/manifest.json)

[初次失败](ibex/native45/result/run.log) · [恢复脚本](ibex/native45/retry10/input/run.tcl) · [恢复指纹](ibex/native45/retry10/resume.json)

[物理检查明细](ibex/native45/checks.json)

[建立时序](ibex/native45/retry10/result-pos8/post.setup.rpt) · [保持时序](ibex/native45/retry10/result-pos8/post.hold.rpt) · [电气约束](ibex/native45/retry10/result-pos8/post.limits.rpt) · [规则检查](ibex/native45/retry10/result-pos8/final.drc.json) · [分层 LVS](ibex/native45/retry10/result-pos8/lvs.json) · [门级回放](ibex/native45/retry10/result-pos8/gate.log)

[活动功耗](ibex/native45/activity-power.json) · [独立回读](ibex/native45/retry10/pin_power/result/run.log)

[天线标记定位](ibex/native45/antenna-markers.json)  index[1] 有 3 个标记，index[6] 有 1 个标记，clk 有 1 个标记，index[3] 有 3 个标记，load 有 1 个标记，index[5] 有 1 个标记

[寄生参数覆盖](ibex/native45/spef-coverage.json)

[版图、SPEF 和网表归档](../../artifacts/Meridian-ibex-Nangate45.zip) · [逐文件校验值](ibex/native45/archive.json)
