"""Post-hoc controls. These measurements are never fed to either main search arm."""
from joint import *
def frozen_program(q,m):
    state=[dict(name='baseline',metrics=m,genes=None)]
    controls=[]
    for i in range(1,P['trials_including_baseline']):
        g,reason=plan(q['op'],'guided',state)
        controls.append((g,reason))
        state.append(dict(name='placebo'+str(i),metrics=m,genes=g))
    return controls
def remeasure(base,name,q,g,p,rtl,rule):
    d=base/name
    d.mkdir()
    save(d/'proposal.json',dict(genes=g,reason=rule,knobs=physical_settings(g)))
    try:
        pr=proof(q,rtl,'derived')
        design(q,name,d,p,P['seed'],rtl)
        # Freeze cell IDs as well. Yosys insbuf can assign a different order on replay.
        if rule.startswith('same RTL as '):
            orig=base/rule.split()[-1]
            assert sha(d/'dut.sv')==sha(orig/'dut.sv')
            shutil.copyfile(orig/'mapped.v',d/'mapped.v')
        route(d,p,read(base/'geometry.json'),physical_settings(g))
        m=accept(q,d,p,measure(q,d,p),pr)
    except Exception:
        (d/'failure.txt').write_text(traceback.format_exc())
        m=dict(feasible=False,checks={'attempt':False})
    print(base.name,name,m['feasible'],flush=True)
    return m
def theoretical(item):
    base,p=item
    ref=read(base/'baseline/validated.json')['metrics'];q=read(base/'task.json')
    entries=[]
    for i,(g,reason) in enumerate(frozen_program(q,ref),1):
        k='frozen_'+str(i)
        m=remeasure(base,k,q,g,p,derived(q,g)[0],reason)
        entries.append(dict(genes=g,name=k,reason=reason,score=cost(m,ref),metrics=m))
    save(base/'frozen.json',entries)
def crossed(item):
    base,p=item
    q=read(base/'task.json')
    def ready():
        f=base/'guided.json'
        return f.is_file() and len(read(f))==P['trials_including_baseline'] and all((base/k/'validated.json').is_file() for k in old_names(q))
    for _ in range(900):
        if ready():break
        time.sleep(2)
    if not ready():raise RuntimeError('crossed control requires completed parent cases')
    trace=read(base/'guided.json')
    ref=trace[0]['metrics']
    olds=[dict(name=k,metrics=read(base/k/'validated.json')['metrics']) for k in old_names(q)]
    old=choose(olds)
    ok=[h for h in trace[1:] if h['metrics']['feasible']]
    if not ok:return
    best=min(ok,key=lambda h:cost(h['metrics'],ref))
    key=best['name'];g=best['genes'];rows=[]
    for k,src,knobs in [('new_default',key,g[:4]+P['baseline_physical']),('legacy_retuned',old['name'],g)]:
        m=remeasure(base,k,q,knobs,p,(base/src/'dut.sv').read_text(),'same RTL as '+src)
        if (base/k/'mapped.v').exists():assert sha(base/k/'mapped.v')==sha(base/src/'mapped.v')
        rows.append(dict(name=k,source=src,metrics=m,score=cost(m,ref),physical=physical_settings(knobs)))
    save(base/'cross.json',rows)
if __name__=='__main__':
    root=Path(sys.argv[1]).resolve();p=Path(os.environ['PDK']).resolve()
    verify_platform(p)
    cases=[(root/f.stem,p) for f in sorted((BASE/'heldout').glob('[mf][1-4].json'))]
    parallel(cases,crossed if sys.argv[2]=='cross' else theoretical,int(os.environ.get('JOBS','4')))
