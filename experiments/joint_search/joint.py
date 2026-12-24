"""Joint expression/schedule/physical search. One attempt includes all checks."""
from start_refs import old_names
from physical import *
from evaluate import measure
from audit import check_layout
from planner import P,plan,filtered,cost,choose
from wire import analyze
from mat_dev.prove import check as check_mm
from fir_dev.prove import prove as check_fir
from concurrent.futures import ThreadPoolExecutor,as_completed
import argparse,traceback,random
def derived(q,g):
    if q['op']=='matmul':from mm_search import generate
    else:from fir_search import generate
    return generate(q,g[:4])
def proof(q,rtl,name):
    if q['op']=='matmul':return check_mm(rtl,*matmul.shape(q),name)
    return dict(checked_outputs=check_fir(q,name,rtl=rtl),sha256=hashlib.sha256(rtl.encode()).hexdigest())
def physical_settings(g):
    a,b=g[4:] if g else P['baseline_physical']
    return [P['physical_choices']['density'][a],P['physical_choices']['low_layer_adjustment'][b]]
def accept(q,d,p,m,pr):
    if m['rtl_sha']!=pr['sha256']:raise RuntimeError('unproved RTL')
    layout=check_layout(d,p)
    w=analyze(d,p)
    if abs(w['def_um']-m['wire'])>1.01:raise ValueError('wire length mismatch')
    if d.name!='baseline':
        b=read(d.parent/'baseline/metrics.json')
        for k in ['sdc_sha','pin_sha','cycles','outputs','side']:
            if b[k]!=m[k]:raise ValueError('constraint '+k)
    a=filtered(m);a['wire_excess']=w['def_um']/w['fixed_um']-1
    save(d/'validated.json',dict(proof=pr,layout=layout,wire=w,metrics=a))
    return a
def ref_only(pair):
    d,p=pair
    f=d/'validated.json'
    if f.exists():return read(f)['metrics']
    q=read(d.parent/'task.json')
    if not (d/'metrics.json').exists():raise FileNotFoundError(d)
    return accept(q,d,p,read(d/'metrics.json'),proof(q,(d/'dut.sv').read_text(),d.name))
def do_arm(base,p,arm,budget=5):
    q=read(base/'task.json');ref=read(base/'baseline/validated.json')['metrics']
    trace=[dict(name='baseline',genes=None,metrics=ref,score=cost(ref,ref),reason='common reference')]
    for i in range(1,budget):
        name=f'{arm}_{i}';d=base/name
        g,reason=plan(q['op'],arm,trace)
        if d.exists():raise FileExistsError(d)
        d.mkdir()
        save(d/'proposal.json',dict(genes=g,reason=reason,knobs=physical_settings(g)))
        begin=time.monotonic()
        try:
            rtl,certificate=derived(q,g)
            save(d/'expression.json',certificate)
            pr=proof(q,rtl,'derived')
            design(q,name,d,p,P['seed'],rtl)
            route(d,p,read(base/'geometry.json'),physical_settings(g))
            m=accept(q,d,p,measure(q,d,p),pr)
        except Exception as e:
            (d/'failure.txt').write_text(traceback.format_exc())
            print('REJECT',base.name,name,type(e).__name__,str(e)[-120:],flush=True)
            m=dict(feasible=False,checks={'attempt':False})
        trace.append(dict(name=name,genes=g,reason=reason,metrics=m,score=cost(m,ref),seconds=round(time.monotonic()-begin,3)))
        best=choose(trace)
        trace[-1]['incumbent']=best['name']
        save(base/(arm+'.json'),trace)
        print(base.name,name,'ok' if m.get('feasible') else 'reject',round(trace[-1]['score'] or 0,5),best['name'],flush=True)
    if best['metrics'].get('feasible'):
        shutil.copyfile(base/best['name']/'dut.sv',base/(arm+'.sv'))
    return best['name']
def parallel(jobs,fn,n):
    with ThreadPoolExecutor(max_workers=n) as pool:
        futures=[pool.submit(fn,x) for x in jobs]
        for fut in as_completed(futures):fut.result()
def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('mode',choices=['run','lab','audit'])
    ap.add_argument('output',type=Path)
    ap.add_argument('--task',type=Path)
    ap.add_argument('--jobs',type=int,default=4)
    ap.add_argument('--budget',type=int,choices=range(2,6),default=5)
    args=ap.parse_args()
    root=args.output.resolve();p=Path(os.environ['PDK']).resolve();verify_platform(p)
    if not __debug__:raise RuntimeError('enable assertions')
    if args.mode=='run':
        if not args.task:ap.error('--task <JSON> is required for run')
        q=parse(read(args.task))
        if not gen(q).variants(q):raise ValueError(q['op'])
        root.mkdir(parents=True,exist_ok=False)
        init(q,root,P['seed'])
        front(q,root,'baseline',p)
        measure(q,root/'baseline',p)
        ref_only((root/'baseline',p))
        best=do_arm(root,p,'guided',args.budget)
        if not (root/'guided.sv').exists():raise SystemExit('No candidate passed all guards')
        from bounds import bounds
        summary=dict(winner=best,bounds=bounds(q),metrics=read(root/best/'metrics.json'),
                     chosen_rtl='guided.sv',post_route_netlist=best+'/final.v',layout=best+'/final.gds')
        save(root/'result.json',summary)
        print('Winner',best,root/'guided.sv')
        return
    bases=[root/f.stem for f in sorted((BASE/'heldout').glob('[mf][1-4].json'))]
    for d in bases:assert read(d/'task.json')==read(BASE/'heldout'/(d.name+'.json'))
    if args.mode=='audit':
        parallel([(d/k,p) for d in bases for k in old_names(read(d/'task.json'))],ref_only,args.jobs)
        return
    parallel([(d/'baseline',p)for d in bases],ref_only,args.jobs)
    arms=['guided']+['rand'+str(x) for x in P['random_seeds']]
    # Interleave workload and method; each worker sees only its own history.
    items=[(d,a) for a in arms for d in bases]
    random.Random(371).shuffle(items)
    parallel(items,lambda x:do_arm(x[0],p,x[1],P['trials_including_baseline']),args.jobs)
if __name__=='__main__':main()
