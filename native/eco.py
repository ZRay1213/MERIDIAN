"""Backend ECO only after positive LEF vs GDS evidence. No design-rule filtering."""
from launch import *
from kdb import db,re
def inspect():
    l=db.Layout();l.read('../phys/pd/NangateOpenCellLibrary.gds')
    r={}
    for n,w in re.findall(r'(?ms)^MACRO (\w+).*?SIZE ([\d.]+) BY',P('macro.mod.lef').read_text()):
        if not l.cell(n):continue
        r[n]=[float(w),round(l.cell(n).dbbox(l.layer(235,0)).width(),5)]
    P('geometry-audit.json').write_text(json.dumps(r,indent=2))
    return [n for n,(u,v) in r.items()if abs(u-v)>.0001]
def eco(k):
    bad=inspect()
    assert bad==['FILLCELL_X2'],bad
    src=P(k);d=P(k+'-eco');inp=d/'input'
    inp.mkdir(exist_ok=True,parents=True)
    for fn in ('cells.lib','rc.tcl','clock.sdc','nangate.cdl','rcx_patterns.rules'):
        shutil.copyfile(src/'input'/fn,inp/fn)
    shutil.copyfile(src/'result/drt.odb',inp/'drt.odb')
    flow=(src/'input/run.tcl').read_text()
    t=flow[:flow.index('start LOAD')]+"""
read_liberty /work/cells.lib
read_db /work/drt.odb
read_sdc /work/clock.sdc
source /work/rc.tcl
set_propagated_clock [all_clocks]
add_global_connection -net VDD -inst_pattern {.*} -pin_pattern {^VDD$} -power
add_global_connection -net VSS -inst_pattern {.*} -pin_pattern {^VSS$} -ground
global_connect
"""
    t+=flow[flow.index('start FILL'):].replace(' FILLCELL_X2 ',' ')
    (inp/'run.tcl').write_text(t)
    old=src/'result'
    def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
    evidence=dict(parent=k,bad=bad,raw_sha256=sha(old/'drt.odb'),raw_drc=json.loads((old/'final.drc.json').read_text()))
    (d/'trigger.json').write_text(json.dumps(evidence,indent=2))
    run(d)
    b=d/'result';assert (b/'final.def').exists()
    for field in ['NETS','SPECIALNETS']:
        def section(p):return (p/'final.def').read_text().split('\n'+field+' ')[1].split('\nEND '+field)[0]
        evidence[field]=section(old)==section(b)
    (d/'lineage.json').write_text(json.dumps(evidence,indent=2))
    print(evidence)
    assert evidence['NETS'] and evidence['SPECIALNETS']
    shutil.copyfile(old/'route.drc',b/'route.drc')
    shutil.copyfile(old/'run.log',b/'parent.log')
if __name__=='__main__':eco(sys.argv[1])
