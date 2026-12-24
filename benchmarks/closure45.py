"""Run or resume the four checks. Attach to an existing route without modifying it."""
from compare45 import ROOT, CORES, js, save, sha, require, read, active_route
from pathlib import Path
import argparse, sys, re, subprocess as sp, shutil, time
from grid_metrics45 import collect
from gls45 import run as simulate
from lec45 import prove
from mapping_lec45 import run as cec

def mapping(r,w):
    p=w/'premap'
    if not (p/'generic.json').exists():
        sp.run([shutil.which('node') or 'node',ROOT/'benchmarks/premap45.mjs',r,p],check=True)
    if not (p/'result.json').exists():cec(r,p)
    v=js(p/'result.json')
    require(v['proved'] and v['mapped']==sha(r/'native45/input/top.v') and
            v['source']['rtl']==sha(r/'flow/results/Abin/soc.sv') and
            v['source']['generic']==sha(p/'generic.json') and
            all(sha(p/(k+'.aig'))==x for k,x in v['aig'].items()),'stale CEC')
    return v

def feedback(base,now):
    require(base['core']==now['core'] and base['stimulus']==now['stimulus'] and
            base['period_ns']==now['period_ns'],'unmatched workloads')
    metrics=['area_um2','setup_ns','hold_ns','cycles','total_mW','energy_nJ','paired_loss_mV',
             'vdd_max_uA','vss_max_uA','antenna','cap','slew']
    return dict(delta_after_minus_before={k:now[k]-base[k] for k in metrics},
                physical_pass=now['physical_pass'],em_signoff=False,
                review=[k for k in ('paired_loss_mV','vdd_max_uA','vss_max_uA','area_um2','energy_nJ')
                        if now[k]>base[k]],blocking=now['blocking'])

def evaluate(r,w,vm):
    b=r/'native45'
    ck=js(b/'checks.json')
    d=b/ck['directory']
    ppa=js(b/'activity-power.json')
    mapped=mapping(r,w)
    pre=b/'input/top.v';post=d/'final.v'
    if not (w/'lec/result.json').exists():prove(w/'lec',pre,post,b/'input/cells.lib')
    le=js(w/'lec/result.json')
    require(le['proved'] and le['gold']==mapped['mapped'] and le['flop_count']==mapped['flops'] and
            le['gate']==sha(post)==ppa['netlist_sha256']==ck['exported_sha256']['final.v'] and
            le['library']==mapped['source']['library']==sha(b/'input/cells.lib') and
            le['miter']==sha(w/'lec/miter.sv') and (w/'lec/witness.json').exists(),'stale LEC')
    grid=w/'grid'
    if not (grid/'result/run.log').exists():
        sp.run([sys.executable,'-u',ROOT/'benchmarks/grid45.py',r.name,'--work',grid,
                '--experiment',r.parent.name]+(['--vm-root',vm] if vm else []),check=True)
    pdn=collect(r,grid)
    if not (w/'gls/result.json').exists():simulate(r,grid,w/'gls')
    sim=js(w/'gls/result.json')
    batch=js(r/'flow/results/Abin/batch.json')
    log=read(w/'gls/sim.log')
    got=[(int(i),int(t),int(v,16)) for i,t,v in re.findall(r'COMMIT (\d+) (\d+) (\S+)',log)]
    require(got==[(x['id'],x['cycles'],x['gold']&0xffffffff) for x in batch] and
            sim['clock_probe_fs']>0 and re.findall(r'ROOT_FS (\d+)',log)==[str(sim['clock_probe_fs'])] and
            sim['transcript']==sha(w/'gls/sim.log') and sim['stimulus']==sha(r/'flow/results/Abin/images.hex') and
            sim['sdf']==pdn['files']['routed.sdf'] and sim['netlist']==le['gate'] and
            sim['spef']==ppa['spef_sha256'] and sim['matched'] and sim['period_ns']==ppa['period_ns'] and
            sim['cycles']==ppa['cycles']==sum(t for i,t,v in got) and
            sim['commits']==len(got)==55 and sim['timingcheck_blocks']==mapped['flops'] and
            sim['instances']==pdn['paired']['cells'],'inconsistent timed replay')
    result=dict(core=r.name,experiment=r.parent.name,stimulus=sim['stimulus'],cycles=sim['cycles'],
                period_ns=sim['period_ns'],total_mW=pdn['power_mW'],energy_nJ=ppa['energy_nJ'],**ppa['sta'],
                paired_loss_mV=pdn['paired']['max_loss_mV'],vdd_max_uA=pdn['VDD']['max_uA'],
                vss_max_uA=pdn['VSS']['max_uA'],cap=ppa['electrical']['max capacitance']['post'],
                slew=ppa['electrical']['max slew']['post'],antenna=ck['gds_drc']['total'],
                blocking=[k for k,v in ck['checks'].items() if not v],
                physical_pass=ck['physical_pass'],em_signoff=False,
                netlist=le['gate'],lec_bits=mapped['compared_bits'],timed_commits=len(got),
                static_grid='FULL',power_activity='original post-route zero-delay SAIF')
    require(abs(result['total_mW']*result['cycles']*result['period_ns']/1000-result['energy_nJ'])<.001,'energy')
    save(w/'summary.json',result)
    return result

def before_after(core,work,vm):
    root=ROOT/'results'
    a=evaluate(root/'ibex_compare'/core,work/core,vm)
    b=evaluate(root/'ibex_repair'/core,work/'repair'/core,vm)
    save(work/'repair'/core/'delta.json',feedback(a,b))

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--work',type=Path,required=True)
    p.add_argument('--vm-root',type=Path)
    p.add_argument('--core',choices=CORES)
    p.add_argument('--watch-repair',action='store_true',help='wait for finish45 archives, keep physical failures visible')
    p.add_argument('--arch',action='store_true',help='also run fresh and archived model tests')
    args=p.parse_args()
    work=args.work.resolve();work.mkdir(parents=True,exist_ok=True)
    cores=[args.core] if args.core else list(CORES)
    if args.arch:
        from eval_arch45 import run
        run(work,2026122409)
    vm=args.vm_root.resolve() if args.vm_root else None
    if not args.watch_repair:
        from edge_gls45 import run as edges
        for core in cores:
            result=evaluate(ROOT/'results/ibex_compare'/core,work/core,vm)
            if not (work/core/'gls/edges.json').exists():edges(core,work/core)
            print(result,flush=True)
        return
    errors={}
    for core in cores:
        mapping(ROOT/'results/ibex_repair'/core,work/'repair'/core)
        print(core,'awaiting final repair archive',flush=True)
    while cores:
        for core in cores.copy():
            b=ROOT/'results/ibex_repair'/core/'native45'
            if not (b/'archive.json').exists():continue
            try:
                archive=js(b/'archive.json')
                require(sha(ROOT/archive['path'])==archive['sha256'],'archive mismatch')
                active_route(b)
                before_after(core,work,vm)
                print(core,'complete',flush=True)
            except Exception as e:
                import traceback
                traceback.print_exc()
                errors[core]=str(e)
            cores.remove(core)
        if cores:time.sleep(90)
    require(not errors,str(errors))

if __name__=='__main__':main()
