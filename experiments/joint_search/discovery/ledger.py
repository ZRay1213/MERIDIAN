"""Verify raw P&R, provenance and prompts. Export a self-contained summary per workload."""
from pathlib import Path
import hashlib
import json
import sys

from transfer import CFG, HERE, applicable, learn_library, read, save, result, inputs
from transfer import generate, observations, prove_math, prompt, complete, sha
from competitors import sample
from supplement import extra
from bench import stimulus
from collect import extract

POLICIES = ('llm', 'frozen', 'no_library')
FIXED = ('pin_sha', 'sdc_sha', 'route_sha', 'cycles', 'outputs', 'side')


def check_physical(base, key):
    """extract checks STA brackets, activity, checksums, vectors and KLayout evidence."""
    d = base/key
    rec = result(d)
    if rec.get('error'):
        return dict(metrics=rec['metrics'], error=rec['error'], seconds=rec['seconds'])
    verified = extract(d)
    assert verified['metrics'] == rec['metrics'] and verified['fingerprint'] == rec['mapped_graph']
    assert verified.pop('proposal') is None
    assert verified.pop('physical') == [CFG['density'], CFG['routing_adjustment']]
    script = (d/'route.tcl').read_text()
    for clause in [f"-density {CFG['density']:.2f}", f"metal2-metal3 {CFG['routing_adjustment']:.2f}",
                   f"-or_seed {CFG['route_seed']} "]:
        assert clause in script
    assert f"-period {CFG['clock_ns']:.3f} " in (d/'clock.sdc').read_text()
    return dict(**verified, seconds=rec['seconds'])


def check_prompt(task, q, b, policy, history, row, lib, queue, messages):
    step = len(history)+1
    train = policy == 'learn'
    rules = [] if train or policy == 'no_library' else applicable(q, lib)
    if step == 1 and rules:
        assert row['primitive'] == rules[0]['id'] and row['raw'] == rules[0]['proposal']
        return
    token = task+'_'+('start' if not train and step == 1 else row['name'])
    if not train:
        assert row['query'] == token
    ask = prompt(q, b, history, rules, 20152+step if train else 73019+step, policy == 'frozen')
    assert ask == read(queue/(token+'.ask')), token
    reply = read(queue/(token+'.reply'))
    assert reply['model'] == CFG['model'] and reply['done']
    content = reply['message']['content']
    try:
        content = json.loads(content)
    except json.JSONDecodeError:
        pass
    assert content == row['raw']
    messages[token] = dict(request=ask, response=reply)


def verify_vectors(d, q):
    meta = read(d/'standard/vectors.json')
    for series, items in stimulus(q, CFG['seed']).items():
        assert (d/'standard'/(series+'.txt')).read_text() == ''.join('%d %d %d %d %d\n'%x for x in items)
        assert meta[series] == dict(ticks=len(items), valid=sum(x[3] for x in items))
    return meta


def audit(f, root, lib):
    d = root/f.stem
    q = read(f)
    assert q == read(d/'task.json')
    train = f.parent.name == 'train'
    b = result(d/'baseline')['metrics']
    assert b['feasible']
    msgs, traces, rows, physical = {}, {}, {}, {}
    legacy = CFG['legacy'][q['op']]
    extra_arms = [] if train else extra(q)
    for k in legacy + extra_arms:
        rows[k] = dict(spec=k)
    policies = ['learn'] if train else POLICIES
    for policy in policies:
        trace = traces[policy] = read(d/(policy+'.json'))
        assert len(trace) == (CFG['train_rounds'] if train else CFG['budget']-1)
        for index, step in enumerate(trace):
            name = policy+'_'+str(index+1)
            assert step['name'] == name
            check_prompt(d.name, q, b, policy, trace[:index], step, lib, root.parent/'queue', msgs)
            spec = step['spec']
            if spec is None:
                assert step['formal']['status'] == 'rejected' and not result(d/name)
            else:
                compiled, status = complete(q, step['raw'])
                assert compiled == spec
                if not train:
                    status.update(prove_math(q, compiled))
                assert step['formal'] == status
                assert observations(result(d/name), b) == step['observation']
            rows[name] = dict(spec=spec)
    if not train:
        for seed in CFG['random_seeds']:
            for i in range(1, CFG['budget']):
                raw = sample(q, seed, i, f.stem)
                spec, _ = complete(q, raw)
                rows[f'random{seed}_{i}'] = dict(spec=spec, raw=raw)
    assert {p.parent.name for p in d.glob('*/result.json')} == {k for k,v in rows.items() if v['spec'] is not None}
    for k,row in rows.items():
        spec = row['spec']
        if spec is None:
            continue
        assert spec == read(d/k/'spec.json')
        if isinstance(spec, dict):
            row['algebra'] = prove_math(q, spec)
        rec = result(d/k)
        key = row['physical'] = rec.get('reuse', k)
        if key not in physical:
            physical[key] = check_physical(d, key)
        verified = physical[key]
        assert rec['metrics'] == verified['metrics']
        if 'error' in verified:
            continue
        assert rec['mapped_graph'] == verified['fingerprint']
        encoded = hashlib.sha256(generate(q, spec)[0].encode()).hexdigest()
        assert encoded == rec['metrics']['rtl_sha']
        assert all(rec['metrics'][col] == b[col] for col in FIXED), (f,k)
    return dict(task_sha=sha(f), split=f.parent.name, op=q['op'], legacy=legacy, supplement=extra_arms,
                vectors=verify_vectors(d, q), messages=msgs, traces=traces, trials=rows, physical=physical)


def collect(root, out):
    if not __debug__:
        raise RuntimeError('assertions required')
    root = root.resolve()
    out.mkdir(exist_ok=True, parents=True)
    (out/'cases').mkdir(exist_ok=True)
    lib = learn_library(root)
    assert lib == read(root/'library.json')
    save(out/'library.json', lib)
    save(out/'model.json', read(root.parent/'queue/model.json'))
    for f in inputs('train') + inputs('holdout'):
        case = audit(f, root, lib)
        save(out/'cases'/(f.stem+'.json'), case)
        print('audited', f.stem, len(case['trials']), len(case['physical']), flush=True)


if __name__ == '__main__':
    collect(Path(sys.argv[1]), Path(sys.argv[2]) if len(sys.argv)>2 else HERE/'evidence')
