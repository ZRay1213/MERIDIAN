# 八个预先冻结的留出任务

在启动本批基线之前，先按历史形状和输入预算确定尺寸与独立种子，随后一次生成全部输入并保存逐文件 SHA-256。没有按本批性能、面积、功耗、布线结果或优化成败替换样本。每个 JSON 仅有 `op`、`a` 和 `b`。在本实验目录下运行 `python3 -B freeze_inputs.py` 会重新计算字节、校验清单和文件集合。生成时使用 Python 3.12.1，`--create` 仅用于首次创建，会拒绝覆盖已有目录。

[SHA256SUMS](heldout/SHA256SUMS) 本身的 SHA-256 为 `650994dd096267acd1e1e0a56bcbd821758e3ba4f94cc1401a697d51ae890fcb`。校验可检出输入变动，清单自身不提供可信时间戳。

| 文件 | 独立种子 | M×K×N 或 L×K | 输入字 | 输出字 | 每帧拍数 |
|---|---:|---|---:|---:|---:|
| [m1](heldout/m1.json) | 235001 | 2×2×5 | 14 | 10 | 24 |
| [m2](heldout/m2.json) | 235019 | 5×2×4 | 18 | 20 | 38 |
| [m3](heldout/m3.json) | 235037 | 3×3×4 | 21 | 12 | 33 |
| [m4](heldout/m4.json) | 235063 | 2×4×3 | 20 | 6 | 26 |
| [f1](heldout/f1.json) | 771233 | 19×4 | 19 | 16 | 19 |
| [f2](heldout/f2.json) | 771253 | 26×6 | 26 | 21 | 26 |
| [f3](heldout/f3.json) | 771259 | 37×9 | 37 | 29 | 37 |
| [f4](heldout/f4.json) | 771289 | 41×10 | 41 | 32 | 41 |

拍数使用无停顿串行 MatMul 和连续 FIR 协议。MatMul 的两个矩阵均为运行时输入，按 A、B 各自行优先顺序从独立的任务随机流中抽样，范围为有符号 INT8。串行输入需要 K(M+N) 拍，随后有 MN 个输出拍。FIR 先抽取 L 个有符号 INT8 输入，固定抽头不占输入拍，最后 L−K+1 拍输出有效。抽头顺序从当前样本到最早样本。

- f1 在 [−15, 15] 内随机抽到 `[-2, -5, 5, -2]`，恰好有重复绝对值，保留首次结果。
- f2 重复两个常数，抽头为 `[11, -23, 11, 11, -23, -23]`。
- f3 为带符号的二次幂，抽头为 `[1, 2, 4, 8, 16, 8, 4, 2, -1]`，首尾符号不同，整体不完全对称。
- f4 每个抽头从整个 INT8 区间独立抽样，得到 `[-81, -89, 82, -112, 43, 73, -52, 103, 17, -62]`。

## 历史覆盖

MatMul 以有序三元组 (M, K, N) 比较，FIR 以 (L, K) 比较，忽略数值、候选实现、协议和随机种子。对原始数据从 A、B 的输入形状重建维度。原始 71 任务中包含 28 个 MatMul 和 3 个 FIR，另有 31 个 dot 和 9 个 conv2d 不参与比较。

| 历史来源 | MatMul 去重形状 | FIR 去重形状 | 与本批相交 |
|---|---:|---:|---:|
| 原始任务，核对两个 JSON 副本和 workloads.csv | 7 | 1 | 0 |
| 优化器 workloads、examples、results 下的任务和 fir_dev/source.json | 7 | 6 | 0 |
| mat_dev、fir_dev、bounds_dev 中有维度的全部 CSV | 55 | 38 | 0 |
| 优化器 data 中有形状的汇总 CSV | 6 | 5 | 0 |
| 上述历史并集 | 56 | 39 | 0 |

八个形状在本批内部也唯一。四个 MatMul 交换 M 和 N 后与历史仍无交集。新颖性判断限于这些可复核的历史数据。样本有意覆盖小规模矩形和不同系数结构，无法据此估计任意任务的成功率。若根据本批后端结果修订搜索策略，应另留一批新任务评价策略的泛化。

已归档 [历史维度清单](history_shapes.json)。原始研究工作区在同级目录保留 `workload-optimizer`、`math-alignment` 和 `workloads.csv` 时，从原实验目录可重做统计。

```python
import ast, csv, json
from pathlib import Path
p = Path('../workload-optimizer')
def shape(t):
    if t['op'] == 'matmul':
        return (len(t['a']), len(t['b']), len(t['b'][0]))
    if t['op'] == 'fir':
        return (len(t['a']), len(t['b']))
def load(f):
    return json.loads(f.read_text())
new = {shape(load(f)) for f in Path('heldout').glob('*.json')}
ref = load(p/'workloads/reference.json')
assert ref == load(Path('../math-alignment/data/all_tasks.json'))
orig = {shape(r['task']) for r in ref} - {None}
with open('../workloads.csv', encoding='utf-8-sig') as f:
    raw = {tuple(map(int,(r['输入 A 形状']+'×'+r['输入 B 形状'].split('×')[-1]).split('×')))
           for r in csv.DictReader(f) if r['算子'] in ('matmul','fir')}
assert orig == raw
examples = {shape(load(f)) for f in [*p.glob('workloads/*.json'),*p.glob('examples/*.json'),
            *p.glob('results/**/task.json')] if f.name != 'reference.json'}
examples.update(shape(r['task']) for r in load(p/'fir_dev/source.json'))
def rows(folder):
    shapes = set()
    for f in (p/folder).glob('*.csv'):
        for r in csv.DictReader(f.open()):
            if 'shape' in r:
                shapes.add(tuple(map(int, r['shape'].split('x'))))
            elif 'm' in r:
                shapes.add((int(r['m']),int(r['k']),int(r['n'])))
            elif 'L' in r:
                k = int(r['K']) if 'K' in r else len(ast.literal_eval(r['b']))
                shapes.add((int(r['L']),k))
    return shapes
dev = rows('mat_dev') | rows('fir_dev') | rows('bounds_dev')
data = rows('data')
old = orig | examples | dev | data
for s in (orig, examples, dev, data, old, new):
    print(sum(len(v)==3 for v in s), sum(len(v)==2 for v in s), s & new)
assert len(new) == 8 and old.isdisjoint(new)
assert all(v[::-1] not in old for v in new if len(v) == 3)
```
