"""Bind a real v5 ECO run to the Ibex frontend, maximum flow witness and Lean checker."""
import json, os, shutil, subprocess as sp, time
from pathlib import Path
from compare45 import ROOT,js,require,save,sha
from .geometry import blocks,native
from .compact import contracted
from .seed import attach,CONTROL
from .cut import problem,verify
HERE=Path(__file__).resolve().parent
PAIR=('routes.fast','routes.full')
FILES=PAIR+('graph.json',)
INPUTS=('prefix','terms','route.db','netlist.v','layout','limits','timing','controls','logic')
VIA=1000

def certificate(doc,cert,out):
    delta,edges=problem(doc,VIA)
    value=verify(delta,edges,cert)
    flow=iter(cert['flow'])
    support=[(i,j,f) for (i,j),f in zip(edges,cert['flow'][sum(v!=0 for v in delta):],strict=True) if f]
    with (out/'witness.txt').open('w',encoding='ascii',newline='\n') as f:
        print(len(delta),len(support),file=f)
        for (_,l,v,r,w),bit,d in zip(doc['nodes'],cert['x'],delta,strict=True):
            print(l+VIA*v,r+VIA*w,bit,next(flow) if d else 0,file=f)
        for i,j,w in support:
            print(i,j,w,file=f)
    return value-sum(delta)

def compile_proofs(out):
    lean=os.environ.get('LEAN','lean')
    proof=out/'proof'
    proof.mkdir()
    shutil.copyfile(ROOT/'results/meridian_audit/Audit.lean',proof/'Audit.lean')
    for f in ('Route.lean','Check.lean'):
        shutil.copyfile(HERE/f,proof/f)
    env=dict(os.environ,LEAN_PATH=str(proof))
    with (proof/'check.log').open('wb') as log:
        for args in [['-o','Audit.olean','Audit.lean'],['-o','Route.olean','Route.lean']]:
            sp.run([lean,*args],env=env,cwd=proof,check=True,stdout=log,stderr=sp.STDOUT,timeout=180)
    return lean,env,proof

def prove(out,front,compiled):
    lean,env,proof=compiled.result()
    extra=[]
    if (out/'moves.json').exists():
        from .placement import certificate as placement_cert
        text=placement_cert(js(out/'moves.json'))
        if text is not None:
            extra=[out/'placement.txt']
            extra[0].write_bytes(text.encode('ascii'))
    with (proof/'check.log').open('ab') as log:
        sp.run([lean,'--run','Check.lean',front/'learn/histories.csv',out/'witness.txt',*extra],
               env=env,cwd=proof,check=True,stdout=log,stderr=sp.STDOUT,timeout=180)
    text=(proof/'check.log').read_text()
    require('sorryAx' not in text and all(k in text for k in ('Route.scc_fee','Route.support_optimal','Route.compose_A','Route.cut_correct','FRONT_OK 4418','CUT_OK ')),'Lean failed')
    require('Placement.optimum' in text and (not extra or 'PLACE_OK ' in text),'placement check')
    return text.strip().splitlines()[-1]

def assemble(doc,cert,out):
    (a,tail),(b,end)=[blocks((out/f).read_bytes()) for f in PAIR]
    require(tail==end and a.keys()==b.keys() and len(a)==doc['total_nets'],'fragment mismatch')
    choice={node[0]:bit for node,bit in zip(doc['nodes'],cert['x'],strict=True)}
    require(len(choice)==len(cert['x']) and choice.keys()<=a.keys(),'invalid selection')
    with (out/'routes').open('wb') as stream:
        for key in a:stream.write((b if choice.get(key) else a)[key])
        stream.write(tail)

def restore(cache,digest,out,inputs):
    m=cache/'candidates.json'
    require(sha(m)==digest,'expected trusted candidate manifest digest')
    stored=js(m)
    require(stored['inputs']==inputs,'changed ECO or extractor inputs')
    for f in FILES:
        shutil.copyfile(cache/f,out/f)
        require(sha(out/f)==stored['files'][f],'changed candidate '+f)
    return js(out/'graph.json')

def select(out,front,exe,cache,digest,seed,seed_sha,local,route):
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(max_workers=1) as pool:
        compiled=pool.submit(compile_proofs,out)
        return route_and_check(out,front,exe,cache,digest,seed,seed_sha,local,route,compiled)

def route_and_check(out,front,exe,cache,digest,seed,seed_sha,local,route,compiled):
    from route_flags import names
    start=last=time.perf_counter()
    times={}
    def tick(k):
        nonlocal last
        now=time.perf_counter()
        times[k]=now-last
        last=now
    require(not any(n in os.environ for n in names()|CONTROL),'unset v5 overrides')
    require('UNITS DISTANCE MICRONS 2000' in (out/'prefix').read_text(),'unexpected DBU')
    name='router.exe' if os.name=='nt' else 'router'
    shutil.copy2(exe,out/name)
    inputs={f:sha(out/f) for f in INPUTS+(name,)}
    inputs['extractor_code']=sha(HERE/'geometry.py')
    inputs['provenance']=sha(out.parent/'provenance.json')
    projector=exe.with_name('project'+exe.suffix)
    inputs['native']=sha(projector)
    trace={}
    if cache:
        doc=restore(cache,digest,out,inputs)
        save(out/'route_flags.json',{})
        tick('reuse_candidates')
    else:
        require(not (out/'routes.fast').exists(),'stale pair')
        opts={'MERIDIAN_PAIR':1}
        if seed:
            trace['moved']=attach(seed,seed_sha,out,exe,local)
            if local:
                trace['local_repair']=True
                opts['MERIDIAN_LOCAL']=1
            trace['seed']=seed_sha
            opts['MERIDIAN_PARENT']=1
            tick('restore')
        try:
            require(route('pair',opts,1100)==0,'pair routing conflicts')
            log=(out/'route.pair.log').read_text(errors='replace')
            require('Complete grid scan conflicts=0' in log,'missing full scan')
            if local:require('Local seed moved=' in log and 'Local polish queue=' in log,'missing local trace')
            elif seed:require('Polish replay reused=' in log and 'R0 moved=' in log,'missing delta trace')
        except (sp.SubprocessError,ValueError) as exc:
            if not seed:raise
            trace['fallback']=str(exc)
            if (out/'routes.fast').exists():(out/'routes.fast').rename(out/'rejected.fast')
            require(route('rebuild',{'MERIDIAN_PAIR':1},1100)==0,'rebuild failed')
            require('Complete grid scan conflicts=0' in (out/'route.rebuild.log').read_text(),'scan')

        (out/'routes').rename(out/'routes.full')
        tick('route_pair')
        doc=native([out/f for f in PAIR],projector)
        (out/'graph.json').write_text(json.dumps(doc,separators=(',',':')),encoding='utf8')
        tick('extract')
    hashes={f:sha(out/f) for f in FILES}
    require([hashes[f] for f in PAIR]==doc['hashes'],'candidate graph mismatch')
    save(out/'candidates.json',dict(inputs=inputs,files=hashes))
    delta,edges=problem(doc,VIA)
    cert,quotient=contracted(delta,edges)
    # All-polished is always a feasible assignment in the implication model.
    # Prefer it on a tie. Its independently checked geometry can then be reused.
    if sum(v*b for v,b in zip(delta,cert['x'],strict=True))==sum(delta):
        cert['x']=[1]*len(delta)
    tick('solve')
    gap=certificate(doc,cert,out)
    (out/'solution.json').write_text(json.dumps(cert,separators=(',',':')))
    tick('check')
    status=prove(out,front,compiled)
    if (out/'moves.json').exists():
        trace['moves_sha']=sha(out/'moves.json')
        trace['placement_proved']=(out/'placement.txt').exists()
    tick('lean_wait_and_check')
    if all(cert['x']):
        shutil.copyfile(out/'routes.full',out/'routes')
    else:
        assemble(doc,cert,out)
    tick('assemble')
    return dict(seconds=time.perf_counter()-start,stages=times,delta=trace,quotient=quotient,delta_vs_full_dbu=gap,
                manifest=sha(out/'candidates.json'),proof=status,polished=sum(cert['x']),
                witness=sha(out/'witness.txt'),front=sha(front/'frontend.json'),routes=sha(out/'routes'))

def bind(front,root):
    record=js(front/'frontend.json')
    m=js(ROOT/'results/closure45/ibex/mapping.json')
    provenance=js(root/'provenance.json')
    require(provenance['core']=='ibex' and provenance['banks']==1 and provenance['gold']==record['gold'],'APR inputs')
    require(all(sha(root/'data'/f)==v for f,v in provenance['inputs'].items()),'stale physical inputs')
    require(record['gold']==sha(root/'gold.v')==m['mapped'] and m['proved'],'gold')
    require(record['rtl']==m['source']['rtl'] and record['mapping']==m['source']['mapping'],'RTL mapping')
    require(record['memory']==sha(front/'learn/spec.json') and js(front/'learn/spec.json')==
            {k:[0] for k in ('R','P','F','L','X','out')},'direct A only')
    require(record['histories_sha']==sha(front/'learn/histories.csv'),'holdout histories')
    require(record['commits']==sha(front/'commits.json') and js(front/'commits.json')==
            js(ROOT/'results/agentic45/ibex/bank1/trim/commits.json'),'commit evidence')

def finish(out,front,selection):
    from agentic_results45 import def_area,check_connections
    start=time.perf_counter()
    bind(front,out.parent)
    cec=js(ROOT/'results/agentic45/ibex/bank1/trim/cec/result.json')
    require(cec['proved'] and cec['source']==sha(out.parent/'gold.v') and cec['mapped']==sha(out/'final.v'),'CEC scope')
    _,masters=def_area(out/'final.def',ROOT/'results/ibex_compare/ibex/native45/input/macro.mod.lef')
    gates=check_connections(out,masters)
    result=dict(selection=selection,front=sha(front/'frontend.json'),def_sha=sha(out/'final.def'),
                netlist=sha(out/'final.v'),instances=gates,scope='candidate only; independent physical audit required',
                check_seconds=time.perf_counter()-start)
    save(out/'lean-route.json',result)
    print(json.dumps(result),flush=True)
