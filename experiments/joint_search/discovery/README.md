# 从模型提案到可复用的硬件规则

[逐题结果与分析](RESULTS.md) · [全部 PPA](evidence/trials.csv) · [四种对照与消融](evidence/summary.csv) · [训练规则库](evidence/library.json) · [完整对话与物理证据](evidence/cases/) · [部署样例](DEPLOYMENT.md) · [Context/Search/RSI 设计](../../../docs/context-search-rsi.md) · [Context/Search 回放](evidence/context_search_rsi_replay.json) · [single-agent / multi-agent RSI](evidence/multi_agent_rsi_replay.json) · [OpenTitan / Chipyard / BlackParrot 高难盲测](../../../docs/hard-blind-suite.md)

[CandidateManifest schema](../../../docs/CANDIDATE_MANIFEST.md) · [统一 evidence collection](evidence/candidate_manifests.json)

[Staged backend and manager](STAGED_BACKEND.md)

本地 Qwen2.5-Coder 7B 实际参与了数学分解、寄存与数据移动调度的提案。每个通过检查的程序会生成 RTL，进入综合、布局布线、门级验证和寄生提取。下一次请求带回反例及物理指标。发现阶段结束后冻结原语库，再以相同的后端尝试次数比较留出任务。**在这一组测试上，完整反馈没有显示稳定优势。**

## 输入一个任务

在 experiments/joint_search 目录运行。依赖 Python 3.12、Yosys/ABC、Icarus Verilog、Z3 命令、curl 和本地 Ollama 服务。先准备 qwen2.5-coder:7b 模型。[setup.sh](../setup.sh) 安装 OpenROAD、KLayout 并准备锁定的工艺文件和门级仿真库。已准备过环境可直接从 env.sh 开始。

~~~sh
./setup.sh
. ./env.sh
cd discovery
python3 -B optimize.py demo/task.json ../runs/one-fir
~~~

传入新的输出目录。运行器会读取随附的冻结库、测量直接实现，再做 3 次提案，用选型激励选择合格电路。selected.sv 是获选 RTL。result.json 指向实际 final.v 和 final.gds，含时序、功耗、几何与验证结果。若提案均无改善，可保留直接实现。查看 workload/llm.json 能区分模型原答、编译器修正和实际测量。此入口只比较这 4 次尝试，没有免费回退到整套旧库。

[单任务演示](demo/)使用 17 点输入及系数 [15,7,−3,7,15]。独立活动代价为 0.93290，第一条迁移规则入选，后两轮重复。这个例子和主评测分开。

[任务格式和形状](TASKS.md)与仓库中的 op、a、b 三字段保持一致。适用范围为可在此实验后端上实现的小型有符号 INT8 模块。MatMul 两个输入均为动态矩阵，已验证的生成器支持 K 为 2 到 6。FIR 和单通道有效 Conv2D 固定系数，至少有一个非零抽头。输入为单字节串行流，输出为 INT32。Conv2D 为常见的无翻核互相关。不能把单元级 PPA 直接外推到整机或完整语言模型。

## 提案、证明和原语

1. [本机推理](infer.py)使用 Ollama 的 127.0.0.1 接口、JSON 约束、温度 0.65、上下文 4096 和最多 300 个输出词元。[模型摘要](evidence/model.json)记录量化、版本与摘要。无需上传项目或调用云端服务。模型只能返回声明式整数程序，不能执行模型写出的代码。
2. [语言和反馈](language.py)按相同绝对系数分组并把符号折入组和。每个线性程序可构造最多三个带缩放的跨组基底，再用显式剩余系数表示目标。模型自行决定索引、整数系数及归约顺序。若剩余系数不符，编译器找出首个单位向量反例，重算剩余项，下一轮回传错误及修正。[线性编译器](LINEAR.md)根据每个节点的精确系数确定有符号位宽。残差错误、直接命中和仅按构造补全分别登记。
3. [动态 MatMul](BILINEAR.md)在预置的整数剪切恒等式中选系数、K 轴排列、读出或旋转方式、归约树和寄存边界。h 为零时只改调度。另设[开放分解探索](explore/README.md)，要求模型完整给出一对整数变换。两个实验相互独立。
4. [Z3](proof.py)断言原式和候选不相等，在无界整数上要求 unsat。每个新 RTL 在布线前均经 Yosys 展开后的逐拍字级符号检查，核对控制、线性或双线性系数和位宽。发现阶段在入库前追加 Z3，留出模型组在进入后端前做 Z3，随机组在证据核验时追加。最终门网表另做含暂停、复位和极值的逐拍回归。该层是测试覆盖，不能替代完整的门级时序等价证明。
5. [训练规则库](library.py)保留相对同题直接实现降低至少 1% 选型代价、通过检查且映射结构不同的程序体。以带类型的程序体摘要去重，去掉输入特有的剩余系数，迁移时按目标权重重新实例化和证明。门槛相对直接实现，达标只说明值得再试。和强模板比是否有益见[逐条迁移](evidence/transfer.json)。事后归纳的候选单独存放，不反写本轮库。
6. [后端](backend.py)固定每题边界、引脚、5 ns SDC、0.60 放置密度、metal2–3 布线容量扣减 0.30、详细布线种子 42 和单线程工具设置。真实放置和布线由 OpenROAD 生成。模型接收关键路径起点、逻辑深度、扇出、线长、面积、每输出能量和周期，不能改变工艺约束。Nangate45 典型角 1.10 V、25°C，OpenRCX 提取，OpenSTA 计时，检查 129 类 KLayout 规则和金属连通。没有多角签核、封装、SRAM 或片外 I/O 成本。

## 使用追加原语

[late_signed_reduce](evidence/primitive.json) 由两份原始提案提取。调用者需显式选用，检查非零密集核、所有抽头绝对值相同及输出位宽。以 g 表示公共绝对值，先对除当前样本外的带符号数据做平衡归约并保存精确位宽的中间量，再加当前样本的有符号贡献，最后一次按 g 展开移位与加法。没有额外增加接口周期。以下命令输出 dut.sv 和 proof.json，不调用模型或后端。

~~~sh
python3 -B intrinsic.py tasks/holdout/f1.json ../runs/intrinsic
~~~

## 如何读对照

[输入清单](tasks/manifest.json)的 18 个形状与已有记录无交集。2 个 MatMul 和 2 个 FIR 用于规则发现，各 4 次提案。14 个留出任务为 4 个 MatMul、5 个 FIR、5 个 Conv2D。发现阶段完全没有 Conv2D。模型不更新参数，也不能读取其他留出题、对手轨迹或测试能量。这里的未见指本实验的发现集和已归档任务，不能保证预训练语料没有类似问题。

- **完整反馈**和**冻结反馈**都先尝试第一条适用的冻结规则。没有适用规则时，首轮由模型提案。同一初始请求共用一次回答。完整反馈获得自己的逐轮验证和 PPA，冻结反馈只见初始基线、库和自己已提的原始程序。[无库反馈](transfer.py)三轮均从模型提案，不接收迁移原语。
- [随机组](competitors.py)独立运行 2039、7027、10889。抽样域相同，线性比例混合全域取样与系数尺度取样，剩余项由编译器确定。每个种子独立选型，再对三个入选测试代价取几何平均。不会跨三个种子挑最优。
- 同预算模板组用直接实现、balanced、rotate、precompute，线性任务用直接实现、csd、fold、tail。Conv2D 的四种模板从 FIR 延展，原库没有这一算子的同协议物理测量。[另跑全库](supplement.py)补上五个 FIR 的 transpose 和 m3 的 winograd，单列对比。改变输出协议的 early 不适用。
- 每题每组均为基线加 3 次尝试，计 4 个名额。失败、重复和首条迁移都占名额。完全相同的 RTL 可复用物理数据。发现阶段和补充测量另计。相等的是尝试数，实际运行时间、模型调用数和能耗有差异。
- 代价为单元面积、每个有效输出的估算能量、布线后临界周期各自除以同题基线后的几何平均。能量取 200 MHz 下零延迟门级活动，帧长固定。8 帧激励做选择，另用独立 16 帧重算测试代价，均跳过预热帧。频率给出通过和高 1 MHz 失败的边界。独立测量值预先保存，仅选型完成后用于统计。跨题汇总使用配对比值的几何平均。统计检验枚举对数比的符号翻转，样本少且任务有相关性，p 值仅作探索。

## 复核和重跑

在本目录执行。第一组只需 Python 3.12，复核任务、冻结文件、提示、原始回复、程序、全部 RTL 摘要、选型和统计。sha256 清单用于检查文件内容，不提供独立时间证明。

~~~sh
python3 -B make_tasks.py
python3 -B test_discovery.py
~~~

以下命令另需 Z3、Yosys、Icarus 和已生成的仿真单元库。最后两行是互斥的全流程示例，各自使用新目录。重放模式重做 P&R 并要求提示逐字一致，工具版本变动造成物理指标变化时会中止。实时模式重新请求本地模型，种子不能保证跨版本回复一致。

~~~sh
python3 -B test_discovery.py --z3
python3 -B test_linear.py
python3 -B test_bilinear.py --cross
python3 -B explore/validate.py
python3 -B intrinsic.py --verify
python3 -B deployment.py --verify
python3 -B run.py ../runs/replayed --jobs 8 --replay evidence
python3 -B run.py ../runs/live --jobs 8
~~~

[核验脚本](ledger.py)对原始文件复算映射图指纹、引脚与文件摘要，核对面积、活动覆盖、时序频率边界、门级回放、布局与布线证据。[计分脚本](score.py)从这些结果生成表格。Git 包含压缩后的证据摘要、全部模型请求和原始回复、入选 RTL 与节点证书。[本地归档](archive.py)可另存原始 DEF、GDS、SPEF、网表和日志，排除外部工艺链接、仿真程序和波形。

~~~sh
python3 -B ledger.py ../runs/live/raw ../runs/audit
python3 -B score.py ../runs/audit
python3 -B promote.py ../runs/live/raw ../runs/followup 4
python3 -B archive.py ../runs/live ../runs/live.zip
~~~

最后的原语提取实验依赖本次 f1 和 c1 的共同获选程序，使用原始回复重放时可复核。新一轮模型若给出不同程序，提取会拒绝不满足条件的样例。

## Typed IR and sequential equivalence

The next validation layer is exposed through `seq_equiv.py`. It builds an explicit public-output
Yosys miter from a reference `stencil` module and a candidate module. Both
modules receive the same unconstrained `clk`, `rst`, `in_valid`, and signed
`[7:0] pixel` streams. The miter compares `out_valid` and signed `result`
while allowing internal state names and arithmetic graphs to differ.
`sat -seq N -set-init-zero -set-def-inputs -prove ok 1 -verify` checks every
input sequence of N steps from the reset state. A passing result is a bounded
sequential proof. Unbounded equivalence still needs an inductive invariant for
arbitrary frame lengths.

```sh
python3 -B test_seq_equiv.py
./linux_smoke.sh
python3 -B seq_equiv.py ref.sv candidate.sv --steps 12 --certificate seq.json
```

The smoke suite proves the baseline and folded FIR implementations equivalent,
and rejects an arithmetic mutation and an `out_valid` timing mutation. The
Linux entry point checks Python, Yosys, Icarus, VVP and Z3 before running the
offline proofs and deployment replay. It does not run OpenROAD.

## Typed IR and formal provenance

`typed_ir.py` carries the numeric and stream contract with every new candidate. It records the workload shape, signed INT8 inputs, signed INT32 output, exact intermediate width bound, expression, schedule, protocol and preconditions. `backend.run_one` writes `typed_ir.json` before any synthesis attempt and runs `bitvector.py` for dictionary-based arithmetic candidates before OpenROAD.

`bitvector.py` keeps the fast unbounded-integer identity proof and adds a fixed-width obligation. FIR and Conv2D node forms use exact signed interval bounds. MatMul transform and product certificates use their saved ranges, and the transformed coefficient matrix is checked against the identity matrix. A narrowed node, product or output is rejected before P&R. The range proof is complete for the declared linear and bilinear forms. It is separate from the sequential proof.

`status.py` and `status_report.py` separate five stages

- `raw-valid` means the model response satisfies the algebraic schema before compiler repair
- `compiler-repaired` means the compiler found and replaced an invalid residual or completed a deterministic construction
- `rtl-valid` means the generated RTL proof certificate is valid
- `gate-valid` means gate-level regression and physical connectivity evidence are present
- `ppa-win` means the feasible candidate beats its selected PPA reference

The committed [status report](evidence/statuses.json) labels all 346 archived candidates. A single candidate can have both `compiler-repaired` and later `rtl-valid` or `gate-valid` set to true. The report therefore preserves model quality and implementation quality as separate facts.

`seq_equiv.py` builds an explicit public-output miter for two `stencil` modules. Yosys SAT checks `out_valid` and the signed `result` for every unconstrained input sequence from a zero reset state. The default smoke depth is five cycles. The implementation is a bounded sequential proof. Unbounded equivalence still requires an inductive invariant for arbitrary frame lengths.

```sh
python3 -B -m unittest -v test_typed_ir_status.py test_bitvector.py
python3 -B test_seq_equiv.py
python3 -B status_report.py evidence evidence/statuses.json
./linux_smoke.sh
```

`linux_smoke.sh` checks the Linux-available command names and runs the offline proof suite. It passes locally on macOS and on the Ubuntu runner in `.github/workflows/formal-linux.yml`, including the deployment replay with the bundled functional cell model. The exact historical PPA evidence audit remains available as `python3 -B test_discovery.py --z3`; its byte comparison of archived CSV output is kept separate from the portable Linux smoke. OpenROAD P&R is intentionally outside this offline smoke.
