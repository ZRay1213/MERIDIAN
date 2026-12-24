"""Freeze predictions first. Then simulate both original and banked RTL and test all recorded suites."""
from compare45 import ROOT, CORES, sha, js, save, require
import random, sys, argparse
from pathlib import Path
from arch45 import predict
sys.path.insert(0,str(ROOT/'phys'))
from stages import simulation,lower_tasks
from feedback45 import banked
from score45 import oracle

def new(seed):
    rng=random.Random(seed)
    def vec(n):return [rng.randint(-128,127) for _ in range(n)]
    sizes=[1,2,3,4,5,7,8,9,12,14,15,16,17,18,30,31,32,33,47,48,49,63,64,65,126,127,128]
    tasks=[]
    for i,n in enumerate(sizes):
        rhs=vec(n) if i%5 else [-128,-1,0,1,127][i//5%5:i//5%5+1]*n
        tasks.append(dict(op='dot',a=vec(n),b=rhs))
    tasks.extend([dict(op='matmul',a=[vec(17) for _ in range(4)],b=[vec(3) for _ in range(17)]),
                  dict(op='conv2d',a=[vec(5) for _ in range(5)],b=[vec(3) for _ in range(3)]),
                  dict(op='fir',a=vec(11),b=vec(5))])
    return {'tasks':tasks}

def score(suite,tag,pred,path,r):
    actual=js(path/'batch.json')
    require(sha(path/'soc.sv')==sha(r/'flow/results/Abin/soc.sv'),'RTL changed')
    delta=[int(a['cycles'])-b['cycles'] for a,b in zip(actual,pred,strict=True)]
    no_stalls=[int(a['cycles'])-b['base'] for a,b in zip(actual,pred,strict=True)]
    def mae(v):return sum(map(abs,v))/len(v)
    return dict(suite=suite,variant=tag,outputs=len(actual),observed=sum(x['cycles'] for x in actual),
                predicted=sum(x['cycles'] for x in pred),exact=delta.count(0),mae=mae(delta),max_error=max(map(abs,delta)),
                mae_without_stalls=mae(no_stalls),events_match=sum(all(x[k]==y[k]for k in ['reads','muls']) for x,y in zip(actual,pred)),
                commits=sha(path/'rtl.log'),rtl=sha(path/'soc.sv'))
def run(out,seed):
    work=out/'arch'
    work.mkdir(parents=True,exist_ok=False)
    fresh=new(seed)
    expected=[value for task in fresh['tasks'] for value in oracle(task)]
    save(work/'fresh.json',fresh)
    pred={core:predict(core,fresh) for core in CORES}
    save(work/'predictions.json',dict(seed=seed,predictions=pred,model=sha(ROOT/'benchmarks/arch45.py')))
    print('Predictions frozen',sha(work/'predictions.json'),flush=True)
    for core in CORES:
        items=[]
        print(core,flush=True)
        for tag,exp in [('before','ibex_compare'),('after','ibex_repair')]:
            r=ROOT/'results'/exp/core
            spec=js(r/'spec.json')
            batch,_=lower_tasks(fresh,spec['backend'])
            banks=js(r/'feedback.json')['banks'] if tag=='after' else 1
            simulation(work/core,tag,spec['memory'],spec['backend'],batch,lambda v:banked(v,banks))
            path=work/core/'flow/results'/tag
            require(expected==[x['gold'] for x in js(path/'batch.json')],'independent arithmetic oracle')
            items.append(score('fresh',tag,pred[core],path,r))
            print(items[-1],flush=True)
            for src in sorted((ROOT/'results/ibex_repair/scores'/core).glob('*/input.json')):
                raw=js(src)
                if core=='ibex' and src.parent.name=='bounds45':
                    raw={'tasks':[t for t in raw['tasks'] if len(t['a'])<=128]}
                p=predict(core,raw)
                items.append(score(src.parent.name,tag,p,src.parent/'flow/results'/tag,r))
        save(work/core/'model.json',items)
        require(len(items)==14 and all(row['exact']==row['outputs']==row['events_match'] for row in items),'model discrepancies; inspect scores')
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--work',type=Path,required=True)
    p.add_argument('--seed',type=int,default=2026122409)
    a=p.parse_args()
    run(a.work.resolve(),a.seed)
