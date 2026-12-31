"""Produce trusted v5 parent checkpoints, and validate compatible ECO transitions."""
import argparse, os, shutil, subprocess as sp, sys, time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from compare45 import js, require, save, sha

RECORDS={'routes.r0':'parent.r0','routes.pre':'parent.fast',
         'routes.post':'parent.full','routes.reads':'parent.reads'}
CONTROL={'MERIDIAN_LOCAL','MERIDIAN_RECORD','MERIDIAN_PARENT','MERIDIAN_PAIR','SAVE_ROUTES'}

def prepare(parent,exe,dest,solver):
    sys.path.insert(0,str(solver/'src'))
    from route_flags import names
    require(not (names()|CONTROL).intersection(os.environ),'unset router overrides')
    t=time.perf_counter()
    dest.mkdir(parents=True)
    for name in ['terms','route.db','best.layout','routes','prefix','final.def']:
        require((parent/name).is_file(),'incomplete parent '+name)
    meta=js(parent/'completed.json')
    require(sha(parent/'final.def')==meta['def_sha'] and (parent/'prefix').read_bytes()+
            (parent/'routes').read_bytes()==(parent/'final.def').read_bytes(),'parent layout identity')
    for name in ['terms','route.db','best.layout']:shutil.copyfile(parent/name,dest/name)
    with (dest/'route.db').open('rb') as inp,(dest/'routes').open('wb') as out,(dest/'seed.log').open('wb') as log:
        sp.run([exe,'terms'],cwd=dest,env=dict(os.environ,MERIDIAN_RECORD='1',MERIDIAN_PAIR='1'),
               stdin=inp,stdout=out,stderr=log,check=True,timeout=1100)
    require(sha(parent/'routes')==sha(dest/'routes'),'parent reroute differs')
    require('Complete grid scan conflicts=0' in (dest/'seed.log').read_text(),'parent conflicts')
    save(dest/'seed.json',dict(router=sha(exe),parent_def=meta['def_sha'],provenance=sha(parent.parent/'provenance.json'),
         files={name:sha(dest/name) for name in [*RECORDS,'terms','route.db','best.layout']}))
    print('Trusted seed SHA-256',sha(dest/'seed.json'),flush=True)
    save(dest/'build-time.json',dict(seconds=time.perf_counter()-t))

def changes(before,after):
    # v5 serializes the grid, obstacles, nets, and finally timing metadata.
    # Only coordinates of standard-cell pins in the net section may differ.
    old=before.read_bytes().splitlines()
    new=after.read_bytes().splitlines()
    require(len(old)==len(new) and old[0].split()[0]==b'2000','grid format')
    start=22+int(old[21])
    require(old[:start+1]==new[:start+1],'grid or obstacle changed')
    count=int(old[start])
    idx=start+1
    moved=[]
    for n in range(count):
        require(old[idx]==new[idx],'net order or topology changed')
        name,clk,size=old[idx].split()
        idx+=1
        for j in range(int(size)):
            if old[idx]!=new[idx]:
                a,b=old[idx].split(),new[idx].split()
                require(clk==b'0' and len(a)==len(b)==4 and a[0]==b[0]==b'1'
                        and a[-1]==b[-1]==b'0','unsupported ECO terminal')
                moved.append([name.decode(),j,*map(int,a[1:3]),*map(int,b[1:3])])
            idx+=1
    require(old[idx:]==new[idx:] and len(moved)<=32,'metadata or excessive change')
    return moved

def attach(seed,digest,out,exe,local=False):
    require(sha(seed/'seed.json')==digest,'untrusted checkpoint')
    m=js(seed/'seed.json')
    require(sha(exe)==m['router'] and sha(out.parent/'provenance.json')==m['provenance'],'incompatible checkpoint')
    require(js(out/'edits.json')['parent']==m['parent_def'],'wrong edit parent')
    require(sha(out/'terms')==m['files']['terms'] and sha(seed/'route.db')==m['files']['route.db'],'stale topology')
    moved=changes(seed/'route.db',out/'route.db')
    for src,target in RECORDS.items():
        if local and src!='routes.post':continue
        shutil.copyfile(seed/src,out/target)
        require(sha(out/target)==m['files'][src],'corrupted seed '+src)
    return moved

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('parent','router','out','solver'):p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args()
    prepare(a.parent.resolve(),a.router.resolve(),a.out.resolve(),a.solver.resolve())
