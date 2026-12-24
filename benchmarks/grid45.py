"""SDF and static PDNSim from a verified Meridian final ODB and the original pin-level SAIF."""
from pathlib import Path
import subprocess as sp,sys,shutil,argparse
from compare45 import ROOT, CORES, sha, js, save, require, active_route

def prepare(r,work):
    d=r/'native45'
    ck=js(d/'checks.json')
    a=js(d/'activity-power.json')
    lane=active_route(d)
    src=lane/'pin_power/input'
    powers=js(src.parent/'input.json')
    finished=d/ck['directory']
    require(ck['gate']['passed'] and ck['gate']['commits']==55 and ck['checks']['parasitics'],'unverified netlist')
    check={'post.saif':a['pin_saif_sha256'],'final.odb':sha(finished/'final.odb'),'final.spef':a['spef_sha256'],
           'clock.sdc':sha(lane/'input/clock.sdc'),'cells.lib':sha(lane/'input/cells.lib')}
    require(sha(finished/'final.v')==a['netlist_sha256'] and ck['sta']==a['sta'],'mixed runs')
    for name,v in check.items():
        require(sha(src/name)==v==powers[name],name)
    target=work/'input'
    target.mkdir(parents=True,exist_ok=False)
    for name in check:shutil.copyfile(src/name,target/name)
    shutil.copyfile(Path(__file__).with_suffix('.tcl'),target/'run.tcl')
    save(work/'source.json',dict(inputs=check,netlist=a['netlist_sha256'],core=r.name,experiment=r.parent.name,
                                 tcl=sha(target/'run.tcl'),period_ns=a['period_ns'],activity_mW=a['total_mW']))
    print(r.name,'pin power inputs verified',flush=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('core',choices=CORES)
    p.add_argument('--experiment',choices=['ibex_compare','ibex_repair'],default='ibex_compare')
    p.add_argument('--work',type=Path,required=True)
    p.add_argument('--vm-root',type=Path)
    a=p.parse_args()
    root=ROOT/'results'/a.experiment/a.core
    w=a.work.resolve()
    prepare(root,w)
    if a.vm_root:
        sp.run([sys.executable,'-u','-c','import vmcheckpoint,sys;vmcheckpoint.route(sys.argv[1],1,save=False)',w],cwd=a.vm_root,check=True)
    else:
        sys.path.insert(0,str(ROOT/'native'))
        from vm import local_run
        local_run(w)
    log=(w/'result/run.log').read_text(errors='replace')
    require('AUDIT45 DONE' in log and 'GRID_FAILED' not in log and 'SDF_FAILED' not in log,'incomplete grid run')
if __name__=='__main__':main()
