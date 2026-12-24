"""Workload-only throughput model of the two frozen Meridian configurations.
Cycle constants are calibrated on the previous RTL traces. No netlist, executable,
HDL simulator, golden outputs, trace or timing log is needed for prediction.
One cold boot per output, reset and the 128-cycle image load are excluded.
"""
import json,sys
from pathlib import Path

def reductions(task):
    a,b,op=task['a'],task['b'],task['op']
    if op=='dot':
        if len(a)!=len(b): raise ValueError('dot width')
        yield b
    elif op=='matmul':
        if any(len(x)!=len(b) for x in a):raise ValueError('matrix sizes')
        for _ in a:yield from zip(*b,strict=True)
    elif op=='conv2d':
        kernel=tuple(z for row in b for z in row)
        for _ in range(len(a)-len(b)+1):
            for _ in range(len(a[0])-len(b[0])+1):yield kernel
    elif op=='fir':
        for _ in range(len(a)-len(b)+1):yield b[::-1]
    else: raise ValueError(op)

def predict(core,source):
    if core not in ('ibex','picorv32'):raise ValueError(core)
    limit=128 if core=='ibex' else 192
    results=[]
    for t,task in enumerate(source['tasks']):
        for j,weights in enumerate(reductions(task)):
            n=len(weights)
            if not 1<=n<=limit:raise ValueError(f'window exceeded {n}>{limit}')
            if any(type(y)!=int or not -128<=y<=127 for y in weights):raise ValueError('INT8 required')
            # The PCPI kernel streams two byte vectors. Each aligned 4-word
            # line holds 16 bytes. Additional pairs of misses cost 22 cycles.
            if core=='picorv32':
                misses=2*((n-1)//16)
                base=87+32*n
                stalls=11*misses
                reads=6+11*n
            else:
                # RV32MSlow and uncached instruction/data port. For this loop
                # the sign-extended RHS determines whether a prefetch overlaps.
                neg=sum(y<0 for y in weights)
                base=44+88*n
                stalls=9*neg
                reads=5+9*n-neg
            results.append(dict(task=t,offset=j,muls=n,reads=reads,base=base,stalls=stalls,
                                cycles=base+stalls))
    return results
if __name__=='__main__':
    print(json.dumps(predict(sys.argv[1],json.loads(Path(sys.argv[2]).read_bytes())),indent=2))
