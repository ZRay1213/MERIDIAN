"""Validate original raw files and export a compact ledger, prior to any scoring."""
from joint import *
from fingerprint import fingerprint
from evaluate import power
from layout.validate import verify
from bench import stimulus
import zipfile
def extract(d):
    r=read(d/'metrics.json');v=read(d/'validated.json')
    f=read(d/'frequency.json')
    for file,key in [('dut.sv','rtl_sha'),('final.v','net_sha'),('final.spef','spef_sha'),('clock.sdc','sdc_sha'),('route.tcl','route_sha')]:
        assert sha(d/file)==r[key],(d,key)
    assert v['layout']==verify(d) and v['layout']['connectivity'] and not v['layout']['drc']
    assert v['wire']['def_sha256']==sha(d/'final.def') and v['proof']['sha256']==r['rtl_sha']
    assert v['wire']['resolved']==v['wire']['connected_nets']
    src=(d/'final.def').read_text()
    assert hashlib.sha256(re.search(r'\nPINS .*?END PINS',src,re.S)[0].encode()).hexdigest()==r['pin_sha']
    for prefix in ['','test_']:
        assert r[prefix+'power']==power(d/(prefix+'power.rpt'))[3]
        assert r[prefix+'energy']==round(r[prefix+'power']*5*r['cycles']/r['outputs'],7)
        assert re.search(r'unannotated\s+0\b',(d/(prefix+'activity.rpt')).read_text())
    assert r['max_mhz']+1==r['fail_mhz']
    assert f[str(r['max_mhz'])][0]>=0>f[str(r['fail_mhz'])][0]
    assert abs(r['area']-sum(c['area']*c['count']for c in read(d/'usage.rpt')['cell_usage_info']))<.002
    assert r['checks']['electrical']==(not (d/'limits.rpt').read_text().strip())
    assert r['feasible']==all(r['checks'].values())
    assert 'PASS ticks=' in (d/'rtl.log').read_text()
    for key,expected in read(d.parent/'standard/vectors.json').items():
        assert f"PASS ticks={expected['ticks']} valid={expected['valid']} " in (d/(key+'.log')).read_text()
    m=v['metrics'];assert all(r[k]==m[k] for k in filtered(r))
    z=read(d/'proposal.json') if (d/'proposal.json').is_file() else None
    return dict(metrics=r,proposal=z,physical=physical_settings(z['genes'] if z else None),
        proof=v['proof'],layout=v['layout'],wire={k:t for k,t in v['wire'].items() if k!='top_gaps'},
        fingerprint=fingerprint(d/'mapped.v'),frequency=f,gds_sha=sha(d/'final.gds'),
        limits=(d/'limits.rpt').read_text().strip(),mapped_sha=sha(d/'mapped.v'))
def cases():
    return sorted(f.stem for f in (BASE/'heldout').glob('[fm][1-4].json'))
def collect(d,out):
    q=read(d/'task.json');assert q==read(BASE/'heldout'/(d.name+'.json'))
    for k,items in stimulus(q,P['seed']).items():
        assert (d/'standard'/(k+'.txt')).read_text()==''.join('%d %d %d %d %d\n'%x for x in items)
    meta={}
    for t in (['guided','frozen','cross']+['rand'+str(s)for s in P['random_seeds']]):
        meta[t]=read(d/(t+'.json'))
    rows={}
    for k in old_names(q)+[r['name']for a,tr in meta.items() for r in tr if r['name']!='baseline']:
        root=d/k
        if (root/'failure.txt').is_file():
            rows[k]=dict(metrics={'feasible':False,'checks':{'attempt':False}},failure=(root/'failure.txt').read_text().splitlines()[-1],proposal=read(root/'proposal.json'))
        else:rows[k]=extract(root)
    out.mkdir(exist_ok=True,parents=True)
    save(out/(d.name+'.json'),dict(traces=meta,rows=rows))
    print('audited',d.name,len(rows),flush=True)
def main():
    if not __debug__:raise RuntimeError('enable assertions')
    root,out=map(Path,sys.argv[1:3])
    for case in cases():collect(root/case,out)
if __name__=='__main__':main()
