"""Replay a portable MERIDIAN Ibex evidence folder; no v5 binary required."""
import argparse,hashlib,json,os,shutil,subprocess as sp,sys,tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from lean_route45.cut import problem,verify

def replay(path):
    def read(name):
        return json.loads((path/name).read_bytes())
    def sha(file):
        return hashlib.sha256(file.read_bytes()).hexdigest()
    def check(ok):
        if not ok:raise ValueError('evidence mismatch')
    evidence=read('lean-route.json')
    selected=evidence['selection']
    check(selected['front']==evidence['front']==sha(path/'frontend.json'))
    check(selected['manifest']==sha(path/'candidates.json'))
    check(sha(path/'graph.json')==read('candidates.json')['files']['graph.json'])
    check(sha(path/'witness.txt')==selected['witness'])
    front=read('frontend.json')
    check(front['histories_sha']==sha(path/'histories.csv') and front['memory']==sha(path/'spec.json'))
    check(front['commits']==sha(path/'commits.json') and len(read('commits.json'))==55)
    check(read('spec.json')=={a:[0] for a in ['R','F','P','X','L','out']})
    doc=read('graph.json')
    d,e=problem(doc)
    cert=read('solution.json')
    check(verify(d,e,cert)-sum(d)==selected['delta_vs_full_dbu'])
    if all(cert['x']):
        check(selected['routes']==doc['hashes'][1])
    flow=iter(cert['flow'])
    support=[(i,j,f) for (i,j),f in zip(e,cert['flow'][sum(v!=0 for v in d):],strict=True) if f]
    with (path/'witness.txt').open() as f:
        check(f.readline().split()==[str(len(d)),str(len(support))])
        for (_,l,v,r,w),bit,diff in zip(doc['nodes'],cert['x'],d,strict=True):
            check(list(map(int,f.readline().split()))==[l+1000*v,r+1000*w,bit,next(flow) if diff else 0])
        for i,j,w in support:
            check(list(map(int,f.readline().split()))==[i,j,w])
        check(f.read()=='')
    extra=[]
    delta=selected.get('delta',{})
    if 'moves_sha' in delta:
        from lean_route45.placement import certificate
        check(sha(path/'moves.json')==delta['moves_sha'])
        offers=certificate(read('moves.json'))
        check(delta['placement_proved']==(offers is not None))
        if offers is not None:
            extra=[path/'placement.txt']
            check(extra[0].read_bytes()==offers.encode('ascii'))
    if (path/'join.json').exists():
        join=read('join.json')
        check(join['reference']==evidence['front'] and join['fresh']==sha(path/'fresh.json'))
        check(join['def_sha']==evidence['def_sha'] and join['gates']==evidence['netlist'])
        new=read('fresh.json')
        for k in ('rtl','mapping','gold','cycles','commits','memory','histories_sha','histories'):
            check(join['inputs'][k]==front[k]==new[k])
    with tempfile.TemporaryDirectory() as tmp:
        t=Path(tmp)
        check(front['memory'] in (path/'Audit.lean').read_text(encoding='utf8'))
        shutil.copyfile(path/'Audit.lean',t/'Audit.lean')
        for name in ['Route.lean','Check.lean']:shutil.copyfile(HERE/name,t/name)
        for args in [['-o','Audit.olean','Audit.lean'],['-o','Route.olean','Route.lean'],
                     ['--run','Check.lean',path/'histories.csv',path/'witness.txt',*extra]]:
            r=sp.run([os.environ.get('LEAN','lean'),*args],cwd=t,env=dict(os.environ,LEAN_PATH=tmp),
                     check=True,capture_output=True,text=True)
            check('sorryAx' not in r.stdout)
            print(r.stdout.strip())
        if extra:check('PLACE_OK ' in r.stdout)
        check(selected['proof'] in r.stdout and 'FRONT_OK 4418' in r.stdout)
    print('Verified the projected instance, not physical signoff.')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('evidence',type=Path)
    p.add_argument('--bundle',type=Path)
    p.add_argument('--bundle-sha')
    a=p.parse_args()
    if bool(a.bundle)!=bool(a.bundle_sha):p.error('expected both --bundle and --bundle-sha')
    replay(a.evidence.resolve())
    if a.bundle:
        from lean_route45.artifacts import link
        link(a.evidence.resolve(),a.bundle,a.bundle_sha)
