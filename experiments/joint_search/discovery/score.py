"""Re-score audited evidence without EDA or a model. No test energy enters selection."""
from pathlib import Path
from collections import Counter
from itertools import product
from math import exp, log
from statistics import fmean
import csv
import sys

from ledger import CFG, HERE, read, save, inputs, generate
from planner import cost

SEEDS = ['random'+str(i) for i in CFG['random_seeds']]
ARMS = CFG['arms'] + ['all_templates']
COMPARATORS = ['legacy','random','frozen','no_library','all_templates','baseline'] + SEEDS
EPS = 1e-10


def geo(values):
    return exp(fmean(log(v) for v in values))


def compare(ratios):
    """Paired two-sided sign randomization on log costs. Ties add no information."""
    delta = [log(v) for v in ratios if abs(log(v)) > EPS]
    threshold = abs(sum(delta))-1e-12
    p = sum(abs(sum(a*b for a,b in zip(delta,s))) >= threshold
            for s in product([-1,1], repeat=len(delta)))/(2**len(delta))
    return dict(tasks=len(ratios), ratio=geo(ratios), pct=100*(geo(ratios)-1),
                wins=sum(v<0 for v in delta), ties=len(ratios)-len(delta),
                losses=sum(v>0 for v in delta), sign_flip_p=p)


def run_record(case, key):
    row = case['trials'][key]
    if 'physical' not in row:
        return dict(metrics=dict(feasible=False, checks=dict(formal=False)))
    return case['physical'][row['physical']]


def metric(case, key):
    return run_record(case, key)['metrics']


def score(case, key, test=True):
    return cost(metric(case,key), metric(case,'baseline'), test)


def options(case, arm):
    if arm == 'legacy':
        return case['legacy']
    if arm == 'all_templates':
        return case['legacy']+case['supplement']
    n = CFG['train_rounds']+1 if arm == 'learn' else CFG['budget']
    return ['baseline']+[arm+'_'+str(i) for i in range(1, n)]


def winner(case, arm):
    return min((key for key in options(case, arm) if metric(case, key)['feasible']),
               key=lambda key: score(case,key,False))


def summarize(case):
    picks = {a:winner(case,a) for a in ARMS}
    scores = {a:score(case,k) for a,k in picks.items()}
    scores.update(baseline=1., random=geo(scores[a] for a in SEEDS))
    other = {run_record(case,k).get('fingerprint') for k in options(case,'all_templates')}
    graphs = [run_record(case,k).get('fingerprint') for k in options(case,'llm')[1:]]
    first = case['traces']['llm'][0]
    m = metric(case,picks['llm'])
    w = run_record(case,picks['llm'])['wire']
    new_graph = run_record(case,picks['llm'])['fingerprint'] not in other
    return dict(op=case['op'], selected=picks, scores=scores, new_graph=new_graph,
                distinct_graphs=len(set(graphs)-{None}), distinct_outside=len(set(graphs)-other-{None}),
                selected_area=m['area'], selected_pj=m['test_energy'], selected_mhz=m['max_mhz'],
                wire_over_fixed_pct=100*(w['def_um']/w['fixed_um']-1), primitive=first.get('primitive'),
                first_score=score(case,'llm_1'))


def csv_write(path, rows):
    with path.open('w', newline='') as f:
        out = csv.DictWriter(f, fieldnames=rows[0].keys(), lineterminator='\n')
        out.writeheader()
        out.writerows(rows)


def records(cases):
    for t,c in cases.items():
        for k,row in c['trials'].items():
            m = metric(c,k)
            yield dict(task=t,split=c['split'],op=c['op'],candidate=k,physical=row.get('physical'),
                       feasible=m['feasible'],failed=','.join(name for name,value in m['checks'].items() if not value),
                       train_cost=score(c,k,False),test_cost=score(c,k),
                       **{field:m.get(field) for field in ('cycles','outputs','area','test_power','test_energy',
                          'period','max_mhz','hold','setup','wire','vias','logic_depth','max_fanout','dff')},
                       graph=run_record(c,k).get('fingerprint'))


def count(cases):
    messages = [x for c in cases.values() for x in c['messages'].values()]
    trials = [x for c in cases.values() for x in c['trials'].values()]
    real = [x for c in cases.values() for x in c['physical'].values()]
    routed = [x for x in real if 'layout' in x]
    labels = {}
    for c in cases.values():
        for arm,steps in c['traces'].items():
            for s in steps:
                token = s.get('query') if arm!='learn' else s['name']
                if token:
                    labels[(id(c),token)] = s['formal']['status'].split(';')[0]
    assert len(labels)==len(messages)
    return dict(model_calls=len(messages), model_status=dict(Counter(labels.values())),
                prompt_tokens=sum(m['response'].get('prompt_eval_count',0) for m in messages),
                generated_tokens=sum(m['response']['eval_count'] for m in messages),
                model_seconds=sum(m['response']['total_duration'] for m in messages)*1e-9,
                records=len(trials), algebra=sum('algebra' in x for x in trials),
                rejected_before_backend=sum(x['spec'] is None for x in trials),
                physical_attempts=len(real), routed=len(routed), cache_hits=sum('physical' in x for x in trials)-len(real),
                feasible=sum(x['metrics']['feasible'] for x in real),
                gate_regression_outputs=sum(x['metrics']['gate_valid'] for x in routed),
                failures=[t+'/'+k+' '+','.join(n for n,v in x['metrics']['checks'].items() if not v)
                          for t,c in cases.items() for k,x in c['physical'].items() if not x['metrics']['feasible']])


def report(out):
    files = inputs('train')+inputs('holdout')
    cases = {f.stem:read(out/'cases'/f.name) for f in files}
    task = {f.stem:read(f) for f in files}
    test = {k:summarize(c) for k,c in cases.items() if c['split']=='holdout'}
    train = {k:c for k,c in cases.items() if c['split']=='train'}
    stats = {}
    for family in ['all','matmul','fir','conv2d']:
        section = [x for x in test.values() if family in ('all',x['op'])]
        stats[family] = {a:compare([x['scores']['llm']/x['scores'][a] for x in section])
                         for a in COMPARATORS}
    bank = read(out/'library.json')
    transfer = {}
    for p in bank['primitives']:
        t, k = p['source'], p['candidate']
        c = cases[t]
        scorecard = dict(source=t, candidate=k, kind=p['kind'], train_vs_direct=p['score'],
                         test_vs_direct=score(c,k), test_vs_legacy=score(c,k)/score(c,winner(c,'legacy')),
                         tasks={})
        for u, x in test.items():
            if x['primitive'] != p['id']:
                continue
            first = x['first_score']
            legacy = x['scores']['all_templates']
            scorecard['tasks'][u] = dict(op=x['op'], direct_ratio=first,
                legacy_ratio=first/legacy if first is not None else None, selected=x['selected']['llm']=='llm_1')
        ratios = [v['legacy_ratio'] for v in scorecard['tasks'].values() if v['legacy_ratio'] is not None]
        scorecard['feasible_vs_templates'] = compare(ratios) if ratios else None
        transfer[p['id']] = scorecard
    summary = []
    (out/'selected').mkdir(exist_ok=True)
    for t,x in test.items():
        s = x['scores']
        key = x['selected']['llm']
        rtl, cert = generate(task[t], cases[t]['trials'][key]['spec'])
        (out/'selected'/(t+'.sv')).write_text(rtl)
        save(out/'selected'/(t+'.json'), cert)
        summary.append(dict(task=t, op=x['op'], llm_choice=key, legacy_choice=x['selected']['legacy'],
            frozen_choice=x['selected']['frozen'], no_library_choice=x['selected']['no_library'],
            **{k:round(s[k],7) for k in ['llm']+COMPARATORS},
            **{'pct_vs_'+k:round(100*(s['llm']/s[k]-1),5) for k in COMPARATORS[:5]},
            area_um2=x['selected_area'], energy_pj=x['selected_pj'], max_mhz=x['selected_mhz'],
            wire_over_fixed_pct=round(x['wire_over_fixed_pct'],4), new_graph=x['new_graph'],
            distinct_graphs=x['distinct_graphs'], primitive=x['primitive']))
    save(out/'aggregate.json', dict(counts=count(cases), discovery=count(train), statistics=stats, tasks=test))
    save(out/'transfer.json',transfer)
    csv_write(out/'summary.csv', summary)
    csv_write(out/'trials.csv', list(records(cases)))
    for a,v in stats['all'].items():
        print(a, round(v['pct'],3), v['wins'], v['ties'], v['losses'], round(v['sign_flip_p'],4))


if __name__ == '__main__':
    report(Path(sys.argv[1]) if len(sys.argv)>1 else HERE/'evidence')
