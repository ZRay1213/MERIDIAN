"""Versioned, declarative intrinsics. Compile only a typed body, never model-supplied source."""
from proof import *
def learn_library(root):
    bank={}
    ledger=[]
    for f in inputs('train'):
        q=read(f);d=root/f.stem;b=result(d/'baseline');mm=q['op']=='matmul'
        history=read(d/'learn.json');assert len(history)==CFG['train_rounds']
        prior={result(d/k).get('mapped_graph') for k in CFG['legacy'][q['op']]}
        for i,r in enumerate(history):
            spec=r['spec'];src=d/r['name'];rec=result(src)
            if spec is None or not rec or not rec['metrics']['feasible']:continue
            score=cost(rec['metrics'],b['metrics'])
            pr=prove_math(q,spec)
            assert read(src/'validated.json')['proof']['sha256']==rec['metrics']['rtl_sha']
            kind='matmul' if mm else 'linear'
            body={k:v for k,v in spec.items() if k!='residual'}
            name=kind+'_'+hashlib.sha256(json.dumps(body,sort_keys=True).encode()).hexdigest()[:12]
            entry=dict(source=f.stem,candidate=r['name'],score=score,op=kind,body=body,id=name,proof=pr,
                       origin=r['formal']['status'],new_vs_legacy=rec['mapped_graph']not in prior)
            ledger.append(entry)
            if score>.99 or rec['mapped_graph']==b['mapped_graph']:continue
            # Schedules are recorded separately from new algebraic structure.
            category=('schedule' if spec['h']==0 else 'bilinear') if mm else ('factorization' if spec['program'] else 'schedule')
            rule={**entry,'kind':category}
            if name not in bank or score<bank[name]['score']:bank[name]=rule
    return dict(version=1,immutable_on_test=True,primitives=sorted(bank.values(),key=lambda x:(x['score'],x['id'])),assessments=ledger)
def applicable(q,lib):
    mm=q['op']=='matmul';found=[]
    for r in lib['primitives']:
        if (r['op']=='matmul')!=mm:continue
        body=r['body']
        if mm:
            if body['order']>=math.factorial(len(q['b'])):continue
            raw=body.copy()
        else:
            n=len(weights(q))
            if len(body['program'])>min(n-1,3) or any(max(i,j)>=n for i,j,h,t in body['program']):continue
            raw=dict(tree=body['tree'],late=body['late'],program=[dict(pair=f'{i},{j}',h=h,t=t) for i,j,h,t in body['program']],residual=None)
        found.append(dict(id=r['id'],proposal=raw,source_cost=round(r['score'],5)))
    return found
if __name__=='__main__':
    root=Path(sys.argv[1]).resolve()
    save(root/'library.json',learn_library(root))
