"""Compare freshly generated Ibex fronts on matched ECO inputs, including all failed runs in the job directory."""
import argparse,json,statistics as st,subprocess as sp,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from compare45 import js,require,save,sha
from lean_route45.run import match_fronts

def measurement(root,tag):
    p=root/tag
    front=root/(tag+'-front')
    t=js(p/'run-timing.json')
    require(t['candidate_only'] and t['front_sha']==sha(front/'frontend.json') and
            t['def_sha']==sha(p/'final.def')==js(p/'completed.json')['def_sha'],'modified result')
    return dict(tag=tag,seconds=t['wall_s'],stages=t['stages'],def_sha=t['def_sha'],
                front=js(front/'frontend.json')['stages'])

def compare(root,pairs):
    rows=[]
    fixed=None
    for a,b in pairs:
        row={'baseline':measurement(root,a),'pipeline':measurement(root,b)}
        old=root/(a+'-front')
        fresh=root/(b+'-front')
        join=js(root/b/'join.json')
        require(join['fresh']==sha(fresh/'frontend.json') and
                join['inputs']==match_fronts(old,fresh,root),'inconsistent front')
        require(('synthesis' in row['baseline']['front'])==('synthesis' in row['pipeline']['front']),
                'different synthesis policy')
        outcome=js(root/b/'lean-route.json')
        sel=outcome['selection']
        require(sel['delta'].get('local_repair') and not sel['delta'].get('fallback') and
                sel['front']==join['reference'] and outcome['def_sha']==join['def_sha']==row['pipeline']['def_sha'],
                'reroute or provenance error')
        for tag in (a,b):
            p=root/tag
            identity={name:sha(p/name) for name in
                ('edits.json','moves.json','route.db','prefix','terms','layout','final.v')}
            if fixed is None:fixed=identity
            require(identity==fixed,'different ECO inputs')
        row['speedup']=row['baseline']['seconds']/row['pipeline']['seconds']
        rows.append(row)
    base,opt=(st.median(r[k]['seconds'] for r in rows) for k in ('baseline','pipeline'))
    return dict(scope='through candidate and connectivity, excludes physical audit and seed preparation',
                base_s=base,pipeline_s=opt,speedup=base/opt,saved_pct=100*(1-opt/base),raw=rows,inputs=fixed)

def main(a):
    root=a.work.resolve()/'ibex/bank1'
    require(a.tag not in ('','.','..') and Path(a.tag).name==a.tag and a.pairs>0,'fresh benchmark tag')
    prefix=[sys.executable,HERE/'run.py','--work',a.work,'--solver',a.solver,'--move-buffers',
            str(a.move_buffers),'--candidate-only']
    if a.reuse_mapping:prefix.append('--reuse-mapping')
    reference=a.pipeline_ref
    pairs=[]
    for i in range(a.pairs):
        pair=[a.tag+'-'+k+str(i) for k in ('base','pipeline')]
        for b in ([0,1] if i%2==0 else [1,0]):
            opts=[]
            if b:
                opts=['--pipeline-ref',reference,'--pair-router',a.pair_router,'--seed',a.seed,
                      '--seed-sha',a.seed_sha,'--local-repair']
            sp.run(prefix+['--tag',pair[b]]+opts,check=True)
            if not b and reference is None:reference=root/(pair[0]+'-front')
        pairs.append(pair)
    data=compare(root,pairs)
    data['seed_s']=js(a.seed/'build-time.json')['seconds']
    save(root/(a.tag+'-comparison.json'),data)
    print(json.dumps(data,indent=2))

if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    for key in ('work','solver','pair-router','seed','pipeline-ref'):
        cli.add_argument('--'+key,type=Path,required=key!='pipeline-ref')
    cli.add_argument('--seed-sha',required=True)
    cli.add_argument('--tag',required=True)
    cli.add_argument('--reuse-mapping',action='store_true')
    cli.add_argument('--move-buffers',type=int,choices=range(1,16),default=4)
    cli.add_argument('--pairs',type=int,default=3)
    main(cli.parse_args())
