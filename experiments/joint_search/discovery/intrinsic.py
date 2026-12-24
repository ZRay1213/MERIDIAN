"""Check and lower the post-study late_signed_reduce primitive, outside the frozen bank."""
import argparse
import hashlib
from pathlib import Path

from backend import HERE, CFG, read, save, parse, generate, prove_rtl, cost
from promote import holdback, instantiate


def lower(task, rule):
    q = parse(task)
    if rule['name'] != 'late_signed_reduce' or rule['version'] != 1:
        raise ValueError('unsupported rule')
    if rule['body'] != dict(program=[],tree=0,late=True):
        raise ValueError('changed primitive body')
    spec, algebra = instantiate(q,rule)
    rtl, certificate = generate(q,spec)
    proof = prove_rtl(q, rtl)
    return rtl, dict(algebra=algebra, rtl_proof=proof, certificate=certificate)


def verify_followup(folder):
    rule = read(folder/'primitive.json')
    for case in rule['sources']:
        row = read(folder/'cases'/(case+'.json'))
        observed = row['traces']['llm'][0]
        assert observed['formal']['status']=='exact'
        assert {k:v for k,v in observed['raw'].items() if k!='residual'} == rule['body']
    data = read(folder/'holdback.json')
    for case,q in holdback().items():
        evidence = data[case]
        assert evidence['task']==q
        rtl, cert = lower(q,rule)
        assert cert['algebra']==evidence['algebra']
        assert cert['certificate']['spec']==evidence['spec']
        key = rule['name']
        rows = evidence['rows']
        m = lambda k: rows[k]['metrics']
        assert hashlib.sha256(rtl.encode()).hexdigest()==m(key)['rtl_sha']
        b = m('baseline')
        for item,record in rows.items():
            assert record['proof']['sha256']==m(item)['rtl_sha']
            assert all(b[k]==m(item)[k] for k in ('pin_sha','side','sdc_sha','route_sha','cycles','outputs'))
            assert record['layout']['connectivity'] and not record['layout']['drc']
        opts = [k for k in rows if k!=key and m(k)['feasible']]
        legacy = min(opts,key=lambda k:cost(m(k),b))
        assert legacy == evidence['legacy']
        diff = 100*(cost(m(key),b,True)/cost(m(legacy),b,True)-1) if m(key)['feasible'] else None
        assert diff == evidence['pct_vs_legacy']
        print(case, legacy, diff)
    for q in (dict(op='fir',a=[0,1],b=[1,0]), dict(op='fir',a=[1,2],b=[2,3]),
              dict(op='matmul',a=[[1,2]],b=[[1],[2]])):
        try:
            lower(q,rule)
        except ValueError:
            continue
        raise AssertionError('unguarded call')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--verify',action='store_true')
    parser.add_argument('task',nargs='?',type=Path)
    parser.add_argument('out',nargs='?',type=Path)
    args = parser.parse_args()
    if not __debug__:
        raise RuntimeError('assertions required')
    if args.verify:
        verify_followup(HERE/'evidence')
    elif args.task and args.out:
        rtl,certificate = lower(read(args.task),read(HERE/'evidence/primitive.json'))
        args.out.mkdir(exist_ok=False,parents=True)
        (args.out/'dut.sv').write_text(rtl)
        save(args.out/'proof.json',certificate)
    else:
        parser.error('use --verify or pass a workload JSON and a new output directory')
