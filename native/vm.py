from pathlib import Path as P
import io,os,ctypes,sys,tarfile,hashlib,subprocess as sp,json,time,shutil
def local_run(d):
    """Native Linux installation. Resolve input paths before starting Tcl."""
    d=P(d).resolve()
    out=d/'result';out.mkdir(exist_ok=True)
    src=d/'input'
    assert not any(c in str(src) for c in ' \n{}$[];'), 'use a simple workspace path'
    (out/'local.tcl').write_text((src/'run.tcl').read_text().replace('/work/',str(src)+'/'))
    cmd=[os.environ.get('OPENROAD','openroad'),'-no_init','-exit','-threads','1','local.tcl']
    with open(out/'run.log','wb')as f:
        z=sp.run(cmd,cwd=out,stdout=f,stderr=sp.STDOUT)
    shutil.copy2(out/'run.log',d/'console.log')
    z.check_returncode()

run=local_run
