"""KLayout triage of unfilled local repairs. Never issues a qualification."""
import argparse,os,shutil,subprocess as sp,sys,time
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(HERE.parent))
from compare45 import js,require,save,sha
from lean_route45.run import ARCHIVE
from agentic_results45 import def_area,check_connections

def triage(job):
    from inc_local45 import nets,screen,db
    require(db is not None,'KLayout Python module required')
    t=time.perf_counter()
    parent=job.parent/'leaneco'
    require(js(job/'edits.json')['parent']==sha(parent/'final.def'),'stale parent')
    require(js(job/'completed.json')['def_sha']==sha(job/'final.def'),'layout changed')
    cec=js(ARCHIVE/'cec/result.json')
    require(cec['proved'] and cec['mapped']==sha(job/'final.v') and
            cec['source']==sha(job.parent/'gold.v'),'unproven logic')
    lef=ROOT/'results/ibex_compare/ibex/native45/input/macro.mod.lef'
    require(sha(lef)==js(ARCHIVE/'audit/inputs.json')['macro.mod.lef'],'macro library')
    _,masters=def_area(job/'final.def',lef)
    check_connections(job,masters)
    work=job/'triage'
    p=work/'unfilled'
    r=p/'audit/result'
    r.mkdir(parents=True)
    (p/'cec').mkdir()
    for f in ('final.v','final.def'):shutil.copyfile(job/f,p/f)
    shutil.copyfile(ARCHIVE/'cec/result.json',p/'cec/result.json')
    shutil.copyfile(job.parent/'gold.v',work/'gold.v')
    save(p/'audit/inputs.json',{'design.def':sha(p/'final.def'),'netlist':sha(p/'final.v')})
    base=nets((parent/'final.def').read_text())
    start=time.perf_counter()
    env=dict(os.environ)
    env['PYTHONPATH']=os.pathsep.join([str(ROOT/'phys'),str(ROOT/'native'),env.get('PYTHONPATH','')])
    with (p/'merge.log').open('wb') as log:
        sp.run([sys.executable,ROOT/'phys/stream.py',p,'final.def','--macro-lef',lef],
               check=True,stdout=log,stderr=sp.STDOUT,env=env,timeout=600)
    log=(p/'merge.log').read_text(errors='replace')
    require('No orphan cells' in log and 'dummy macro' not in log.lower(),'invalid GDS merge')
    (p/'final.gds').rename(r/'final.gds')
    end=time.perf_counter()
    result=screen(base,p)
    result.update(qualified=False,raw_def=True,stream_s=end-start,
                  elapsed_s=time.perf_counter()-t,base_sha=sha(parent/'final.def'))
    save(work/'decision.json',result)
    print(job.name,result['status'],result['elapsed_s'],flush=True)
    return result

if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('job',type=Path)
    result=triage(cli.parse_args().job.resolve())
    require(result['status']=='escalate','local geometry failed')
