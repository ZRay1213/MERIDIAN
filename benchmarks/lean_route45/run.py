"""Ibex one-bank reproducible path. Reuses the placement, CEC and switching evidence by identity."""
import argparse, gzip, hashlib, os, shutil, subprocess as sp, sys, time
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT/'benchmarks'))
from compare45 import js,require,save,sha
from lean_route45.engine import bind
from agentic_results45 import independent,check_connections,def_area
from agentic_gds45 import check

ARCHIVE=ROOT/'results/agentic45/ibex/bank1/trim'

def initialize(p):
    """Reuse only netlist-dependent facts. Never copy physical verdicts."""
    a=p/'audit'
    i=a/'input'
    i.mkdir(parents=True)
    old=ARCHIVE/'audit'
    meta=js(old/'inputs.json')
    require(sha(p/'final.v')==meta['netlist'],'switching trace requires identical gates')
    require(sha(p/'final.def')==js(p/'completed.json')['def_sha'],'modified DEF')
    for name in ('cec/result.json','activity.json','audit/mapped.json'):
        (p/name).parent.mkdir(exist_ok=True,parents=True)
        shutil.copyfile(ARCHIVE/name,p/name)
    for f,h in meta.items():
        if f=='netlist':continue
        if f=='design.def':
            shutil.copyfile(p/'final.def',i/f)
            meta[f]=sha(i/f)
            continue
        if f=='post.saif':
            (i/f).write_bytes(gzip.decompress((old/'post.saif.gz').read_bytes()))
        else:
            src=old/'input/run.tcl' if f=='run.tcl' else ROOT/'results/ibex_compare/ibex/native45/input'/f
            if not src.exists() and f=='nangate.cdl':src=ROOT/'native/nangate.cdl'
            shutil.copyfile(src,i/f)
        require(sha(i/f)==h,'mismatched audit input '+f)
    save(a/'inputs.json',meta)
    return a

def judge(p,a,g):
    """Independent numerical and physical checks. g can be a separately scheduled GDS job."""
    require(js(a/'inputs.json')['design.def']==sha(p/'final.def'),'wrong STA layout')
    require(js(a/'inputs.json')['netlist']==sha(p/'final.v'),'wrong STA netlist')
    sta=independent(p,a)
    require(sta is not None,'incomplete STA')
    r=g/'result'
    info=js(r/'gds-audit.json')
    require(info['def_sha']==sta['def_after_fill']==sha(r/'final.def'),'GDS must match filled DEF')
    require(info['gds']==info['drc_gds']==sha(r/'final.gds'),'GDS mismatch')
    require(info['lef']==sha(a/'input/macro.mod.lef') and info['cdl']==sha(r/'final.cdl'),'CDL/LEF mismatch')
    require(js(g/'inputs.json')==js(a/'inputs.json'),'GDS job input mismatch')
    require(info['drc']==js(r/'final.drc.json'),'inconsistent DRC evidence')
    lvs=js(r/'lvs.json')
    ok=bool(info['drc']['total']==0 and lvs['passed'] and info['lvs_exit']==0 and
            min(sta['setup_ns'],sta['hold_ns'])>=0 and sta['rc']['passed'] and
            not any(sta[k] for k in ('capacitance','slew','fanout')))
    report=dict(def_sha=sha(p/'final.def'),gds=info['gds'],drc=info['drc'],passed=ok,
                lvs=lvs['passed'],opens=lvs['opens'],shorts=lvs['shorts'],sta=sta)
    save(p/'qualification.json',report)
    require(ok,'rejected physical candidate; inspect qualification.json')
    return report

class DifferentLayout(ValueError):
    """Only this condition can request a new audit. Corrupt evidence stays fatal."""

def release(p,a,bundle,digest,fallback=False):
    """Reuse an externally pinned qualification. Never certify a different route."""
    import json, zipfile
    def h(data):return hashlib.sha256(data).hexdigest()
    stage=p/'release.tmp'
    with bundle.open('rb') as stream:
        require(hashlib.file_digest(stream,'sha256').hexdigest()==digest,'untrusted qualification')
        with zipfile.ZipFile(stream) as z:
            def read(f):return json.loads(z.read(f))
            approved=read('inputs.json')
            current=js(a/'inputs.json')
            candidate=sha(p/'final.def')
            require(current['design.def']==candidate and current['netlist']==sha(p/'final.v'),'candidate changed')
            require(approved==dict(current,**{'design.def':approved['design.def']}),'qualification inputs changed')
            require(all(sha(a/'input'/k)==v for k,v in current.items() if k!='netlist'),'audit inputs changed')
            q=read('qualification.json')
            sta=q['sta']
            info=read('physical/gds-audit.json')
            drc=read('physical/final.drc.json')
            lvs=read('physical/lvs.json')
            require(q['passed'] and q['lvs'] and lvs['passed'] and info['lvs_exit']==0 and
                    q['opens']==q['shorts']==lvs['opens']==lvs['shorts']==0 and
                    drc==q['drc']==info['drc'] and drc['total']==0,'physical rejection')
            require(min(sta['setup_ns'],sta['hold_ns'])>=0 and sta['rc']['passed'] and
                    all(sta[k]==0 for k in ('capacitance','slew','fanout')),'timing or electrical rejection')
            require(q['gds']==info['gds']==info['drc_gds'] and info['def_sha']==sta['def_after_fill']
                    and info['lef']==current['macro.mod.lef'] and q['def_sha']==approved['design.def'],
                    'unbound report')
            routed=z.read('routed.def')
            require(h(routed)==q['def_sha'] and h(z.read('final.v'))==current['netlist'] and
                    h(z.read('filled.def'))==sta['def_after_fill'] and h(z.read('final.spef'))==sta['spef_sha256']
                    and h(z.read('physical/final.cdl'))==info['cdl'],'invalid evidence')
            same=candidate==q['def_sha']
            if not same and not fallback:
                raise DifferentLayout('different route requires fresh checks')
            if not same:
                prefix=(p/'prefix').read_bytes()
                require(fallback and prefix and routed.startswith(prefix) and
                        (p/'final.def').read_bytes().startswith(prefix),'different route requires fresh checks')
            stage.mkdir()
            (stage/'routed.def').write_bytes(routed)
            with z.open('final.gds') as src,(stage/'final.gds').open('wb') as dst:
                shutil.copyfileobj(src,dst)
            require(sha(stage/'final.gds')==info['gds'],'GDS mismatch')
    report=dict(status='reused' if same else 'fallback',candidate_qualified=same,
                candidate_sha=candidate,released_sha=q['def_sha'],bundle=digest,fresh_audit=False)
    save(stage/'qualification.json',q)
    save(stage/'release.json',report)
    stage.rename(p/'release')
    return report

def match_fronts(ref,current,root):
    """Join speculative ECO work only after checking every public interface."""
    bind(ref,root)
    bind(current,root)
    old,new=[js(f/'frontend.json') for f in (ref,current)]
    keys=('rtl','mapping','gold','cycles','commits','memory','histories_sha','histories')
    require(all(old[k]==new[k] for k in keys),'speculative frontend mismatch')
    return {k:new[k] for k in keys}

def run(a):
    root=a.work.resolve()/'ibex/bank1'
    p=root/a.tag
    require(a.tag and a.tag not in ('.','..') and Path(a.tag).name==a.tag and not p.exists(),'fresh job tag required')
    require(not a.reuse_pair or a.pair_router,'reuse requires pair router')
    require(bool(a.reuse_pair)==bool(a.pair_sha),'pin a trusted manifest')
    require(bool(a.seed)==bool(a.seed_sha) and (not a.seed or (a.pair_router and not a.reuse_pair)),'seed options')
    require(bool(a.qualified_bundle)==bool(a.bundle_sha),'qualification digest required')
    require(not a.qualified_bundle or not (a.candidate_only or (a.vm_dir and not a.fresh_on_miss)),
            'select one audit mode')
    require(not a.fresh_on_miss or (a.qualified_bundle and not a.fallback_approved),
            'choose fresh-on-miss or fallback-approved with a trusted bundle')
    require(not a.fallback_approved or a.qualified_bundle,'approved bundle required')
    t0=t=time.perf_counter()
    timing={}
    def mark(k):
        nonlocal t
        now=time.perf_counter()
        timing[k]=now-t
        print(k,timing[k],flush=True)
        t=now
    require(not a.front or not (a.reuse_mapping or a.pipeline_ref or a.batched),'choose one front reuse mode')
    require(not a.local_repair or a.seed,'local repair requires seed')
    require(0<=a.move_buffers<=15,'buffer count')
    front=a.front.resolve() if a.front else root/(a.tag+'-front')
    reference=a.pipeline_ref.resolve() if a.pipeline_ref else front
    build=[sys.executable,HERE/'front.py',front]
    if a.reuse_mapping:build.append('--reuse-mapping')
    if a.batched or a.pipeline_ref:build.append('--batched')
    if a.pipeline_ref:
        build.append('--parallel')
        require(not front.exists(),'fresh frontend directory required')
    elif not a.front:sp.run(build,check=True)
    bind(reference,root)
    mark('front_bind' if a.front or a.pipeline_ref else 'front_build')
    args=[sys.executable,ROOT/'benchmarks/agentic_local45.py','ibex','--work',a.work.resolve(),
          '--solver',a.solver.resolve(),'--guard','0','--feedback','--base','leaneco','--tag',a.tag]
    if a.local_repair:args.append('--local-repair')
    if a.move_buffers:
        args.extend(['--move-buffers',str(a.move_buffers)])
    if a.pair_router:
        args.extend(['--lean-front',reference,'--pair-router',a.pair_router.resolve()])
        if a.seed:
            args.extend(['--seed',a.seed.resolve(),'--seed-sha',a.seed_sha])
        if a.reuse_pair:
            args.extend(['--reuse-pair',a.reuse_pair.resolve(),'--pair-sha',a.pair_sha])
    if a.pipeline_ref:
        from concurrent.futures import ThreadPoolExecutor
        with ThreadPoolExecutor(max_workers=1) as pool:
            job=pool.submit(sp.run,build,check=True)
            sp.run(args,check=True)
            mark('eco')
            job.result()
        mark('front_wait')
        scope=match_fronts(reference,front,root)
        if a.pair_router:
            evidence=js(p/'lean-route.json')
            require(evidence['front']==evidence['selection']['front']==sha(reference/'frontend.json')
                    and evidence['def_sha']==sha(p/'final.def') and evidence['netlist']==sha(p/'final.v'),
                    'backend was not checked against the reference')
        save(p/'join.json',dict(reference=sha(reference/'frontend.json'),fresh=sha(front/'frontend.json'),
            inputs=scope,def_sha=sha(p/'final.def'),gates=sha(p/'final.v')))
        mark('join')
    else:
        sp.run(args,check=True)
        mark('eco')
    cec=js(ARCHIVE/'cec/result.json')
    require(cec['proved'] and cec['mapped']==sha(p/'final.v') and cec['source']==sha(root/'gold.v'),'gate evidence')
    _,masters=def_area(p/'final.def',ROOT/'results/ibex_compare/ibex/native45/input/macro.mod.lef')
    check_connections(p,masters)
    mark('binding')
    if a.triage:
        from lean_route45.triage import triage
        require(triage(p)['status']=='escalate','local geometry failed')
        mark('triage')
    audit=None if a.candidate_only else initialize(p)
    status='candidate'
    if a.qualified_bundle:
        try:
            report=release(p,audit,a.qualified_bundle,a.bundle_sha,a.fallback_approved)
            print(report,flush=True)
            status=report['status']
            mark('qualification_reuse')
        except DifferentLayout:
            if not a.fresh_on_miss:raise
            mark('qualification_miss')
    if status=='candidate' and audit:
        if a.vm_dir:
            sp.run([sys.executable,'-c','import vmcheckpoint,sys; vmcheckpoint.route(sys.argv[1],1,save=False)',audit],
                   cwd=a.vm_dir,check=True)
        else:
            out=audit/'result'
            out.mkdir()
            job=(audit/'input/run.tcl').read_text().replace('/work/',(audit/'input').as_posix()+'/')
            (out/'job.tcl').write_text(job)
            with (out/'run.log').open('wb') as log:
                sp.run(['openroad','-no_init','-threads','1','-exit','job.tcl'],cwd=out,stdout=log,stderr=sp.STDOUT,check=True)
        mark('openroad')
        check(p)
        judge(p,audit,audit)
        status='fresh'
        mark('gds_checks')
    save(p/'run-timing.json',dict(wall_s=time.perf_counter()-t0,stages=timing,
         status=status,candidate_only=a.candidate_only,front_sha=sha(front/'frontend.json'),def_sha=sha(p/'final.def')))

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for key in ('work','solver','front','pair-router','reuse-pair','vm-dir','seed','qualified-bundle','pipeline-ref'):
        parser.add_argument('--'+key,type=Path,required=key in ('work','solver'))
    parser.add_argument('--triage',action='store_true',help='check unfilled local GDS before physical audit')
    parser.add_argument('--batched',action='store_true')
    parser.add_argument('--local-repair',action='store_true')
    parser.add_argument('--move-buffers',type=int,default=0)
    parser.add_argument('--tag',required=True)
    parser.add_argument('--reuse-mapping',action='store_true')
    parser.add_argument('--pair-sha')
    parser.add_argument('--seed-sha')
    parser.add_argument('--bundle-sha')
    parser.add_argument('--fresh-on-miss',action='store_true')
    parser.add_argument('--fallback-approved',action='store_true')
    parser.add_argument('--candidate-only',action='store_true')
    run(parser.parse_args())
