"""Compare only electrical + physical passes against one matched archive each."""
import csv,sys,re,gzip,shutil,argparse
from pathlib import Path
from compare45 import ROOT,CORES,read,js,save,sha,require
from agentic45 import source
from agentic_results45 import def_area,check_connections,independent,capture,archive_file
from feedback_cost45 import clocks,physical

V5=ROOT/'results/agentic45'
OUT=ROOT/'results/openroad_local45'
def cells(path):
    raw=gzip.open(path,'rt').read()if path.suffix=='.gz' else read(path)
    return {i:k for k,i in re.findall(r'(?m)^\s*(\w+)\s+(\S+)\s*\([^;]*\)\s*;',raw) if k!='module'and not k.startswith(('TAPCELL','FILLCELL'))}
def delta(pre,post):
    a,b=cells(pre),cells(post)
    changed=[i for i in a.keys()&b.keys()if a[i]!=b[i]]
    return dict(inserted=len(b.keys()-a.keys()),removed=len(a.keys()-b.keys()),resized=len(changed),
                cell_family_changes=sum(a[i].split('_X')[0]!=b[i].split('_X')[0]for i in changed))

def match(c,p):
    baseline=source(c,1)
    root=baseline/'native45'
    ref=root/js(root/'checks.json')['directory']
    best='trim' if c=='ibex' else 'leaneco'
    comp=V5/c/'bank1'/best
    a=p/'audit';d=a/'result'
    area,masters=def_area(p/'final.def',root/'input/macro.mod.lef')
    check_connections(p,masters)
    filled,_=def_area(d/'final.def',root/'input/macro.mod.lef')
    require(filled==area,'fill altered area')
    q=independent(p,a)
    require(q and abs(q['area_um2']-area['with_taps_um2'])<1,'area mismatch')
    for key in ['clock.sdc','cells.lib','tech.lef','rcx_patterns.rules','rc.tcl','macro.mod.lef']:
        require(sha(a/'input'/key)==sha(root/'input'/key)==js(comp/'audit/inputs.json')[key],key)
    for folder in [p,comp]:
        eq=js(folder/'cec/result.json')
        require(eq['source']==sha(root/'input/top.v') and eq['proved'],'CEC')
        require('OpenROAD e1af4a192d' in read(folder/('audit/result/run.log'if folder==p else 'audit/run.log')),'audit build')
    require(js(p/'cec/result.json')['mapped']==sha(p/'final.v'),'post netlist changed')
    require(js(p/'commits.json')==js(comp/'commits.json') and len(js(p/'commits.json'))==55,'commit trace')
    require(js(p/'activity.json')['cycles']==js(comp/'activity.json')['cycles'],'cycles')
    g=js(d/'gds-audit.json')
    require(g['drc_gds']==g['gds']==sha(d/'final.gds') and g['def_sha']==sha(d/'final.def') and
            g['cdl']==sha(d/'final.cdl') and g['drc']==js(d/'final.drc.json'),'layout evidence')
    lvs=js(d/'lvs.json')
    matrix=js(V5/'comparison.json')
    def get(flow):return next(r for r in matrix if r['core']==c and r['banks']==1 and r['flow']==flow)
    compdata=get(best)
    ours=dict(core=c,banks=1,flow='OpenROAD+Meridian',**area,independent=q,filled_drc=g['drc'],
              lvs=lvs['passed'],cycles=js(p/'activity.json')['cycles'])
    rows=[]
    for name,raw,post,pre_v,post_v in [
        ('OpenROAD',get('OpenROAD'),ours,ref/'final.v',p/'final.v'),
        ('Agentic-EDA v5',get('pnr'),compdata,comp.parent/'pnr/final.v.gz',comp/'final.v.gz')]:
        before=raw['independent']
        v=post['independent']
        require(not any(v[k] for k in ['capacitance','slew','fanout','setup_tns_ns','hold_tns_ns'])
                and v['setup_ns']>=0 and v['hold_ns']>=0 and post['filled_drc']['total']==0 and post['lvs'],'not clean '+name)
        b=raw['with_taps_um2'];t=post['with_taps_um2']
        rows.append(dict(core=c,backend=name,variant=p.name if name=='OpenROAD' else best,cycles=post['cycles'],
           area_um2=t,active_um2=post['active_um2'],tap_um2=post['tap_um2'],area_added_um2=round(t-b,3),
           area_added_pct=round(100*(t/b-1),4),power_mW=v['total_mW'],power_added_mW=round(v['total_mW']-before['total_mW'],6),
           energy_nJ=round(v['energy_nJ'],4),setup_ns=v['setup_ns'],hold_ns=v['hold_ns'],
           initial_cap=before['capacitance'],initial_slew=before['slew'],initial_drc=raw['filled_drc']['total'],
           final_cap=v['capacitance'],final_slew=v['slew'],final_fanout=v['fanout'],final_drc=post['filled_drc']['total'],
           lvs=post['lvs'],**delta(pre_v,post_v)))
    return rows

def archive(c,p,out):
    d=out/c/p.name
    baseline=source(c,1)/'native45'
    raw=baseline/js(baseline/'checks.json')['directory']
    (out/c/'original').mkdir(exist_ok=True,parents=True)
    for f in ['final.def','final.v']:
        archive_file(raw/f,out/c/'original'/(f+'.gz'))
    capture(p,d,'activity.json commits.json edits.json reused.json final-summary.json stage-times.json cec/result.json cec/cec.log cec/reference.ys cec/mapped.ys audit/inputs.json audit/input/run.tcl audit/mapped.json')
    a=p/'audit';r=a/'result';dest=d/'audit/result'
    capture(r,dest,'activity.rpt annotation.json annotation.rpt check_setup.rpt final.drc.json final.geometry.json gds-audit.json lvs.json max.rpt min.rpt pinpoint.rpt run.log workload.rpt merge.log lvs.log drc.log')
    names='final.def final.v audit/result/final.def audit/result/final.gds audit/result/final.cdl audit/result/final.lyrdb audit/result/final.spef audit/input/post.saif'
    hashes={}
    for n in names.split():
        f=p/n;hashes[n]=sha(f)
        archive_file(f,d/(n+'.gz'))
    save(d/'archive.json',hashes)
    for stage in p.parent.iterdir():
        if not stage.is_dir() or not (stage/'audit/result/run.log').exists() or stage==p:continue
        capture(stage,out/c/stage.name,'edits.json cec/result.json activity.json stage-times.json audit/inputs.json audit/result/run.log audit/result/annotation.json audit/result/annotation.rpt audit/result/pinpoint.rpt audit/result/workload.rpt audit/result/lvs.json audit/result/final.drc.json')
        capture(stage,out/c/stage.name,'post.json audit/result/final.lyrdb audit/result/lvs.log audit/result/drc.log audit/result/gds-audit.json')
    for stage in ['r4','taps','bridge']:
        if not (p.parent/stage/'edits.json').exists():continue
        capture(p.parent/stage,out/c/stage,'edits.json')
    for work in p.parent.iterdir():
        if work==p or not (out/c/work.name/'edits.json').exists():continue
        for name in ['final.def','final.v']:
            archive_file(work/name,out/c/work.name/(name+'.gz'))

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--work',type=Path,required=True)
    parser.add_argument('--out',type=Path,default=OUT)
    parser.add_argument('--archive',action='store_true')
    for core in CORES:parser.add_argument('--'+core,required=True)
    args=parser.parse_args()
    rows=[]
    for c in CORES:
        p=args.work.resolve()/c/getattr(args,c)
        rows+=match(c,p)
        print(rows[-2:],flush=True)
        save(p/'final-summary.json',dict(stages=clocks(p/'audit/console.log')|physical(p/'audit/result'),result=rows[-2]))
        if args.archive:archive(c,p,args.out)
    save(args.out/'matched.json',rows)
    with (args.out/'matched.csv').open('w',encoding='utf-8-sig',newline='')as f:
        w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
