"""One selective, same-function strength change per reported output, followed by a new route."""
from pathlib import Path as P
from vm import run
import hashlib,sys,json,shutil,re,subprocess as sp
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def cells(f):
    text=f.read_text()
    gates={}
    for master,inst,body in re.findall(r'(?m)^\s*(\w+)\s+(\S+)\s*\(([^;]*)\)\s*;',text):
        if master=='module':continue
        assert inst not in gates
        gates[inst]=(master,sorted(re.findall(r'\.(\w+)\s*\(([^()]*)\)',body)))
    return gates,sorted(re.findall(r'(?m)^\s*assign\s+(.+?);',text))
def library(f):
    result={}
    for blk in f.read_text().split('\n  cell (')[1:]:
        name=blk.split(')')[0]
        pins={}
        for piece in re.split(r'\n\s*pin \(',blk)[1:]:
            pin=piece.split(')')[0]
            direction=re.search(r'\bdirection\s*:\s*(\w+)',piece)[1]
            fun=re.search(r'\bfunction\s*:\s*"([^"]+)"',piece)
            pins[pin]=(direction,fun[1] if fun else None)
        result[name]=pins
    return result
def lane(i,seed='olgrt'):
    if seed not in ('olgrt','cap20'):raise ValueError(seed)
    return seed if i==0 else ('capfix'if seed=='olgrt'else 'hybrid')+(str(i)if i>1 else '')
def repair(key,step=1,seed='olgrt'):
    base=P('round2')/key
    src=base/lane(step-1,seed);p=src/'result'
    d=base/lane(step,seed);i=d/'input';r=d/'result'
    original,ports=cells(p/'grt.v')
    s=(p/'olgrt.limits.rpt').read_text()
    assert 'max capacitance' in s and 'max slew' not in s and 'max fanout' not in s
    targets=re.findall(r'(?m)^(\w+)/(\w+)\s+\S+\s+\S+\s+-\S+\s+\(VIOLATED\)',s)
    assert len(targets)==s.count('VIOLATED')>0
    lib=library(src/'input/cells.lib')
    change={}
    for inst,pin in targets:
        kind,pins=original[inst]
        if pin not in dict(pins) or not re.fullmatch(r'[A-Z0-9]+_X[12]',kind):
            raise ValueError('no verified replacement for '+kind+'/'+pin)
        new=kind[:-1]+str(2*int(kind[-1]))
        if not(lib[kind] and lib[kind]==lib.get(new) and lib[kind][pin][0]=='output' and lib[kind][pin][1]):
            raise ValueError('no matching output logic '+kind)
        change[inst]=[kind,new]
    i.mkdir(parents=True)
    for n in ['cells.lib','clock.sdc','rc.tcl']:shutil.copyfile(src/'input'/n,i/n)
    assert sha(p/'grt.odb')==json.loads((src/'outputs.json').read_bytes())['grt.odb']
    shutil.copyfile(p/'grt.odb',i/'grt.odb')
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
    t+=''.join(f'strengthen {inst} {a} {b}\n' for inst,(a,b)in sorted(change.items()))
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
start CHECKPOINT_READY
"""
    (i/'run.tcl').write_bytes(t.encode())
    (d/'sha256.json').write_text(json.dumps({f.name:sha(f)for f in i.iterdir()},indent=2))
    run(d)
    assert 'MERIDIAN CHECKPOINT_READY' in (r/'run.log').read_text()
    a,b=cells(r/'grt.v')
    assert b==ports and a.keys()==original.keys()
    assert all(a[n][1]==original[n][1] for n in a)
    changes={n:[v[0],a[n][0]]for n,v in original.items() if v[0]!=a[n][0]}
    assert changes==change
    rec=dict(checks='All cell pins and port assignments identical',instances=len(a),resized=len(changes),changes=changes)
    (r/'repair.json').write_text(json.dumps(rec,indent=2))
    (d/'outputs.json').write_text(json.dumps({f.name:sha(f)for f in r.iterdir()if f.is_file()},indent=2))
    sp.check_call(['node','activity.mjs',d.as_posix(),(base/'programs').as_posix(),'grt.v'])
    assert (r/'commits.json').read_bytes()==(p/'commits.json').read_bytes()
    print(key,'resized',len(change),'remaining',(r/'olgrt.limits.rpt').read_text().count('VIOLATED'),flush=True)
def loop(key,budget=6,seed='olgrt'):
    base=P('round2')/key
    best=None
    for step in range(budget+1):
        case=base/lane(step,seed)
        if not case.exists():repair(key,step,seed)
        res=case/'result'
        if not (res/'commits.json').exists():raise ValueError('missing functional evidence '+str(case))
        assert (res/'commits.json').read_bytes()==(base/'olgrt/result/commits.json').read_bytes()
        count=(res/'olgrt.limits.rpt').read_text().count('VIOLATED')
        log=(res/'run.log').read_text()
        slacks=[float(re.findall('worst slack '+t+r' (\S+)',log)[-1])for t in ('max','min')]
        if min(slacks)<0:break
        area=float(re.findall(r'Design area ([\d.]+) um',log)[-1])
        curr=(count,area,step)
        if best is None or curr<best:best=curr
        print(key,step,count,area,flush=True)
        if not count:break
    print('BEST feasible timing',key,best,flush=True)
if __name__=='__main__':
    for k in sys.argv[1:]:
        if k in ('--hybrid','--extend'):continue
        if '--hybrid' in sys.argv:loop(k,budget=3,seed='cap20')
        elif '--extend' in sys.argv:loop(k,budget=9)
        else:loop(k)
