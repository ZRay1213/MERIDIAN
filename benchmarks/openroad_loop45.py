"""Consume measured OpenROAD feedback, reroute locally and requalify a frozen candidate."""
import argparse,time,sys,os
import re
from eco_tree45 import check_tree
from pathlib import Path
from openroad_local45 import Eco
from compare45 import CORES,sha,read,js,save,require
from agentic45 import source
from agentic_audit45 import prove,audit
from agentic_results45 import def_area,check_connections,independent
from agentic_gds45 import check
from eco_screen45 import tune_vias

def step(c,base,p,heal=False,test=False):
    start=time.perf_counter()
    reference=source(c,1)/'native45'
    if p.joinpath('edits.json').exists():
        info=js(p/'edits.json')
        require(info['source']==sha(base/'final.def') and info['parent_netlist']==sha(base/'final.v'),'changed base')
        require(not test and info['report']==sha(base/'audit/result/pinpoint.rpt'),'stale feedback')
        require(info['design']==sha(p/'final.def') and info['netlist']==sha(p/'final.v'),'candidate changed')
        return
    report=reference/'retry10/pin_power/result/pinpoint.rpt' if test else None
    if not test:
        require(js(base/'audit/inputs.json')['design.def']==sha(base/'final.def') and
                'MERIDIAN DONE' in read(base/'audit/result/run.log'),'incomplete parent')
    e=Eco(c,base,report=report)
    if heal:e.heal(p.parent/'taps')
    if test:e.bad={}
    for s,v in e.bad.items():
        i,pin=s.split('/')
        e.board.targets={}
        if 'isolate_'+i in e.cells and e.branch_buffer(i,pin,v['cap'],min_sinks=4):continue
        if not e.resize(i,pin,v['cap'],2):continue
        if 'boost_'+i in e.cells and e.branch_buffer(i,pin,v['cap'],min_sinks=2):continue
        if e.booster(i,pin,v['cap']):continue
        if e.branch_buffer(i,pin,v['cap']):continue
        e.taps(i,pin)
        if not e.resize(i,pin,v['cap'],3):continue
        if not e.alternate(i,pin,v['cap']):e.fail[s]='no access'
    tune_vias(e)
    e.normalize()
    for net,lines in e.routes.items():
        if lines and '( PIN ' not in e.nets[net]:
            try:check_tree(lines,len(re.findall(r'\( (\w+) (\w+) \)',e.nets[net])))
            except ValueError as err:raise ValueError(net+' '+str(err))from err
    e.write(p,time.perf_counter()-start)
    meta=js(p/'edits.json')
    save(p/'edits.json',dict(**meta,parent_netlist=sha(base/'final.v'),netlist=sha(p/'final.v'),design=sha(p/'final.def')))
    print('feedback',list(e.bad),'via adjustments',sum('via_after'in i for i in e.edits),e.fail,flush=True)

def validate(c,p,vm,physical):
    r=source(c,1)/'native45'
    timing=js(p/'stage-times.json') if (p/'stage-times.json').exists() else {}
    def run(stage,fn):
        t=time.perf_counter()
        try:return fn()
        finally:
            elapsed=round(time.perf_counter()-t,3)
            if stage not in timing:timing[stage]=elapsed
            else:timing.setdefault('subsequent',[]).append({stage:elapsed})
            save(p/'stage-times.json',timing)
    area,masters=def_area(p/'final.def',r/'input/macro.mod.lef')
    check_connections(p,masters)
    require(sha(p.parent/'gold.v')==sha(r/'input/top.v'),'source identity')
    if not (p/'cec/result.json').exists():run('cec',lambda:prove(c,p))
    result=js(p/'cec/result.json')
    require(result['mapped']==sha(p/'final.v') and result['proved'] and result['source']==sha(p.parent/'gold.v'),'CEC')
    run('audit',lambda:audit(c,p,'audit',vm,'ppa'))
    values=independent(p,p/'audit')
    require(values and abs(values['area_um2']-area['with_taps_um2'])<1,'area')
    save(p/'post.json',values)
    print(p,values,flush=True)
    clean=all(values[k]==0 for k in ('capacitance','slew','fanout','setup_tns_ns','hold_tns_ns')) and min(values['setup_ns'],values['hold_ns'])>=0
    if clean and physical:
        r=p/'audit/result'
        if not (r/'gds-audit.json').exists():run('physical',lambda:check(p))
        g=js(r/'gds-audit.json')
        require(g['gds']==g['drc_gds']==sha(r/'final.gds') and g['def_sha']==sha(r/'final.def'),'stale GDS')
        require(g['drc']['total']==0 and js(r/'lvs.json')['passed'],'failed geometry')
    return clean

if __name__=='__main__':
    a=argparse.ArgumentParser()
    a.add_argument('core',choices=CORES)
    a.add_argument('--work',type=Path,required=True)
    a.add_argument('--tag',required=True)
    a.add_argument('--from-tag')
    a.add_argument('--heal',action='store_true')
    a.add_argument('--test-geometry',action='store_true')
    a.add_argument('--vm',action='store_true')
    a.add_argument('--check-layout',action='store_true')
    a.add_argument('--prepare',action='store_true')
    args=a.parse_args()
    path=args.work.resolve()/args.core/args.tag
    if args.from_tag:step(args.core,path.parent/args.from_tag,path,args.heal,args.test_geometry)
    if not args.prepare and not args.test_geometry:
        require(validate(args.core,path,args.vm,args.check_layout),'electrical feedback pending')
