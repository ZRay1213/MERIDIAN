# MERIDIAN 的 Context、Search 与 RSI 设计

MERIDIAN 已经有候选生成、Typed IR、位宽证明、RTL 检查、门级回放和 PPA 反馈。下一阶段的目标不是把所有工作拆成更多 agent，而是让系统根据任务结构决定何时并行、让每个 agent 只看到完成当前动作所需的上下文，并把有效的改进沉淀成可回滚的系统更新。

## 外部系统给出的可用原则

- OpenAI 的多智能体文档把并行、独立上下文和根 agent 的结果合并作为主要收益，同时提醒共享可变状态和强顺序依赖的任务不适合盲目拆分。[OpenAI Multi-agent](https://developers.openai.com/api/docs/guides/responses-multi-agent)
- OpenAI 的 agent 指南把模型、工具和指令分开，并建议先用最强模型建立 eval 基线，再按能力、成本和时延替换模型。它也把 manager 和 decentralized 两类协调方式分开。[OpenAI agent guide](https://openai.com/business/guides-and-resources/a-practical-guide-to-building-ai-agents/)
- Anthropic 的研究系统使用 lead agent 加并行 worker。它强调研究任务需要动态改变搜索路径，并指出多智能体系统会显著增加 token 消耗，应该把并行能力留给高价值、宽搜索和工具较多的任务。[Anthropic multi-agent research](https://www.anthropic.com/research/multi-agent-research-system)
- Anthropic 的 context engineering 建议保留轻量引用，在需要时通过工具加载内容，并结合 compaction、结构化笔记和多智能体隔离处理长任务。[Anthropic context engineering](https://www.anthropic.com/research/effective-context-engineering-for-ai-agents)
- Google DeepMind 的 AlphaEvolve 将 LLM 提案、自动 evaluator、程序数据库和进化式选择组合起来。它把 evaluator 固定成搜索边界，让候选可以大规模并行探索。[AlphaEvolve](https://deepmind.google/blog/alphaevolve-a-gemini-powered-coding-agent-for-designing-advanced-algorithms/) [AlphaEvolve paper](https://storage.googleapis.com/deepmind-media/DeepMind.com/Blog/alphaevolve-a-gemini-powered-coding-agent-for-designing-advanced-algorithms/AlphaEvolve.pdf)

## MERIDIAN 的目标架构

```text
                         immutable contract
                                │
                  ┌─────────────┴─────────────┐
                  │       Context Plane        │
                  │ refs / hashes / retrieval │
                  └─────────────┬─────────────┘
                                │ bounded packet
                       ┌────────▼────────┐
                       │ manager / router │
                       └───┬────┬────┬────┘
                           │    │    │
                    algorithm schedule backend
                           │    │    │
                       ┌───▼────▼────▼───┐
                       │ Search Plane     │
                       │ beam / UCB / EA  │
                       └────────┬─────────┘
                                │ candidate
                 raw → typed → bitvector → RTL → gate → PPA
                                │
                       evaluator and evidence ledger
                                │
                       holdout promotion gate
                                │
                  candidate / policy / context update
```

### Context Plane

`context_store.py` 是第一版基础设施。它只索引根目录以内的文件，保存路径、类型、标签、大小和 SHA-256。agent 收到 `ContextPacket`，其中包含任务目标、契约摘要、预算、候选状态和有限的 artifact 内容。其余文件只能通过引用按需加载。装载时按 artifact priority 排序，低优先级证据保留引用而不占用上下文。

建议把上下文分成五层

1. **Contract**。workload shape、数值范围、协议、工艺、时钟和不可修改的验收规则。
2. **Evidence**。反例、STA、RCX、DRC、LVS、功耗和已验证的原语。只传摘要和引用，除非当前动作需要原文。
3. **Candidate**。当前数学分解、Typed IR、调度、父候选和状态标签。
4. **Search state**。剩余预算、Pareto 前沿、失败原因、重复指纹和待探索角色。
5. **Working memory**。本轮假设和下一步动作。它是可丢弃的，不能覆盖 evidence 或 contract。

这使得一个 agent 可以先取 bit-vector 反例，另一个 agent 可以只取后布线关键路径和拥塞摘要。两者不需要共享整段对话，也不应该直接改同一个工作树。

### Search Plane

`search_policy.py` 提供三件事

- `SearchBudget` 统一约束模型调用、P&R 次数、墙钟时间和并行度。
- `ParetoArchive` 保留面积、能量和周期的可行前沿，不把一个加权分数当成唯一真相。
- `SearchScheduler` 对 algorithm、schedule、backend 三个候选角色做 UCB 分配。critic 是独立审计池，通过 `choose_audit()` 读取已有候选、反例和证据，不生成新 spec，也不消耗候选预算。

第一轮离线对照已经记录在 `evidence/context_search_rsi.json`。6 个任务覆盖 MatMul、FIR 和 Conv2D。固定枚举的 24/24 个候选通过 admission。把 critic 错误地放进候选池后只有 18/24。拆成 proposal pool 和 audit pool 后，18/18 个候选通过，且每题额外保留一次 critic 审计。这里使用的是证书代理指标，没有运行 OpenROAD，因此不能把 457.37 当成真实 PPA。`bench_context_search.py` 可以重放 3 个 proposal 加 1 个 critic 的版本，结果写入 `evidence/context_search_rsi_replay.json`。

后续接入 `auto_iterate.py` 时，候选仍然必须经过现有准入顺序。raw-valid、compiler-repaired、rtl-valid、gate-valid 和 ppa-win 保持独立。失败候选仍然进入 ledger，供 critic 归因，不能因为编译器修好了就把原始回答改写成 raw-valid。

## RSI 应该改进什么

这里的 RSI 先定义为“系统可以根据可复现反馈改进自己的候选、搜索策略和上下文策略”，不直接允许它修改 evaluator 后继续给自己打分。

### 四种改进对象

| 对象 | 可自动晋升 | 必须保留的证据 |
|---|---|---|
| candidate | 可以 | 形式化、门级、PPA、holdout、父候选和 hash |
| search policy | 可以 | 同预算对照、跨 workload、搜索成本和回归 |
| context policy | 可以 | 检索命中率、token/时延成本、holdout 和失败归因 |
| evaluator | 只提案 | 版本化差异、旧结果重放和人工复核 |

`rsi_gate.py` 已经实现第一版晋升约束。提案必须基于当前 revision，有非空 artifact hash，通过 holdout，没有回归，资源消耗不超过预算。evaluator 变化额外要求 reviewer id 和外部 approval artifact。旧评测重放仍应作为 evaluator 晋升前的下一层门。

### RSI 闭环

```text
Diagnose → Propose → Evaluate → Compare → Promote or Revert
```

`Diagnose` 读取失败的结构化原因。`Propose` 可以修改分解、调度、检索策略或 agent 路由。`Evaluate` 使用固定 evaluator 和隐藏的 holdout workload。`Compare` 同时记录 PPA、证明通过率、搜索成本和未见任务迁移。只有晋升门通过才写入 rule library 或 policy registry。

## 多智能体的使用边界

第一版建议使用 manager 加受限 worker，而不是无边界 swarm

- algorithm worker 只提出数学等价分解
- schedule worker 只提出调度和寄存边界
- backend worker 只解释 PPA 和后端反馈
- critic worker 只生成反例、检查证据和寻找 reward hacking
- manager 负责分配预算、合并结构化结果和触发下一阶段

适合并行的是不同数学假设、不同 workload、独立后端配置和独立证据复核。依赖同一共享状态的连续修复、同一份版图的顺序 ECO 和唯一的 formal counterexample 路径应保持单链执行。

每个 worker 使用临时目录或独立 git worktree。它只能通过 schema 化消息返回候选、证据引用、状态和下一动作，不能把自然语言判断直接写入规则库。

## 近期实现顺序

1. 把 `ContextStore` 接入 `auto_iterate.py`，替换整段 prompt 拼接。
2. 将现有候选记录转换成 `Candidate`，让 Pareto archive 取代单一 `ppa_cost` 排序。
3. 用 SearchBudget 控制模型调用和 OpenROAD 次数，先完成单 agent 的 UCB 搜索。
4. 加入三类 holdout。新 MatMul、新 FIR 和未见 Conv2D，各自冻结 workload、工具和 evaluator。
5. 只在单 agent 基线稳定后打开并行 worker，并做 token、墙钟时间和 PPA 的同预算比较。
6. 引入 `rsi_gate.py` 的 policy/context 提案晋升流程，最后才考虑 evaluator 的受控变更。

## 第一阶段的衡量方式

系统升级需要同时看四个量

```text
quality = feasible PPA + formal pass rate + holdout transfer
cost    = model calls + backend runs + wall time
robust  = negative-control detection + repeated-seed variance
trust   = provenance completeness + evaluator immutability
```

只提高单个任务的面积，或者只提高模型输出的通过率，都不能单独算 RSI 成功。真正的成功应当表现为在固定预算下，未见 workload 的可行 Pareto 前沿改善，同时证据链和 evaluator 没有被修改。
