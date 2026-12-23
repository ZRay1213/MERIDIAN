"""Replay a task suite on frozen baseline and feedback RTL. Fail closed on any trace divergence."""
import argparse
import csv
import random
from pathlib import Path
from compare45 import ROOT,DEFAULT,CORES,js,save,sha,require
from feedback45 import DEST,banked
from stages import simulation,lower_tasks
from common import rows

GEN=ROOT/'benchmarks/generated'
SUITES=['machsuite_compatible','polybench_compatible','blind_random_s17','blind_edges_s23','blind_random_s41']
LENGTHS=(32,63,64,65,95,96,97,127,128,129,192)

def cases():
    rng=random.Random(450026)
    yield from ((s,js(GEN/(s+'.json'))) for s in SUITES)
    def v(n): return [rng.choice([-128,-127,-1,0,1,126,127]) for _ in range(n)]
    yield 'bounds45',dict(tasks=[dict(op='dot',a=v(n),b=v(n)) for n in LENGTHS])

def oracle(t):
    # Compute directly in task space, independently of frontend's window slicing.
    op=t['op']; a,b=t['a'],t['b']
    if op=='dot': return [sum(map(int.__mul__,a,b))]
    if op=='matmul':
        out=[[0]*len(b[0]) for _ in a]
        for i,r in enumerate(a):
            for k,x in enumerate(r):
                for j,y in enumerate(b[k]): out[i][j]+=x*y
        return sum(out,[])
    if op=='conv2d':
        h,w=len(a)-len(b)+1,len(a[0])-len(b[0])+1
        out=[0]*(h*w)
        for u,r in enumerate(b):
            for v,c in enumerate(r):
                for i in range(h):
                    for j in range(w): out[i*w+j]+=c*a[u+i][v+j]
        return out
    if op=='fir':
        return [sum(c*a[i-k] for k,c in enumerate(b)) for i in range(len(b)-1,len(a))]
    raise ValueError(op)

def score(core,base,work):
    ref=DEFAULT/core
    impl=base/core
    arch=js(ref/'spec.json')['backend']
    h=js(ref/'spec.json')['memory']
    require(js(impl/'spec.json')['memory']==h,'not the frozen spec')
    dst=work/core
    dst.mkdir(parents=True,exist_ok=False)
    report=[]
    hashes={}
    for suite,data in cases():
        s=dst/suite
        s.mkdir()
        save(s/'input.json',data)
        labels=GEN/(suite+'.labels.csv')
        names={int(x['index']):x['kernel'] for x in csv.DictReader(labels.read_text().splitlines())} if labels.exists() else {}
        keep=[]
        for i,t in enumerate(data['tasks']):
            try: lower_tasks(dict(tasks=[t]),arch)
            except ValueError as e:
                require(suite=='bounds45' and core=='ibex' and len(t['a'])>128 and 'overlap' in str(e),'unexpected rejection')
                report.append(dict(suite=suite,id=i,name='n'+str(len(t['a'])),op=t['op'],status='unsupported',outputs=0,muls=0,cycles=0,reads=0))
            else: keep.append(i)
        support=dict(tasks=[data['tasks'][i] for i in keep])
        for key,r in [('before',ref),('after',impl)]:
            batch,shape=lower_tasks(support,arch)
            n=1 if key=='before' else js(impl/'feedback.json')['banks']
            simulation(s,key,h,arch,batch,lambda v:banked(v,n))
            d=s/'flow/results'/key
            require(sha(d/'soc.sv')==sha(r/'flow/results/Abin/soc.sv'),'RTL changed during evaluation')
            hashes[suite+'/'+key]={k:sha(d/k) for k in ['soc.sv','images.hex','commits.csv','rtl.log']}
        before=s/'flow/results/before'
        for f in ['images.hex','commits.csv','batch.json','rtl.log']:
            require(sha(before/f)==sha(d/f),'hardware trace changed '+suite+'/'+f)
        for i,x in zip(keep,shape,strict=True):
            t=data['tasks'][i]
            actual=batch[x['first']:x['first']+x['count']]
            require([z['actual'] for z in actual]==oracle(t),'task mismatch')
            report.append(dict(suite=suite,id=i,name=names.get(i,'n'+str(len(t['a'])) if suite=='bounds45' else str(i)),
                op=t['op'],status='pass',outputs=len(actual),**{k:sum(z[k] for z in actual) for k in ('muls','cycles','reads')}))
        rows(dst/'tasks.csv',report)
        save(dst/'hashes.json',hashes)
    totals={}
    for suite in SUITES+['bounds45']:
        a=[x for x in report if x['suite']==suite]
        totals[suite]=dict(tasks=len(a),passed=sum(x['status']=='pass' for x in a),
                           **{k:sum(z[k] for z in a) for k in ('outputs','muls','cycles','reads')})
    save(dst/'scores.json',totals)
    print(core,totals,flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('core',choices=CORES)
    p.add_argument('--out',type=Path,default=DEST)
    p.add_argument('--work',type=Path)
    a=p.parse_args()
    score(a.core,a.out.resolve(),(a.work or a.out/'scores').resolve())
