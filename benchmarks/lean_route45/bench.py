"""Reproducible alternating controlled trials on one retained Ibex parent."""
import argparse, json, statistics, subprocess, sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from compare45 import js,require,save,sha

def check_trial(p):
    t=js(p/'run-timing.json')
    rel=js(p/'release/release.json')
    require(rel['status']=='reused' and rel['candidate_qualified'] and
            sha(p/'final.def')==t['def_sha']==rel['released_sha']==rel['candidate_sha'],'not matched')
    require(sha(p/'final.v')==js(p/'completed.json')['netlist'],'netlist changed')
    if (p/'lean-route.json').exists():
        selection=js(p/'lean-route.json')['selection']
        require(not selection['delta'].get('fallback'),'exclude fallback from speed results')
        require(selection['front']==t['front_sha'],'front mismatch')
    return t

def summarize(parent,pairs):
    rows=[]
    common=None
    for base,delta in pairs:
        trial={}
        for key,tag in [('base',base),('delta',delta)]:
            p=parent/tag
            timing=check_trial(p)
            rel=js(p/'release/release.json')
            identity=[timing['front_sha'],timing['def_sha'],rel['bundle'],
                      sha(p/'final.v'),sha(p/'edits.json'),sha(p/'screen.json')]
            if common is None:common=identity
            require(common==identity,'different inputs, edits, outputs or screen')
            trial[key]=dict(tag=tag,eco=timing['stages']['eco'],wall=timing['wall_s'])
        selection=js(parent/delta/'lean-route.json')['selection']
        require(selection['delta'].get('seed'),'not a seeded run')
        rows.append(trial)
    result=dict(raw=rows,identity=common)
    for key in ('eco','wall'):
        a,b=[statistics.median(r[k][key] for r in rows) for k in ('base','delta')]
        result[key]=dict(base_s=a,delta_s=b,speedup=a/b,saved_pct=100*(1-b/a))
    return result

def main(a):
    dest=a.work.resolve()/'ibex/bank1'
    require(a.pairs>0 and a.tag not in ('','.','..') and Path(a.tag).name==a.tag,'invalid benchmark')
    result=dest/(a.tag+'-compare.json')
    require(not result.exists(),'use a new tag')
    prefix=[sys.executable,HERE/'run.py','--work',a.work,'--solver',a.solver,
            '--qualified-bundle',a.qualified_bundle,'--bundle-sha',a.bundle_sha]
    opts=['--pair-router',a.pair_router,'--seed',a.seed,'--seed-sha',a.seed_sha]
    front=dest/(a.tag+'-front')
    subprocess.run([sys.executable,HERE/'front.py',front]+(['--reuse-mapping'] if a.reuse_mapping else []),check=True)
    pairs=[]
    for i in range(a.pairs):
        tags=[a.tag+'-'+k+str(i) for k in ('base','delta')]
        for j in (range(2) if i%2==0 else (1,0)):
            subprocess.run(prefix+['--tag',tags[j],'--front',front]+(opts if j else []),check=True)
        pairs.append(tags)
    report=summarize(dest,pairs)
    report.update(front_s=js(front/'frontend.json')['seconds'],seed_s=js(a.seed/'build-time.json')['seconds'])
    save(result,report)
    print(json.dumps(report,indent=2))

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('work','solver','pair-router','seed','qualified-bundle'):
        parser.add_argument('--'+name,type=Path,required=True)
    for name in ('tag','seed-sha','bundle-sha'):
        parser.add_argument('--'+name,required=True)
    parser.add_argument('--reuse-mapping',action='store_true')
    parser.add_argument('--pairs',type=int,default=3)
    main(parser.parse_args())