"""Resume this pair's global-route databases with exactly the GRT layer ranges."""
import argparse
from pathlib import Path
import re
import shutil
import subprocess
import sys
from compare45 import CORES, DEFAULT, manifest, read, require, save, sha

def restore(r):
    manifest(r)
    d=r/'native45'
    log=read(d/'result/run.log')
    handoff='MERIDIAN HANDOFF' in log and (r/'feedback.json').exists()
    require('[ERROR DRT-0155]' in log or handoff,'unexpected failure mode')
    tcl=read(d/'input/run.tcl')
    layers=re.search(r'(?m)^set_routing_layers .*$',tcl)[0]
    require(layers=='set_routing_layers -signal metal2-metal10 -clock metal4-metal10','unexpected global layers')
    resume=tcl.split('start LOAD')[0] + """start RESTORE
read_liberty /work/cells.lib
read_db /work/grt.odb
read_sdc /work/clock.sdc
source /work/rc.tcl
set_propagated_clock [all_clocks]
check_placement
""" + layers + '\nstart DRT\n' + tcl.split('start DRT\n')[1]
    resume=resume.replace('detailed_route -output_drc route.drc','detailed_route -verbose 1 -output_drc route.drc')
    if handoff:
        from guard45 import select,reroute
        plan=select(d)
        resume=resume.replace('start DRT\n',reroute(plan)+'start DRT\n')
    dest=d/'retry10/input'
    dest.mkdir(parents=True,exist_ok=False)
    for name in ['clock.sdc','cells.lib','rc.tcl','nangate.cdl','rcx_patterns.rules']:
        shutil.copyfile(d/'input'/name,dest/name)
    shutil.copyfile(d/'result/grt.odb',dest/'grt.odb')
    (dest/'run.tcl').write_bytes(resume.encode())
    meta=dict(parent_manifest=sha(d/'manifest.json'),parent_log=sha(d/'result/run.log'),
        inputs={p.name:sha(p) for p in sorted(dest.iterdir())})
    if handoff:
        save(dest.parent/'guard.json',plan)
        meta['guard_sha256']=sha(dest.parent/'guard.json')
    save(dest.parent/'resume.json',meta)
    return dest.parent

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out',type=Path,default=DEFAULT)
    p.add_argument('--vm-root',type=Path)
    p.add_argument('core',choices=CORES)
    args=p.parse_args()
    dest=restore(args.out.resolve()/args.core)
    if args.vm_root:
        subprocess.run([sys.executable,'-u','-c','import vmcheckpoint,sys; vmcheckpoint.route(sys.argv[1],4)',dest],
                       cwd=args.vm_root,check=True)
    else:
        from compare45 import ROOT
        sys.path.insert(0,str(ROOT/'native'))
        from vm import local_run
        local_run(dest)
    require('MERIDIAN DONE' in read(dest/'result/run.log'),'incomplete OpenROAD run')
