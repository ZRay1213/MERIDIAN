# 任务拆分与先验冻结

[生成器](make_tasks.py) 为 18 个任务分别指定种子、输入形状和权重类型，一次写入训练集和留出集。全部输入在本轮实验运行前冻结，未依据后端结果挑选或替换。训练集只含两个 MatMul、两个 FIR。留出集有四个 MatMul、五个 FIR 和五个 Conv2D，用最后一组检验跨算子迁移。这里的训练集用于发现优化方法。后端活动率估计中用来选择或评估候选的激励序列另行定义。

[清单](tasks/manifest.json) 的 SHA-256 为 `f493e01f5ca0b344d91a38201e203f3ab2dbcbdbe00ab4b0ae228009d3feff13`。清单记录每个文件的种子、形状、权重类型和字节级摘要。摘要可检查内容变化，无法单独证明冻结时间。生成环境为 Python 3.12.1。进入 `experiments/joint_search/discovery` 后运行以下命令，生成器只在内存中重算数据并比对已保存文件，首次创建才使用 `--create`。

```sh
python3 -B make_tasks.py
```

## 任务和数值语义

所有文件都只有 `op`、`a` 和 `b`。每个任务单独初始化 Python `random.Random(seed)`，先抽取 A 的全部值，随后抽取动态或完全随机的 B。随机输入覆盖带符号 INT8 的完整区间 [−128, 127]。手工指定的固定量化系数保留其整数值。每个输出最多累加 16 个乘积，绝对值上界为 262144，INT32 足够。结果按行优先展平，下表列出首项与末项，便于核对索引和方向。

| 训练任务 | 独立种子 | 形状 | B 的形式 | 输出数 | 首项 | 末项 |
|---|---:|---|---|---:|---:|---:|
| [tm1](tasks/train/tm1.json) | 830021 | 2×2×6 | 动态矩阵 | 12 | −4130 | 3407 |
| [tm2](tasks/train/tm2.json) | 830051 | 2×3×4 | 动态矩阵 | 8 | −10157 | 3782 |
| [tf1](tasks/train/tf1.json) | 831013 | 34×12 | 13、−23、5 各 4 次 | 23 | 4716 | 3937 |
| [tf2](tasks/train/tf2.json) | 831061 | 30×7 | 固定随机 | 24 | −14274 | 14528 |

| 留出任务 | 独立种子 | 形状 | B 的形式 | 输出数 | 首项 | 末项 |
|---|---:|---|---|---:|---:|---:|
| [m1](tasks/holdout/m1.json) | 840023 | 1×2×10 | 动态矩阵 | 10 | −348 | −1872 |
| [m2](tasks/holdout/m2.json) | 840037 | 1×3×8 | 动态矩阵 | 8 | −9768 | −18131 |
| [m3](tasks/holdout/m3.json) | 840067 | 1×4×6 | 动态矩阵 | 6 | 15052 | 11690 |
| [m4](tasks/holdout/m4.json) | 840103 | 3×3×6 | 动态矩阵 | 18 | 2145 | 12367 |
| [f1](tasks/holdout/f1.json) | 841019 | 23×8 | ±7 | 16 | −1323 | −2366 |
| [f2](tasks/holdout/f2.json) | 841063 | 35×11 | 0、±11 | 25 | −2563 | −2222 |
| [f3](tasks/holdout/f3.json) | 841091 | 48×14 | −13、0、3、7 | 35 | 198 | 1900 |
| [f4](tasks/holdout/f4.json) | 841121 | 64×13 | 对称 | 52 | 5259 | 5648 |
| [f5](tasks/holdout/f5.json) | 841157 | 80×5 | 固定随机 | 76 | −12455 | −10342 |
| [c1](tasks/holdout/c1.json) | 851021 | 5×7×2×2 | ±5 | 24 | 60 | −120 |
| [c2](tasks/holdout/c2.json) | 851063 | 6×8×3×3 | 0、±9 | 24 | −2313 | 2061 |
| [c3](tasks/holdout/c3.json) | 851093 | 8×9×3×4 | −11、0、3、5 | 36 | −2210 | −4266 |
| [c4](tasks/holdout/c4.json) | 851129 | 10×8×4×4 | 水平和垂直镜像对称 | 35 | −3331 | 1094 |
| [c5](tasks/holdout/c5.json) | 851153 | 9×10×2×3 | 固定随机 | 64 | −4723 | −22557 |

- MatMul 按 M×K×N 表示形状，A 和 B 在运行时都可以变化。`Y[i,j] = Σᵤ A[i,u] B[u,j]`。m1–m3 模拟单 token 投影的窄矩阵形状，m4 模拟三行矩阵投影。四项分别消耗 22、27、28、27 个输入字。
- FIR 按 L×K 表示形状，固定 b，`y[t] = Σⱼ b[j] a[t−j]`，只输出 t 从 K−1 到 L−1 的完整窗口。tf1 的重复抽头用于检验是否能发现共享运算。
- Conv2D 按 H×W×R×S 表示输入和核的形状。使用固定的单通道整数核，步长与膨胀率均为 1，无填充，无翻核。`Y[i,j] = Σᵤᵥ A[i+u,j+v] B[u,v]`，输出形状为 (H−R+1)×(W−S+1)。c1–c3 可用于检查只有两至四种取值的固定卷积核如何利用常量乘法与重复系数。

## 适用范围

任务为合成小算例。单 token 的行数与自回归推理相似，留出集的 K 仅为 2 至 4，N 仅为 6 至 10。动态 B 每帧重新输入，实际部署常把投影权重驻留在片上或分块搬运。本组没有真实模型权重、长序列、KV 缓存、批调度、多通道累加、量化标定和内存层级。因此可检验局部算术分解、结构复用和同协议后端指标，不能据此推算完整 LLM 的 token 吞吐、能耗或模型精度。

## 独立核验

与 [历史形状](../history_shapes.json)、[上轮八个留出任务](../heldout/) 和 [MERIDIAN 原始任务](../../../benchmarks/generated/) 做并集比较。原始 Conv2D 只有 5×5×3×3 和 6×6×3×3。历史共 60 种 MatMul、43 种 FIR 和 2 种 Conv2D。18 个新任务的形状相互不同且与历史无交集。MatMul 交换 M、N 后也无交集。判断范围限定在这些已归档的记录。

逐元素直接求和得到训练集 67 个输出、留出集 429 个输出，共 496 项。下面的独立检查只读输入和历史记录，不导入生成器或硬件实现。它可验证输入、形状、权重构造与整数参考结果。RTL 和映射门级的正确性还需要单独验证。

```python
import hashlib, json
from collections import Counter
from pathlib import Path
from itertools import chain

def read(path):
    return json.loads(Path(path).read_text())

def shape(q):
    a,b = q['a'], q['b']
    if q['op'] == 'matmul':
        assert all(len(r) == len(b) for r in a)
        assert all(len(r) == len(b[0]) for r in b)
        return len(a),len(b),len(b[0])
    if q['op'] == 'fir':
        return len(a),len(b)
    assert q['op'] == 'conv2d'
    assert all(len(r) == len(a[0]) for r in a)
    assert all(len(r) == len(b[0]) for r in b)
    return len(a),len(a[0]),len(b),len(b[0])

def flat(a):
    return list(chain.from_iterable(a)) if isinstance(a[0],list) else a

history = {tuple(s) for rows in read('../history_shapes.json').values() for s in rows}
prev = {shape(read(f)) for f in Path('../heldout').glob('*.json')}
bench = set()
for f in Path('../../../benchmarks/generated').glob('*.json'):
    if f.name.endswith('.meta.json') or f.name == 'manifest.json':
        continue
    bench.update(shape(q) for q in read(f)['tasks'] if q['op'] != 'dot')
old = history | prev | bench
assert len(history)==95 and len(prev)==8 and len(bench)==10
print('Earlier shapes by operation', Counter(len(s) for s in old))
records = read('tasks/manifest.json')['tasks']
assert len(records)==len({x['seed'] for x in records})==len({x['id'] for x in records})==18
assert Counter((x['split'],x['op']) for x in records)=={
    ('train','matmul'):2, ('train','fir'):2, ('holdout','matmul'):4,
    ('holdout','fir'):5, ('holdout','conv2d'):5}
seen, gold = set(), {}
for row in records:
    path=Path('tasks')/row['file']
    assert hashlib.sha256(path.read_bytes()).hexdigest() == row['sha256']
    task=read(path)
    s=shape(task)
    assert set(task)=={'op','a','b'} and task['op']==row['op']
    assert list(s)==row['shape'] and s not in old | seen
    assert len(s)!=3 or s[::-1] not in old | seen
    seen.add(s)
    a,b=task['a'],task['b']
    assert all(type(x) is int and -128<=x<=127 for x in flat(a)+flat(b))
    family=row['weight_family']
    if family in ('binary','ternary','four_level'):
        assert len(set(flat(b))) == {'binary':2,'ternary':3,'four_level':4}[family]
        assert min(flat(b)) < 0 < max(flat(b)) and ((family=='binary') == (0 not in flat(b)))
    if family=='symmetric':
        assert b==b[::-1] and (len(s)==2 or all(r==r[::-1] for r in b))
    if len(s)==3:
        m,k,n=s
        assert m>=1 and 2<=k<=4 and n>=2 and (m+n)*k<=32
        y=[sum(a[i][u]*b[u][j] for u in range(k)) for i in range(m) for j in range(n)]
    elif len(s)==2:
        l,k=s
        assert 23<=l<=80 and 5<=k<=16
        y=[sum(b[j]*a[t-j] for j in range(k)) for t in range(k-1,l)]
    else:
        h,w,r,c=s
        assert 5<=min(h,w)<=max(h,w)<=10 and 2<=min(r,c)<=max(r,c)<=4
        y=[sum(b[u][v]*a[i+u][j+v] for u in range(r) for v in range(c))
           for i in range(h-r+1) for j in range(w-c+1)]
    assert all(-(2**31)<=x<2**31 for x in y)
    gold[row['id']]=y
    print(row['id'],s,len(y),y[0],y[-1])
digest=hashlib.sha256(json.dumps(gold, sort_keys=True,separators=(',',':')).encode()).hexdigest()
assert digest=='6390a0b0b032e4c476b977ebd82b6ac6a38d84e937e1e0c05327d3170f505710'
assert sum(map(len,gold.values()))==496
print('Gold SHA-256',digest)
```
