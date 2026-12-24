# 固定权重 FIR 和二维互相关的算术程序

[编译与证明](linear.py) · [回归测试](test_linear.py)

## 计算和接口

`linear.generate(q, spec)` 返回可综合的 `stencil` 模块和 JSON 兼容的证书。`q["a"]` 只确定帧的形状，INT8 数据从 `pixel` 引脚输入。`q["b"]` 是设计时确定的有符号 INT8 权重。生成器按各项精确的有符号范围检查 INT32 输出。

- `op="fir"` 接受长度为 L 的向量和 K 个系数。第 K 个有效输入起，每拍输出 $y[t]=\sum_i b_i x[t-i]$，总计 $L-K+1$ 个输出。
- `op="conv2d"` 接受 H×W 图像和 R×S 权重。按行输入，无补零，步幅为 1。$y[u,v]=\sum_{i,j} b[i,j]x[u+i,v+j]$，窗口右下角的输入在上升沿被接收，同一边沿后寄存输出，卷积核保持原方向。每帧 $(H-R+1)(W-S+1)$ 个结果。

`rst` 同步高有效，重启位置计数且清除 `out_valid`。`in_valid=0` 使输入位置与数据状态保持，并在该边沿压低 `out_valid`。连续两帧之间不需要空拍。只在 `out_valid=1` 时读取 `result`。跨帧历史由有效窗口掩码隔离。

`linear.variants(q)` 提供 `baseline` 直接乘加、`csd` 规范带符号数字移位求和、`fold` 按系数绝对值折叠、`tail` 历史项先归约四种模板。FIR 另有 `transpose` 转置结构。模板与下述程序具有一致的逐拍接口。

## 程序如何表示分解

按不同非零权重绝对值降序列出 $a_0,\dots,a_{m-1}$。$G_i$ 为每个绝对值为 $a_i$ 的输入乘原始符号之后的和。`cert["groups"]` 提供该顺序。模型可以给出任意多行 `[i,j,h,t]`，每行得到 $t(G_i+hG_j)$。允许跨组组合、反向使用及重复引用。相同的 $(i,j,h)$ 共用一个中间节点。最后按下式核对每组的目标权重。

$$
a_k=r_k+\sum_{p:i_p=k} t_p+\sum_{p:j_p=k}h_p t_p .
$$

索引从零开始，要求 $i\ne j$，$h\in\{0,\pm1,\pm2,\pm3,\pm4,\pm5,\pm8\}$，$|t|\le128$，$|r_k|\le2048$。省略 `residual` 时由等式反推，显式给出则每组必须完全一致。`t=0` 跳过该行。简写 `atoms=[[h,t], ...]` 顺次指定 $(0,1),(2,3),\dots$ 的相邻组，长度必须为 $\lfloor m/2\rfloor$，未配对组保留原权重。所有乘常数都用带符号数字实现。

例如旧 6×6 的盒核加中心权重为 $[2,1]$，$G_0$ 是中心，$G_1$ 是其余八个像素之和。程序中第一行产生 $G_1+2G_0$，两个残差都为零。在当前目录运行下方示例即可编译并检查该程序。

```python
from test_linear import STENCIL
from linear import generate, prove

spec = {"program": [[1, 0, 2, 1]], "residual": [0, 0], "tree": 1, "late": True}
rtl, cert = generate(STENCIL, spec)
assert prove(STENCIL, rtl)["outputs"] == 16
```

`tree=0` 相邻平衡归约，`tree=1` 优先合并估计逻辑深度小的子树，`tree=2` 优先合并所需位宽小的子树。`late=True` 在组内与最终求和时，先单独合并历史项，再与依赖当前输入的项合并。`late` 保持模型指定的基底组合。`depth` 为表达式深度估计，不能据此判定电路的实际关键路径或功耗。

对每个中间节点，用其延迟系数向量 $v$ 计算完整 INT8 输入域的最小值和最大值。上下界分别为 $\sum_i\min(-128v_i,127v_i)$ 与 $\sum_i\max(-128v_i,127v_i)$。先用所有带符号数字展开后的绝对值之和界定表达式工作位宽，再把需要保留的节点收窄到安全位宽，避免大数相消前截断。程序证书含 `program`、`residual`、`nodes`、`reconstructed` 及 RTL 的 SHA-256。

## 验证覆盖与限制

`linear.prove(q, rtl)` 直接把 RTL 交给 Yosys 执行 `proc; opt_clean; check -assert`，读取 JSON 网表，复用 [字级解释器](../fir_dev/prove.py)。证明器不读取生成证书。它把每个有效输入替换成不同的形式变量，从任意数据寄存器初值开始，沿网表传播整数线性式并检查位宽。每个输出边沿核对有效位和系数向量。二维参考独立枚举原始窗口坐标。另检查复位、每个位置的停顿保持及帧末控制状态回绕。这一验证针对生成器使用的线性算术和控制单元。无法解释的网表会抛出异常。此验证不覆盖工艺映射后或布局布线后的网表，也不证明 PPA 最优。

运行 `python3 -B test_linear.py` 需要启用 Python 断言、Yosys、Icarus Verilog 和 vvp。开发回归只读取旧的 `fir3`、`fir6`、`fir6b`、`fir6edge`、`fir8`、`fir16` 及旧 `physical-five` 的 `blind_random_s17` 第 9 题 6×6 输入。每题测试全部模板加 6 个程序，共 76 份设计，Yosys 网表核对 1,524 个有效输出位置，RTL 仿真核对 14,444 拍和 9,068 个有效输出。测试覆盖连续帧、停顿、中途复位、正负输入极值、相消的大中间值、相邻与非相邻组合及重复基底。另有 11 个非法规格和 3 个故意破坏系数、列门限、停顿保持的 RTL 负例，均已被拒绝。旧二维核本身对称，单靠该样例无法区分翻核与原方向，参考实现显式使用原始窗口坐标。
