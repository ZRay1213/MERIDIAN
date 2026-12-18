# Meridian Bridge 02 ｜ 计算和存储的两条生成路径

2026 年 12 月 18 日　·　入口为 Meridian-Framework.html　·　工程目录中包含源码、运行输入、检查脚本和归档证据

本例要验证的是能否在用户明确读版本要求之后，利用工作负载和反例选择有状态实现，再从冻结规格重建同一份 RTL。结果限于本例协议、候选库与工作负载。打开 Meridian-Framework.html 可逐拍对照原版 C4、C8 和自动生成的目标字保护方案。算术分支的细节在 DOT.md。

## 一　系统全貌

| 阶段 | 计算路径 | 存储路径 |
|---|---|---|
| 工作负载 | stories260K 点积操作数 | v0.26 单次停顿、周期停顿，另有变长突发与标记数据 |
| 发现 | 扫描两个操作数对完成拍的影响 | 比较 C4/C8，提取两次取数时刻与写时刻的关系 |
| 确认 | 可否交换、固定权重、软件重编码 | 是否必须读到 AR 握手时的旧值、是否允许写等待、最大深度 |
| 规格 | main/spec.json、main/frozen.json | storage/main/spec.json、storage/main/frozen.json |
| 编译 | compile.mjs 生成布尔选路网络 | storage/compile.mjs 发射环形 FIFO、写控制器与连接顶层 |
| 验收 | 乘积、整核写回、周期、选路性质 | 每笔读值、ID、LAST、顺序、背压稳定性、写入副作用、复位和状态转移 |
| 选型 | 预算内最少整核周期 | 先最小化最后一拍读交付时间总和，再最小化写等待总和、FIFO 深度，最后按候选 ID |
| 冻结 | 整核 system.sv 与固件绑定 | memory.sv 可从一份 JSON 加固定编译器和 IP 库重建 |

两条分支共用命令入口、文件和工具调用层、冻结与复核流程。它们有不同的领域规格和生成器。当前没有把 PicoRV32 的外部存储接口物理连接到这个 AXI RAM，也未实现任意网络结构的自动推导。

## 二　存储分支究竟学到了什么

1. 使用 v0.26 固定的 AXI RAM、AXI 读寄存器、AXIS 寄存器及 FIFO、skid buffer。本机重新编译 C4 与 C8，在 3,072 个配对场景中，读完成拍全部相同，读值有 135 对不同。其中单次停顿 98/2,048，周期停顿 37/1,024。重跑的取数拍、交付拍、数据及差异标签与原 Trials.csv 对应列逐行相同。
2. 在前 1,024 个单次停顿场景中，允许对最早与最晚取数、最早与最晚交付和结束时刻作比较。共 231 个最多含两个原子的候选。按候选分歧查询 7 个已采集标签，得到唯一规则 min(S4,S8) ≤ W < max(S4,S8)。Z3 复查候选存在及排他性。当写掩码确实改变该字且 RAM 同拍读旧值时，区间内的写能让两版读值不同。7 是离线标签查询数，采集成本仍包含全部仿真。
3. 规则描述了何时会出现版本分歧。它没有给出应用必须用哪一版。本次演示明确假设必须读到 AR 握手时的旧值，允许延迟 W，FIFO 深度上限为 8。意见未定会输出 ASK，既要求旧值又不准延迟写时返回 BLOCK，均不发射发布版。未来可加入写缓存、版本存储等候选解决后一种冲突。
4. 编译器只识别已支持的半开区间规则与读优先语义。基于这个条件、确认需求和资源约束，在预设结构中搜索。生成的控制器依靠 RAM 输出通道发生握手这一可见事件，保守确认目标已被取走。程序没有从零发明 FIFO 算法，也没有仅凭端口无先验地学习任意状态机。内部 RAM 取数探针只用于离线发现和测试，生成的硬件不读取它。

## 三　生成的状态和协议范围

- 读路径为原版 RAM → axi_register_rd → axis_register → 自生成环形 FIFO → skidbuffer。读数据 32 位、ID 8 位、LAST 1 位、RESP 2 位，合成一个 43 位字。每个候选按深度生成读写指针、占用量、存储及满时同时出入队逻辑。自生成的 FIFO 与原 axis_fifo 的流水级不同，不能假设两者同深度就同拍取数。
- 写保护保存读区间终点、下一个未确认字、在途标志和待写地址。写目标落在未确认区间时不给 W 握手。RAM 的 R 通道每成功交接一字，区间向前收缩。地址已脱离区间就允许写入，无须等下游消耗整个读突发。原版取数与 RAM 输出交接可能相隔多拍，因此这条策略不保证写入最早。
- 单时钟，15 位字节地址，32 位对齐 INCR，1–32 拍读，不跨 4 KiB，一次一个在途读。单字写，写地址与读地址同时或随后握手，每案一次冲突或非冲突写。支持字节掩码。复位冲刷通道、禁止复位边沿写入、保留 RAM 数据。调用方必须满足边界，接口未实现对越界或不支持突发的完整错误处理。
- 进度依赖下游最终拉高 RREADY，且不能以写完成为读响应接收的前提。未证明跨主机、多个并发 ID、任意活性、缓存一致性或跨时钟。若业务不能接受这些依赖，不能直接部署此保护器。

## 四　实测结果

| 旧值主例，2,048 案 | 非旧值次数 | 累计推迟写入的拍数 | 最长等待 |
|---|---:|---:|---:|
| 深度 8，直接放行 | 480 | 0 | 0 |
| 深度 8，等最后一个读交付 | 0 | 60,576 | 63 |
| 深度 2，按目标字 | 0 | 23,084 | 58 |
| 深度 4，按目标字 | 0 | 17,416 | 56 |
| 深度 8，按目标字 | 0 | 8,196 | 52 |

每行的最后读交付拍总和都是 92,160。按目标字、深度 8 比等整个读结束少等 52,380 拍，减少 86.47%。分母为全部案例的额外写等待拍数，并非系统总运行时间。深度 2/4/8 是本次候选集，未搜索全部结构。短突发 96 案的按字策略三个深度各等 144 拍，选深度 2。在同一组长负载允许任意读版本并禁止延迟写时，选无保护深度 2，有 834 案读到新值。这些新值符合放宽后的条件，不能用于要求旧值的应用。

- 主例选型后再测 1,024 个周期停顿场景、384 个确定种子的变化场景、128 个逐字写入不同标记的场景。三组旧值违约均为 0。周期停顿组也用于前期验证原版差异规律，并非全新盲测。
- 原版与生成版分开计数。原版 135 是两种 FIFO 深度之间的读值差异数；生成版 480 是直接放行、深度 8 时不符合旧值要求的次数。
- 逐字案例覆盖多轮指针回绕及背压。每案还检查写响应、有效字节和写后读回。额外有在途读写复位场景。这些有限实验不能排除全部协议错误。

## 五　工具与证据

| 工具 | 本次实际执行内容 | 证据目录 |
|---|---|---|
| Node.js 22.24.0 | 编译、选择、散列比对、逐案汇总 | storage/main/decisions.csv，frozen.json |
| Icarus Verilog 14 开发版、vvp | 原版和生成版仿真、独立校验读写 | storage/evidence/pairs.csv，storage/main/candidates/*/trace.csv |
| Z3 4.15.5 | 限定语法内的规则唯一性，预期 sat 后 unsat | storage/evidence/unique.smt2 |
| Yosys 0.71+245 SAT | FIFO 复位与合法环形状态的一步归纳。检查占用、指针、任意槽写入与保持、前端数据、停顿稳定性 | storage/main/formal/fifo_*.log |
| Yosys SAT | 控制器对独立参考计数器做 12 步有界检查。符号读起始字 0–255，写目标字 0–511，读长 1–32，复位后单事务 | storage/main/formal/guard_bmc.log |
| Yosys 故障对照 | 停止读指针推进、绕过写保护，均应找到反例 | 两份 mutant.log 的 FAIL 是预期证据 |
| Yosys 综合与 Icarus | 生成的 FIFO、保护器分别综合为 715、284 个通用单元，将这两个模块替换为网表，其他 IP 保持 RTL。三组共 1,536 案的记录完全相同 | storage/main/gates 与 storage/main/tagged |

仅涉及两块新逻辑的通用网表和逐案事件记录。没有运行全 AXI 系统无界证明、STA、布线、功耗或 FPGA 板测。Lean、OpenSTA 和 nextpnr 不属于本次执行链。

## 六　运行方式

在解压后的工程根目录运行。Node.js 22 无需 npm 安装。仿真和证明需在 PATH 提供 iverilog、vvp、yosys、z3。本机可先在 PowerShell 当前窗口设置以下变量。

~~~powershell
$cad = 'TOOLS_ROOT\runtime\oss-cad-suite-20261214\oss-cad-suite'
$env:Path = "$cad\bin;$cad\lib;$env:Path"
~~~

### 核对存档及独立发射

~~~powershell
node test.mjs
node storage/test.mjs
node storage/emit.mjs storage/main/frozen.json rebuilt
Get-FileHash rebuilt/memory.sv, storage/main/release/memory.sv
~~~

存储独立发射只需要 util.mjs、storage/emit.mjs、storage/compile.mjs、storage/ip 和冻结规格。预期整合顶层 SHA-256 为 5e13f11cda5a57d5fe83e6ea05446ce61ca3430af07d277ea00c88481b299270。顶层模块名 meridian_memory，memory.sv 已含所有子模块，不能再同时编译分拆的 fifo.sv 与 guard.sv。

### 重新测量、学习、选型、证明、综合网表回放

~~~powershell
node meridian.mjs memory run fresh
node meridian.mjs memory check fresh/main
~~~

可用以下分步骤命令取代上面两行。每次使用新的输出目录，硬件求解可能运行数分钟，超时或无结论时视为未通过。只有 report.json 标记 PASS 且 check 成功才算完整验证。遇到 ASK 或 BLOCK 只生成决策记录。

~~~powershell
node meridian.mjs memory discover fresh-evidence
node meridian.mjs memory build fresh-evidence old-run storage/examples/old.json
node meridian.mjs memory build fresh-evidence short-run storage/examples/old.json storage/examples/short.json
node meridian.mjs memory build fresh-evidence either-run storage/examples/either.json
node meridian.mjs memory build fresh-evidence ask-run storage/examples/unknown.json
node meridian.mjs memory build fresh-evidence blocked-run storage/examples/blocked.json
~~~

自定义工作负载为 JSON 二维数组。每行依次为突发拍数、首次允许接收拍、就绪周期、每周期接收拍数、目标字下标、请求写入拍、四位掩码和数据模式。0 模式初值零，1/2 为变化数据，3/4 额外逐字标记。读地址握手为第 0 拍，AW 在请求写入前一拍，W 等至实际握手。目标下标超过读长用来测试无地址冲突。允许范围见 storage/replay.mjs。

归档路径为 storage/main、storage/short 和 storage/relaxed/main。可用 node storage/framework.mjs 从已归档记录重新生成离线框架页。原版 v0.26 上游文件散列、版本链接和许可保留在 storage/ip。
