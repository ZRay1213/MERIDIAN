"""Drive-strength ECO from post-route violations. Regenerate GRT; replay old SPEF strictly as a proxy."""
from cap_feedback import cells,library,run,sha,P,re,json,shutil,sys,sp
from collections import Counter
def limits(file,kind='capacitance'):
    report=file.read_text()
    blocks=re.split(r'(?m)^max (\w+)\s*$',report)
    assert not blocks[0].strip() and len(blocks)%2==1
    assert set(blocks[1::2])<={'slew','capacitance'}
    s='\n'.join(chunk for name,chunk in zip(blocks[1::2],blocks[2::2])if name==kind)
    rows=re.findall(r'(?m)^(\w+)/(\w+)\s+(\S+)\s+(\S+)\s+(-\S+)\s+\(VIOLATED\)',s)
    assert len(rows)==s.count('VIOLATED')
    return {inst+'/'+pin:{'limit':float(lim),'cap'if kind=='capacitance'else'slew':float(v),'slack':float(slack)}for inst,pin,lim,v,slack in rows}
def analyze(base):
    before=base/'olgrt/result';after=base/'olresume/result'
    original,io=cells(before/'grt.v')
    routed,p=cells(after/'final.v')
    assert p==io and all(routed[n]==original[n] for n in original)
    assert all(routed[n][0].startswith('FILLCELL_')for n in set(routed)-set(original))
    pred=limits(before/'olgrt.limits.rpt')
    gold=limits(after/'post.limits.rpt')
    slew=limits(after/'post.limits.rpt','slew')
    old=set(pred);new=set(gold);hit=len(old&new)
    swaps=set()
    for folder in base.glob('capfix*'):
        file=folder/'result/repair.json'
        if file.is_file():swaps.update(json.loads(file.read_bytes())['changes'])
    return dict(**(dict(slew_ns=slew)if slew else {}),key=base.name,signal_instances=len(original),added_fillers=len(routed)-len(original),
      pre=len(old),post=len(new),tp=hit,missed=len(new-old),disappeared=len(old-new),pre_feedback_overlap=sum(n.split('/')[0] in swaps for n in new),
      classes=dict(Counter(original[n.split('/')[0]][0]for n in sorted(new))),
      by_pin={n:dict(estimated=pred.get(n),extracted=gold.get(n)) for n in sorted(new|old)})
def lane(n):return 'post_eco'+str(n)
def prepare(base,step):
    src=base/('olgrt' if step==1 else lane(step-1))
    p=src/'result';d=base/lane(step);i=d/'input'
    original,ports=cells(p/'grt.v');after=base/'olresume/result'
    path=after/'post.limits.rpt' if step==1 else p/'proxy.limits.rpt'
    failed=limits(path)|limits(path,'slew')
    if not failed and step>1:
        # Exploratory continuation when only the rerouted GRT estimate fails.
        grt=p/'olgrt.limits.rpt'
        failed=limits(grt)|limits(grt,'slew')
    if not failed:raise ValueError('No eligible violation')
    lib=library(src/'input/cells.lib')
    change={}
    for inst_pin in failed:
        inst,pin=inst_pin.split('/')
        kind,pins=original[inst]
        if pin not in dict(pins) or not re.fullmatch(r'[A-Z0-9]+_X[12]',kind):raise ValueError(kind)
        new=kind[:-1]+str(2*int(kind[-1]))
        if not(lib[kind] and lib[kind]==lib.get(new) and lib[kind][pin][0]=='output' and lib[kind][pin][1]):raise ValueError(kind)
        change[inst]=[kind,new]
    assert sha(p/'grt.odb')==json.loads((src/'outputs.json').read_bytes())['grt.odb']
    assert sha(after/'final.spef')==json.loads((after.parent/'outputs.json').read_bytes())['final.spef']
    i.mkdir(parents=True)
    for n in ['cells.lib','rc.tcl','clock.sdc']:shutil.copyfile(src/'input'/n,i/n)
    shutil.copyfile(p/'grt.odb',i/'grt.odb')
    shutil.copyfile(after/'final.spef',i/'original.spef')
    t=(base/'olgrt/input/run.tcl').read_text(encoding='utf8').split('set num_threads')[0]
    t+="""
start SELECTIVE
define_corners tt
read_liberty -corner tt /work/cells.lib
read_db /work/grt.odb
read_sdc /work/clock.sdc
source /work/rc.tcl
set_wire_rc -signal -layer metal3
set_wire_rc -clock -layer metal5
set_propagated_clock [all_clocks]
set db [ord::get_db]
set block [ord::get_db_block]
proc strengthen {name old new} {
 global db block
 set i [$block findInst $name]
 if {[[$i getMaster] getName] ne $old} {error "unexpected cell $name"}
 set m [$db findMaster $new]
 if {![$i swapMaster $m]} {error "failed swap $name"}
 if {[[$i getMaster] getName] ne $new || [get_property [get_cells $name] ref_name] ne $new} {error "inconsistent STA $name"}
 puts "SWAP $name $old $new"
}
"""
    t+=''.join(f'strengthen {inst} {a} {b}\n'for inst,(a,b)in sorted(change.items()))
    t+="""
detailed_placement
check_placement
set_global_routing_layer_adjustment metal2-metal10 0.3
set_routing_layers -signal metal2-metal9 -clock metal3-metal7
global_route -guide_file ol.guide -congestion_iterations 30 -verbose
estimate_parasitics -global_routing
sta olgrt
write_db grt.odb
write_def grt.def
write_verilog grt.v
start FROZEN_RC_PROXY
read_spef /work/original.spef
report_parasitic_annotation -report_unannotated > proxy.annotation.rpt
sta proxy
start CHECKPOINT_READY
"""
    (i/'run.tcl').write_bytes(t.encode())
    (d/'sha256.json').write_text(json.dumps({f.name:sha(f)for f in i.iterdir()},indent=2))
    (d/'change.json').write_bytes(json.dumps(change,indent=2).encode())
    run(d)
def verify(base,step):
    d=base/lane(step);r=d/'result';p=base/('olgrt' if step==1 else lane(step-1))/'result'
    log=(r/'run.log').read_text()
    assert 'MERIDIAN CHECKPOINT_READY' in log and '[ERROR' not in log
    original,ports=cells(p/'grt.v');a,b=cells(r/'grt.v')
    assert b==ports and a.keys()==original.keys() and all(a[n][1]==original[n][1]for n in a)
    change={n:[v[0],a[n][0]]for n,v in original.items()if v[0]!=a[n][0]}
    assert change==json.loads((d/'change.json').read_bytes())
    sp.check_call(['node','activity.mjs',d.as_posix(),(base/'programs').as_posix(),'grt.v'])
    assert (r/'commits.json').read_bytes()==(base/'olresume/result/commits.json').read_bytes()
    split=log.split('MERIDIAN FROZEN_RC_PROXY')
    annotation=(r/'proxy.annotation.rpt').read_text().splitlines()
    orig=(base/'olresume/result/annotation.rpt').read_text().splitlines()
    replay_ok=sorted(annotation)==sorted(orig)
    def times(s):
        return [float(re.findall('worst slack '+m+r' (\S+)',s)[-1])for m in ('max','min')]
    q=dict(key=base.name,stage=lane(step),resized=len(change),area_um2=float(re.findall(r'Design area ([\d.]+) um',log)[-1]),
        grt_limits=(r/'olgrt.limits.rpt').read_text().count('VIOLATED'),grt_slack_ns=times(split[0]),frozen_limits=(r/'proxy.limits.rpt').read_text().count('VIOLATED'),
        frozen_slack_ns=times(split[1]),same_annotation=replay_ok,cases=32,compared=len(a),post_route_qualified=False)
    (r/'eco.json').write_bytes(json.dumps(q,indent=2).encode())
    (d/'outputs.json').write_text(json.dumps({f.name:sha(f)for f in r.iterdir()if f.is_file()},indent=2))
    print(q,flush=True)
    if not replay_ok:raise ValueError('Inspect proxy annotation')
    return q
def main(key):
    base=P('round2')/key
    data=analyze(base)
    (base/'correlation.json').write_bytes(json.dumps(data,indent=2).encode())
    print({k:v for k,v in data.items() if k!='by_pin'},flush=True)
    if not data['post']:return
    for step in range(1,6):
        d=base/lane(step)
        if not d.exists():prepare(base,step)
        f=d/'result/eco.json'
        q=json.loads(f.read_bytes()) if f.exists()else verify(base,step)
        if not q['same_annotation'] or not (q['frozen_limits']or q['grt_limits']) or min(q['frozen_slack_ns']+q['grt_slack_ns'])<0:break
if __name__=='__main__':main(sys.argv[1])
