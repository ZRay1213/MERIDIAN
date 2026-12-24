"""Numerical oracle and the per-cycle I/O contract. Inputs never depend on DUT outputs."""
import json,random,math
from pathlib import Path
def parse(q):
    if type(q)!=dict or set(q)!=set(('op','a','b')) or q['op'] not in ('matmul','fir','conv2d'):
        raise ValueError('expected one {op,a,b} task using matmul, fir or conv2d')
    def vec(a):
        if type(a)!=list or not a or not all(type(x)==int and -128<=x<=127 for x in a):raise ValueError('expected nonempty signed INT8 list')
    a,b=q['a'],q['b']
    if q['op']=='fir':
        vec(a);vec(b)
        if len(b)>len(a):raise ValueError('FIR length must cover the taps')
    else:
        for z in (a,b):
            if type(z)!=list or not z:raise ValueError('matrix empty')
            for row in z:vec(row)
            if len({len(row) for row in z})!=1:raise ValueError('ragged rows')
        if q['op']=='conv2d':
            if len(b)>len(a) or len(b[0])>len(a[0]):raise ValueError('kernel exceeds image')
            return q
        if len(a[0])!=len(b):raise ValueError('inner dimension mismatch')
    return q
def frame(q,early=False):
    a,b=q['a'],q['b']
    if q['op']=='conv2d':
        if early:raise ValueError('conv2d has no early mode')
        # Row-major valid cross-correlation. Emit when the bottom-right sample arrives.
        R,S=len(b),len(b[0])
        records=[]
        for i,row in enumerate(a):
            for j,value in enumerate(row):
                valid=i>=R-1 and j>=S-1
                z=sum(b[u][v]*a[i-R+1+u][j-S+1+v] for u in range(R) for v in range(S)) if valid else 0
                if not -(2**31)<=z<2**31:raise ValueError('INT32 overflow')
                records.append((0,1,value,int(valid),z))
        return records
    if q['op']=='matmul':
        stream=sum(a,[])+sum(b,[])
        outputs=[sum(x*y for x,y in zip(row,col)) for row in a for col in zip(*b)]
        stream+=[0]*(len(outputs)-(len(b[0]) if early else 0))
    else:
        stream=list(a)
        outputs=[sum(c*a[i-j] for j,c in enumerate(b)) for i in range(len(b)-1,len(a))]
    first=len(stream)-len(outputs)
    assert all(-2**31<=x<2**31 for x in outputs)
    return [(0,1,x,int(i>=first),outputs[i-first] if i>=first else 0) for i,x in enumerate(stream)]
def stimulus(q,seed,early=False):
    rng=random.Random(seed)
    def new(mode=None):
        def val():
            if isinstance(mode,int):return mode
            if mode=='edge':return rng.choice([-128,-127,-1,0,1,126,127])
            return rng.randint(-128,127)
        if q['op']=='fir':return dict(op='fir',a=[val() for _ in q['a']],b=q['b'])
        mat=lambda m:[[val() for _ in row] for row in m]
        if q['op']=='conv2d':return dict(op='conv2d',a=mat(q['a']),b=q['b'])
        return dict(op='matmul',a=mat(q['a']),b=mat(q['b']))
    reset=(1,0,0,0,0)
    original=frame(q,early)
    L=len(original)
    train=[original]+[frame(new(),early) for _ in range(7)]
    # Separate random stream for energy assessment; never passed to the policy.
    rng=random.Random(seed+100003)
    test=[frame(new(),early) for _ in range(16)]
    regression=[reset]+original
    for mode in [-128,127,0,-1,'edge','edge',1]+[None]*28:
        for edge in frame(new(mode),early):
            if rng.random()<.17:regression.append((0,0,rng.randint(-128,127),0,0))
            regression.append(edge)
    for k in sorted(set([0,1,L//3,L-1])):
        regression+=frame(new(),early)[:k]+[(1,1,127,0,0)]+frame(new('edge'),early)
    return dict(regression=regression,train=[reset]+train[-1]+sum(train,[]),test=[reset]+test[-1]+sum(test,[]))
def write_vectors(dest,q,seed,early):
    dest.mkdir(parents=True,exist_ok=True)
    record={}
    for title,records in stimulus(q,seed,early).items():
        (dest/(title+'.txt')).write_text(''.join('%d %d %d %d %d\n'%v for v in records))
        record[title]=dict(ticks=len(records),valid=sum(v[3] for v in records))
    (dest/'vectors.json').write_text(json.dumps(record,indent=2)+'\n')
    return record
