"""When a detailed-route export finishes, run independent checks and pin-level power."""
import argparse
from pathlib import Path
import subprocess
import sys
import time
from compare45 import CORES,ROOT,active_route,require,read,save,js
from post45 import post
from spef45 import extract

def finish(r,vm,watch):
    base=r/'native45'
    lane=active_route(base)
    require(lane!=base,'run the detailed router first')
    while True:
        completed=[p for p in lane.glob('result*') if p.is_dir() and
                   (p/'run.log').exists() and not (lane/('out'+p.name[6:]+'.tar')).exists()]
        if completed or not watch: break
        log=max(lane.glob('console*.log'),key=lambda x:x.stat().st_mtime,default=None)
        if log and 'reboot: Power down' in read(log) and time.time()-log.stat().st_mtime>300:
            raise RuntimeError('missing exported reports')
        time.sleep(90)
    d,=completed
    require('MERIDIAN DONE' in read(d/'run.log'),'incomplete detailed route')
    print(r.name,d,flush=True)
    def run(name,*extra):
        subprocess.run([sys.executable,'-u',ROOT/'benchmarks'/name,r.name,'--out',r.parent,*extra],check=True)
    coverage=extract(d)
    save(base/'spef-coverage.json',coverage)
    if not (base/'checks.json').exists(): post(r,d)
    run('antenna45.py')
    if (lane/'pin_power').exists():
        run('activity45.py','--verify-only')
    else:
        run('activity45.py',*(['--vm-root',vm] if vm else []))
    run('pack45.py')
    require(coverage['passed'] and js(base/'checks.json')['physical_pass'],'physical checks still open')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('core',choices=CORES)
    p.add_argument('--vm-root',type=Path)
    p.add_argument('--out',type=Path,default=ROOT/'results/ibex_repair')
    p.add_argument('--watch',action='store_true')
    a=p.parse_args()
    finish(a.out.resolve()/a.core,a.vm_root,a.watch)
