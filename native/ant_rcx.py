from pathlib import Path as P
import json,hashlib,sys,shutil,re
from vm import run
def digest(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def params(k):
    lane=P('round2')/k/'antenna'
    merged=lane/'result';d=lane/'reextract';i=d/'input'
    place=lane.parent/'place/input'
    i.mkdir(parents=True)
    for name in ('tech.lef','macro.mod.lef','cells.lib','clock.sdc','rcx_patterns.rules','nangate.cdl','rc.tcl'):
        shutil.copyfile(place/name,i/name)
    assert digest(merged/'final.def')==json.loads((merged/'edits.json').read_bytes())['written']
    shutil.copyfile(merged/'final.def',i/'final.def')
    src=(place/'run.tcl').read_text().split('start LOAD')[0]
    t=src+"""
start LOAD
read_lef /work/tech.lef
read_lef /work/macro.mod.lef
read_liberty /work/cells.lib
read_def /work/final.def
read_sdc /work/clock.sdc
source /work/rc.tcl
set_propagated_clock [all_clocks]
check_placement
write_cdl -masters {/work/nangate.cdl} final.cdl
check_antennas -report_file antennas.rpt
check_power_grid -net VDD
check_power_grid -net VSS
start RCX
define_process_corner -ext_model_index 0 X
extract_parasitics -ext_model_file /work/rcx_patterns.rules
write_spef final.spef
start STA
read_spef final.spef
report_parasitic_annotation -report_unannotated > annotation.rpt
sta post
write_db final.odb
start DONE
"""
    (i/'run.tcl').write_bytes(t.encode())
    (d/'input.json').write_text(json.dumps({f.name:digest(f)for f in i.iterdir()},indent=2))
    run(d)
def read(f):
    terms={}
    for line in f.read_text().replace('\n+',' ').replace('\\','').splitlines():
        if line.startswith('X'):
            inst,*pins=line.split()
            assert inst not in terms
            terms[inst]=pins
    return terms
def verify(k):
    lane=P('round2')/k/'antenna'
    d=lane/'reextract/result';log=(d/'run.log').read_text()
    assert 'MERIDIAN DONE' in log and '[ERROR' not in log
    orig=read(lane/'result/final.cdl');obs=read(d/'final.cdl')
    def ports(path):
        netlist=path.read_text().replace('\n+',' ').replace('\\','')
        return sorted(re.search(r'(?m)^\.SUBCKT meridian_soc (.+)$',netlist)[1].split())
    port_names=ports(lane/'result/final.cdl')
    assert ports(d/'final.cdl')==port_names and len(set(port_names))==len(port_names)
    # DEF re-import can renumber floating outputs. Require a private, single-use
    # dummy on both sides at exactly the same instance and pin position.
    def isolated(terms):
        from collections import Counter
        n=Counter(x for v in terms.values()for x in v if re.fullmatch(r'_unconnected_\d+',x))
        assert n and max(n.values())==1 and not set(n).intersection(port_names)
        return set(n)
    a,b=isolated(orig),isolated(obs)
    assert len(a)==len(b)==json.loads((lane.parent/'olresume/result/annotation.json').read_bytes())['absent_output']
    def compare(x,y):
        return sorted(n for n in x.keys()|y.keys() if n not in x or n not in y or len(x[n])!=len(y[n]) or
                      any(u!=v and not (u in a and v in b)for u,v in zip(x[n],y[n])))
    raw=sum(orig.get(n)!=obs.get(n) for n in orig.keys()|obs.keys())
    mismatch=compare(orig,obs)
    # Negative control: replace a private node by a shared supply.
    probe=next(n for n in obs if set(obs[n])&b)
    copy=dict(obs)
    copy[probe]=['VSS' if x in b else x for x in obs[probe]]
    assert compare(orig,copy)==[probe]
    print('CDL',len(orig),len(obs),len(mismatch),flush=True)
    record=dict(key=k,setup_ns=float(re.findall(r'worst slack max (\S+)',log)[-1]),hold_ns=float(re.findall(r'worst slack min (\S+)',log)[-1]),
                electrical=(d/'post.limits.rpt').read_text().count('VIOLATED'),spef_nets=(d/'final.spef').read_text().count('\n*D_NET '),
                supply=all(f'All shapes on net {name} are connected.' in log for name in ['VDD','VSS']),
                annotation_same=sorted((d/'annotation.rpt').read_text().splitlines())==sorted((lane.parent/'olresume/result/annotation.rpt').read_text().splitlines()),
                instances=len(orig),cdl_differences=len(mismatch),ports=len(port_names),private_nodes=len(a),raw_differences=raw,negative_control=probe)
    print(record,flush=True)
    (d/'assessment.json').write_bytes(json.dumps(record,indent=2).encode())
    assert not mismatch and record['supply'] and record['annotation_same']
if __name__=='__main__':
    k=sys.argv[1]
    if not (P('round2')/k/'antenna/reextract').exists():params(k)
    verify(k)
