from pathlib import Path as P
import re,sys,json,hashlib,csv,math
J=lambda f:json.loads(f.read_bytes())
sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
root=P('round2')
def tags(s,expr):return re.findall(expr,s,flags=re.M)
def one(s,expr,default=None):
    x=tags(s,expr)
    return x[-1] if x else default
def validate_base(key,lane,base):
    d=root/key/lane
    if lane.startswith(('ol','cap')) and lane!='olresume' and not lane.startswith('capfix'): assert sha(d/'input/cts.odb')==sha(base/'cts.odb')
    elif lane=='native':assert sha(d/'input/grt.odb')==sha(base/'grt.odb')
    elif lane=='olresume' or lane.startswith(('capfix','hybrid')):
        n=int(lane[6:]or '1') if lane.startswith(('capfix','hybrid')) else 1
        parent='olgrt' if n==1 else 'capfix' if n==2 else 'capfix'+str(n-1)
        if lane.startswith('hybrid'):parent=parent.replace('olgrt','cap20').replace('capfix','hybrid')
        assert sha(d/'input/grt.odb')==sha(root/key/parent/'result/grt.odb')
    elif lane=='place':assert sha(d/'input/top.v')==sha(root/key/'original/top.v')
    assert sha(d/'input/clock.sdc')==sha(root/key/'original/clock.sdc')
    return d
def grt(key,lane):
    d=validate_base(key,lane,root/key/'place/result')
    r=d/'result';log=(r/'run.log').read_text()
    assert 'MERIDIAN CHECKPOINT_READY' in log
    m=J(r/'activity.json')
    ref=J((root/key/'programs')/'flow/results/Abin/batch.json')
    a=J(r/'commits.json')
    assert [(row['index'],row['cycle'],row['value'])for row in a]==[(i,row['cycles'],row['gold'])for i,row in enumerate(ref)]
    assert len(a)==m['outputs']==32 and sum(x['cycle']for x in a)==m['cycles']
    stage='grt' if lane=='place' else 'olgrt'
    limits=(r/(stage+'.limits.rpt')).read_text()
    viol=tags(limits,r'^(\S+)\s+([\d.]+)\s+([\d.]+)\s+([-\d.]+)\s+\(VIOLATED\)')
    assert len(viol)==limits.count('VIOLATED') and (not viol or ('max capacitance' in limits and 'max slew' not in limits and 'max fanout' not in limits))
    c=one(log,r'^Total\s+\d+\s+\d+\s+\S+%\s+(\d+)\s*/\s*(\d+)\s*/\s*(\d+)\s*$')
    area=float(one(log,r'Design area ([\d.]+) um'))
    def n(p):
        v=one(log,p)
        return int(v)if v else None
    return dict(key=key,lane=lane,stage='GRT',cell_um2=area,setup_ps=round(1000*float(one(log,r'worst slack max (\S+)')),3),hold_ps=round(1000*float(one(log,r'worst slack min (\S+)')),3),limits=len(viol),worst_excess_fF=max([-float(x[3]) for x in viol] or [0]),worst_pin=viol[0][0]if viol else '',grt_um=n(r'Total wirelength: (\d+) um'),grt_nets=n(r'Routed nets: (\d+)'),overflow=int(c[-1])if c else None,resized=J(r/'repair.json')['resized'] if (r/'repair.json').exists() else None,detected=n(r'Found (\d+) capacitance violations'),buffers=n(r'Inserted (\d+) buffers in \d+ nets'),cases=m['outputs'],cycles=m['cycles'],net_sha256=sha(r/'grt.v'),commits_sha256=sha(r/'commits.json'))
def post_fields(d,m):
    result=d/'result'
    a=J(result/'activity.json')
    text=(result/'run.log').read_text()
    cycles=a['cycles']
    limits=(result/'post.limits.rpt').read_text()
    pins=tags(limits.partition('max capacitance')[2],r'^(\S+)\s+([\d.]+)\s+([\d.]+)\s+([-\d.]+)\s+\(VIOLATED\)')
    power=d.parent/'pin_power/result/pin_power.json'
    pin=J(power) if power.is_file()else {}
    return dict(max_cap=len(pins),max_slew=m['limits']-len(pins),pin_mW=pin.get('pin_mW'),pin_nJ=pin.get('pin_nJ'),direct_pins=pin.get('mapped'),
        unannotated_pins=pin.get('unannotated'),cycles=cycles,commits_sha256=sha(result/'commits.json'),
        worst_excess_fF=max([-float(row[3])for row in pins]or[0]),worst_pin=pins[0][0]if pins else '',
        tns_setup_ns=float(one(text,r'^tns max (\S+)')),tns_hold_ns=float(one(text,r'^tns min (\S+)')),
        extracted_nets=int(one(text,r'Extract (\d+) nets')),no_receiver=m['annotation']['no_receiver'],
        absent_output=m['annotation']['absent_output'],partial=m['annotation']['partial'])
def final(key,lane):
    d=validate_base(key,lane,root/key/'place/result')
    r=d/'result';log=(r/'run.log').read_text()
    m=J(d/'measured.json');f=J(d/'fresh/result/metrics.json')
    assert 'MERIDIAN DONE' in log and m['drt_steps'][-1]==m['drt']
    assert sha(d/'fresh/input/final.spef')==sha(r/'final.spef')
    assert sha(d/'fresh/input/final.odb')==sha(r/'final.odb')
    assert f['annotation']==[m['annotation']['raw'],m['annotation']['partial']]
    delta=max(abs(x)for x in f['delta_ps'].values())
    margin=int(lane[3:])if lane.startswith('olh')else 50 if lane=='ol' else None
    cases=m['gate_matches']
    if key=='ctrl':
        p=J(d/'proof/proof.json')
        assert p['source_sha256']==sha(r/'final.v')and p['reset']==p['induction']=='proved'and p['miswire']=='counterexample'
    elif key=='balanced':
        assert cases==65536 and 'PASS all' in (r/'pairs.log').read_text()
    else:
        assert m['gate_matches']==32 and J(r/'activity.json')['outputs']==32
        assert J(r/'commits.json')==J(root/key/'olgrt/result/commits.json')
    return dict(key=key,lane=lane,stage='SPEF',margin_ps=margin,hold_buffers=int(one(log,r'Inserted (\d+) hold buffers',0)),cell_um2=m['cell_um2'],length_um=m['length_um'],vias=m['vias'],setup_ps=round(1000*m['setup_ns'],3),hold_ps=round(1000*m['hold_ns'],3),delta_ps=delta,limits=m['limits'],drt_series=' > '.join(map(str,m['drt_steps'])),drt=m['drt'],drc=m['drc']['total'],lvs=m['lvs'],cdl=m['cdl_equal'],mos=m['mos'],antenna=m['antenna'],supply=m['supply'],spef_nets=m['spef'],not_annotated=m['annotation']['raw'],unexplained=m['annotation']['unresolved'],cases=cases,workload_mW=f.get('workload_mW'),workload_nJ=f.get('workload_nJ'),verified=bool(m['pass']and delta<=.5),net_sha256=sha(r/'final.v'),**(post_fields(d,m) if lane=='olresume' else {}))
def collect():
    data=[]
    for k in ['full','cost']:
        for lane in ['place','olgrt','cap20','capfix']+['capfix'+str(i)for i in range(2,10)]+['hybrid','hybrid2','hybrid3']:
            if (root/k/lane/'result/commits.json').exists():data.append(grt(k,lane))
    for k,lanes in [('ctrl',['native','ol']),('balanced',['native','olh0','olh40','olh45','ol','olh55','olh60']),('full',['olresume']),('cost',['olresume'])]:
        for lane in lanes:
            if (root/k/lane/'fresh/result/metrics.json').exists():data.append(final(k,lane))
    (root/'metrics.json').write_text(json.dumps(data,indent=2))
    with open(root/'metrics.csv','w',newline='',encoding='utf-8-sig')as fp:
        cw=csv.DictWriter(fp,fieldnames=list(dict.fromkeys(tag for row in data for tag in row)))
        cw.writeheader();cw.writerows(data)
    for r in data:print(*[r.get(n,'-')for n in ['key','lane','cell_um2','length_um','setup_ps','hold_ps','limits','verified']])
if __name__=='__main__':collect()
