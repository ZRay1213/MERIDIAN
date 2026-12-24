"""Offline replay of the frozen proposal streams, compilation and winner selection."""
from pathlib import Path
import hashlib
import json
import math
import shutil
import sys
from tempfile import TemporaryDirectory

from ledger import CFG, FIXED, HERE, POLICIES, applicable, inputs, read, sha, observations
from ledger import complete, sample, generate, prompt, extra
from proof import miter, prove_math
from score import ARMS, options, metric, run_record, report, winner


def frozen():
    for line in (HERE/'frozen.sha256').read_text().splitlines():
        digest, name = line.split()
        assert digest == sha(HERE/name), name
    for entry in read(HERE/'tasks/manifest.json')['tasks']:
        assert entry['sha256'] == sha(HERE/'tasks'/entry['file'])


def check_case(case, f, lib, solver):
    q = read(f)
    assert case['task_sha'] == sha(f)
    training = f.parent.name == 'train'
    assert case['split'] == f.parent.name and case['op'] == q['op']
    assert case['legacy'] == CFG['legacy'][q['op']]
    assert case['supplement'] == ([] if training else extra(q))
    b = metric(case,'baseline')
    assert b['feasible']
    seen = set()
    names = case['legacy'] + case['supplement']
    for arm in (['learn'] if training else POLICIES):
        steps = case['traces'][arm]
        assert len(steps) == (CFG['train_rounds'] if training else CFG['budget']-1)
        rules = [] if training or arm=='no_library' else applicable(q, lib)
        for i,step in enumerate(steps):
            k = step['name']
            assert k == arm+'_'+str(i+1)
            names.append(k)
            if not i and rules:
                assert step['primitive'] == rules[0]['id'] and step['raw'] == rules[0]['proposal']
            else:
                name = f.stem+'_'+('start' if not training and i==0 else k)
                seen.add(name)
                msg = case['messages'][name]
                assert msg['request'] == prompt(q,b,steps[:i],rules,(20153 if training else 73020)+i,arm=='frozen')
                response = msg['response']
                assert response['model']==CFG['model'] and response['done']
                raw = response['message']['content']
                try:
                    raw = json.loads(raw)
                except json.JSONDecodeError:
                    pass
                assert raw == step['raw']
            assert case['trials'][k]['spec'] == step['spec']
            if step['spec'] is None:
                assert step['formal']['status']=='rejected'
                continue
            spec, status = complete(q, step['raw'])
            assert spec == step['spec']
            if not training:
                status.update(case['trials'][k]['algebra'])
            assert step['formal'] == status
            assert observations(run_record(case,k),b) == step['observation']
    assert seen == set(case['messages'])
    if not training:
        for seed in CFG['random_seeds']:
            for i in range(1, CFG['budget']):
                k = f'random{seed}_{i}'
                raw = sample(q,seed,i,f.stem)
                assert raw == case['trials'][k]['raw']
                assert complete(q,raw)[0] == case['trials'][k]['spec']
                names.append(k)
        for a in ARMS:
            assert len(options(case,a)) == CFG['budget'] + (len(extra(q)) if a=='all_templates' else 0)
    assert len(names) == len(set(names)) == len(case['trials'])
    assert set(names) == set(case['trials'])
    assert set(case['physical']) == {x['physical'] for x in case['trials'].values() if x['spec'] is not None}
    for key,row in case['trials'].items():
        spec = row['spec']
        if spec is None:
            continue
        if isinstance(spec,dict):
            obligation = dict(sha256=hashlib.sha256(miter(q,spec).encode()).hexdigest(),negated_identity='unsat')
            assert row['algebra'] == obligation
            if solver:
                assert obligation == prove_math(q,spec)
        else:
            assert spec == key
        p = run_record(case,key)
        m = p['metrics']
        assert bool(m['feasible']) == all(m['checks'].values())
        if 'error' in p:
            assert not m['feasible']
            continue
        rtl = generate(q,spec)[0]
        assert hashlib.sha256(rtl.encode()).hexdigest() == p['proof']['sha256'] == m['rtl_sha']
        assert not p['layout']['drc'] and p['layout']['connectivity']
        assert all(m[field]==b[field] for field in FIXED)
        assert m['test_energy']==round(m['test_power']*CFG['clock_ns']*m['cycles']/m['outputs'],7)
        assert p['frequency'][str(m['max_mhz'])][0]>=0>p['frequency'][str(m['fail_mhz'])][0]
        assert m['gate_valid'] == case['vectors']['regression']['valid']
    if not training:
        key = winner(case,'llm')
        saved = metric(case,key)['test_energy']
        metric(case,key)['test_energy'] = 1e30
        assert winner(case,'llm') == key, 'selection leaked test energy'
        metric(case,key)['test_energy'] = saved


def check_library(out, lib):
    """Independently reconstruct which training bodies passed admission."""
    from planner import cost
    assert lib['immutable_on_test'] and lib['version']==1
    expected = {}
    for f in inputs('train'):
        c = read(out/'cases'/f.name)
        base = run_record(c,'baseline')
        for step in c['traces']['learn']:
            key = step['name']
            row = run_record(c,key)
            if not row['metrics']['feasible']:
                continue
            value = cost(row['metrics'],base['metrics'])
            if value>.99 or row['fingerprint']==base['fingerprint']:
                continue
            body = {k:v for k,v in step['spec'].items() if k!='residual'}
            kind = 'matmul' if c['op']=='matmul' else 'linear'
            name = kind+'_'+hashlib.sha256(json.dumps(body,sort_keys=True).encode()).hexdigest()[:12]
            if name not in expected or value<expected[name][0]:
                expected[name] = (value,f.stem,key,body,c['trials'][key]['algebra'])
    assert [r['id'] for r in lib['primitives']] == sorted(expected,key=lambda k:(expected[k][0],k))
    for r in lib['primitives']:
        assert expected[r['id']] == (r['score'],r['source'],r['candidate'],r['body'],r['proof'])


def negative_tests():
    q = read(HERE/'tasks/train/tf1.json')
    spec, status = complete(q,dict(program=[dict(pair='0,1',h=1,t=2)],tree=0,late=False,residual=[23,13,5]))
    assert 'counterexample' in status['status'] and status['actual']==25
    spec['residual'][0] += 1
    try:
        prove_math(q,spec)
    except ValueError as e:
        assert 'sat' in str(e)
    else:
        raise AssertionError('wrong coefficient passed')


def verify(out, solver=False):
    if not __debug__:
        raise RuntimeError('assertions required')
    frozen()
    lib = read(out/'library.json')
    check_library(out,lib)
    if solver:
        negative_tests()
    for f in inputs('train')+inputs('holdout'):
        check_case(read(out/'cases'/f.name), f, lib, solver)
    with TemporaryDirectory() as tmp:
        dst = Path(tmp)
        shutil.copytree(out/'cases',dst/'cases')
        shutil.copy(out/'library.json',dst)
        report(dst)
        for f in dst.rglob('*'):
            if f.is_file():
                assert f.read_bytes() == (out/f.relative_to(dst)).read_bytes(), f.name
    print('PASS task hashes, rule admission, prompts, RTL, controls, selections and aggregates')


if __name__ == '__main__':
    args = [arg for arg in sys.argv[1:] if arg!='--z3']
    verify(Path(args[0]) if args else HERE/'evidence', '--z3' in sys.argv)
