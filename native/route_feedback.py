"""Run checks and separate feedback experiments after route_compare.py verify."""
from pathlib import Path
import subprocess,sys,json,argparse,re
def read(path):
    return json.loads(path.read_bytes())
def invoke(*args):
    subprocess.run([sys.executable,*args],check=True)
def main(k,inspect_only=False):
    base=Path('round2')/k
    post=base/'olresume'
    r=post/'result'
    m=read(r/'metrics.json')
    assert m==read(post/'measured.json') and m['lane']=='olresume'
    replay=read(post/'fresh/result/metrics.json')
    assert max(map(abs,replay['delta_ps'].values()))<=0.5
    gate=[(int(i),int(t),int(v,16))for i,t,v in re.findall(r'COMMIT (\d+) (\d+) (\w+)',(r/'gate.log').read_text())]
    assert len(gate)==32 and gate==[(a['index'],a['cycle'],a['value']&0xffffffff)for a in read(r/'commits.json')]
    assert read(r/'commits.json')==read(base/'olgrt/result/commits.json')
    if not inspect_only:
        invoke('alias_probe.py',k)
        invoke('pin_saif.py',k)
        invoke('post_eco.py',k)
    pin=read(base/'pin_power/result/pin_power.json')
    trial=[read(p)for p in sorted(base.glob('post_eco*/result/eco.json'))]
    assert all(not t['post_route_qualified'] for t in trial)
    out=dict(key=k,default_qualified=m['pass'],cases=len(gate),pin_mW=pin['pin_mW'],
             electrical=m['limits'],markers=m['drc']['total'],frozen_proxy=[t['frozen_limits']for t in trial])
    markers={n for n,v in m['drc']['errors'].items()if v}
    if markers and (markers=={'METAL4_ANTENNA'}or markers<={'METAL3_ANTENNA','METAL5_ANTENNA'}):
        lane=base/'antenna'
        d=lane/'result'
        if not inspect_only:
            invoke('antenna_eco.py'if 'METAL4_ANTENNA' in markers else'horizontal_eco.py',k)
            invoke('../phys/stream.py',str(d),'final.def','--drc')
            invoke('lvs.py',str(d))
            invoke('ant_rcx.py',k)
            invoke('bridge_metrics.py',k)
            invoke('rc_control.py',k)
        br=read(lane/'reextract/result/assessment.json')
        assert br['cdl_differences']==0 and br['supply'] and br['annotation_same']
        out.update(bridge_drc=read(d/'final.drc.json')['total'],bridge_lvs=read(d/'lvs.json')['passed'],
                   bridge_limits=br['electrical'],bridge_hold_ps=round(br['hold_ns']*1000,3),
                   changed_caps=read(lane/'control/result/control.json')['import_to_repair'])
    print(json.dumps(out,indent=2))
    return 0 if m['pass']else 2
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('key',choices=['full','cost'])
    parser.add_argument('--inspect-only',action='store_true')
    args=parser.parse_args()
    sys.exit(main(args.key,args.inspect_only))
