"""Each method sees the same task baseline. Repeated byte-identical RTL costs a full slot."""
from language import *
import threading
locks={}
def physical_trial(base,key,spec):
    rtl=generate(read(base/'task.json'),spec)[0]
    ident=hashlib.sha256(rtl.encode()).hexdigest()
    with locks.setdefault((base,ident),threading.Lock()):
        # No cross-arm information enters the policy. Reuse only identical emitted RTL.
        if result(base/key):return result(base/key)
        for f in sorted(base.glob('*/result.json')):
            item=read(f)
            if 'reuse' in item or item['metrics'].get('rtl_sha')!=ident:continue
            item=dict(item,name=key,seconds=0,reuse=f.parent.name)
            d=base/key;d.mkdir(exist_ok=True)
            save(d/'spec.json',spec);save(d/'result.json',item)
            print(base.name,key,'reuse',item['reuse'],flush=True)
            return item
        return run_one(base,key,spec)
def sample(q,seed,i,task):
    # Independent per-task streams. Both broad and coefficient-scale multipliers have support.
    rng=random.Random(f'{task}/{seed}/{i}')
    pick=rng.choice
    if q['op']=='matmul':
        return dict(h=pick(M),motion=rng.randrange(4),cut=rng.randrange(4),
                    order=rng.randrange(min(24,math.factorial(len(q['b'])))),tree=rng.randrange(4))
    w=weights(q);program=[]
    for _ in range(rng.randint(0,min(3,len(w)-1))):
        pair=pick(pairs(q));h=pick(H)
        t=rng.randint(1,128) if rng.random()<.5 else w[int(pair.split(',')[0])]
        program.append(dict(pair=pair,h=h,t=t))
    return dict(program=program,residual=None,tree=rng.randrange(3),late=bool(rng.randrange(2)))
def random_trial(args):
    base,seed,i=args
    q=read(base/'task.json')
    raw=sample(q,seed,i,base.name)
    spec,status=complete(q,raw)
    return physical_trial(base,f'random{seed}_{i}',spec)
if __name__=='__main__':
    root=Path(sys.argv[1]).resolve()
    jobs=[(root/f.stem,s,i) for f in inputs('holdout')for s in CFG['random_seeds'] for i in range(1,CFG['budget'])]
    random.Random(771).shuffle(jobs)
    parallel(jobs,random_trial,int(sys.argv[2]))
