"""Independent full-chip OpenSTA readback of the preview SPEF, bypassing full RCX."""
from pathlib import Path
import argparse
import json
import re
import shutil
import subprocess
import sys
from inc_rc45 import ROOT, PARENTS, sha, write, now


def run(args):
    d=args.work/args.core
    s=json.loads((d/'preview.json').read_text())
    src=args.eco/args.core/s['child']/'audit/input'
    out=d/args.tag
    t=now()
    inp=out/'input'
    inp.mkdir(parents=True)
    if sha(d/'preview.spef')!=s['preview_sha256'] or sha(src/'design.def')!=s['input_sha256']['after_def']:
        raise ValueError('preview or DEF changed')
    shutil.copyfile(d/'preview.spef',inp/'preview.spef')
    for f in ('tech.lef','macro.mod.lef','cells.lib','clock.sdc','design.def','post.saif','rc.tcl'):
        shutil.copyfile(src/f,inp/f)
    tcl=(src/'run.tcl').read_text()
    load,sta=tcl.split('start RCX\n')[0],tcl.split('start STA\nread_spef final.spef\n')[1]
    script=load+'start STA\nread_spef /work/preview.spef\n'+sta
    (inp/'run.tcl').write_text(script,encoding='ascii',newline='\n')
    if args.vm:
        # Local process only. Preserve existing runner's pack/export logic while
        # lowering the guest RAM reservation on shared Windows workstations.
        code = """
import vmcheckpoint as v,sys
popen = v.sp.Popen
def limited(cmd,*args,**kwargs):
    if '-m' in cmd and 'qemu-system-' in cmd[0]:
        cmd[cmd.index('-m')+1] = sys.argv[2]
    return popen(cmd,*args,**kwargs)
v.sp.Popen=limited
v.route(sys.argv[1],1,save=False)
"""
        subprocess.run([sys.executable,'-u','-c',code,str(out.resolve()),str(args.ram_mb)],
                       cwd=ROOT.parent/'journal/native',check=True)
    else:
        result=out/'result'
        result.mkdir()
        script=script.replace('/work/',inp.resolve().as_posix()+'/')
        (result/'run.tcl').write_text(script)
        with (result/'run.log').open('w') as f:
            subprocess.run(['openroad','-no_init','-exit','-threads','1','run.tcl'],
                           cwd=result,stdout=f,stderr=subprocess.STDOUT,check=True)
    write(out/'timing.json',dict(host_sta_wall_s=round(now()-t,4),vm=args.vm,
                                 ram_mb=args.ram_mb if args.vm else None))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('core',choices=PARENTS)
    p.add_argument('--eco',type=Path,default=ROOT.parent/'openeco45')
    p.add_argument('--work',type=Path,default=ROOT.parent/'inc_rc45')
    p.add_argument('--tag',default='sta')
    p.add_argument('--vm',action='store_true')
    p.add_argument('--ram-mb',type=int,default=2048)
    run(p.parse_args())
