"""Post-study induction from f1 and c1, evaluated on two separate synthetic follow-ups."""
from pathlib import Path
import random
import sys

from ledger import CFG, extra, read, save, generate, complete, prove_math, check_physical
from backend import HERE, init, parallel, parse, result, run_one, PDK, verify_platform, cost


def holdback():
    rng = random.Random(780103)
    vec = lambda n: [rng.randrange(-128,128) for _ in range(n)]
    signs = lambda n, k: [rng.choice([-k,k]) for _ in range(n)]
    return dict(u1=dict(op='fir',a=vec(42),b=signs(10,3)),
                u2=dict(op='conv2d',a=[vec(11) for _ in range(7)],b=[signs(4,13) for _ in range(2)]))


def infer_body(study):
    bodies = []
    # These two tasks were inspected. They cannot count as validation of the extracted rule.
    for name in ('f1','c1'):
        d = study/name
        r = read(d/'llm.json')[0]
        assert r['formal']['status']=='exact'
        bodies.append({k:v for k,v in r['raw'].items() if k!='residual'})
    assert bodies[0]==bodies[1]==dict(tree=0,late=True,program=[])
    return dict(version=1,name='late_signed_reduce',sources=['f1','c1'],body=bodies[0],
                guard='dense signed taps with a single nonzero absolute magnitude',
                status='post-hoc, opt-in only')


def instantiate(q, rule):
    if q['op'] not in ('fir','conv2d'):
        raise ValueError('expected a fixed kernel')
    taps = q['b'] if q['op']=='fir' else sum(q['b'],[])
    if not taps[0] or len({abs(k) for k in taps})!=1:
        raise ValueError('outside the primitive domain')
    spec,_ = complete(q,dict(**rule['body'],residual=[abs(taps[0])]))
    return spec,prove_math(q,spec)


def evaluate(study, dst, jobs):
    verify_platform(PDK)
    dst.mkdir(exist_ok=False, parents=True)
    rule = infer_body(study)
    save(dst/'primitive.json',rule)
    init_jobs, rest = [], []
    for name,q in holdback().items():
        d = dst/name
        init(parse(q),d,CFG['seed'])
        spec,pr = instantiate(q,rule)
        save(d/'algebra.json',pr)
        init_jobs.append((d,'baseline','baseline'))
        rest.extend((d,k,k) for k in CFG['legacy'][q['op']][1:]+extra(q))
        rest.append((d,rule['name'],spec))
    execute = lambda args: run_one(*args)
    parallel(init_jobs,execute,2)
    parallel(rest,execute,jobs)
    collect(dst,rule)


def collect(dst,rule):
    out = {}
    for name,q in holdback().items():
        d = dst/name
        k = rule['name']
        keys = CFG['legacy'][q['op']]+extra(q)
        rows = {v:check_physical(d,v) for v in keys+[k]}
        m = lambda j: rows[j]['metrics']
        b = m('baseline')
        assert b['feasible']
        legacy = min((j for j in keys if m(j)['feasible']),key=lambda j:cost(m(j),b))
        out[name]=dict(task=q, legacy=legacy, rows=rows, algebra=read(d/'algebra.json'),
                       spec=read(d/k/'spec.json'), pct_vs_legacy=(
                       100*(cost(m(k),b,True)/cost(m(legacy),b,True)-1) if m(k)['feasible'] else None))
        print(name, legacy, out[name]['pct_vs_legacy'])
    save(dst/'holdback.json',out)


if __name__ == '__main__':
    evaluate(Path(sys.argv[1]).resolve(),Path(sys.argv[2]).resolve(),int(sys.argv[3]))
