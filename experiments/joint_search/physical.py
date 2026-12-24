"""Independent per-design flow. Layout, timing and activity use the same ports across a task."""
import os,sys,hashlib,subprocess as sp,shutil,json,math,re,time
from pathlib import Path
from bench import parse,frame,write_vectors
import fir,matmul
BASE=Path(__file__).resolve().parent
V=BASE/'verification'
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def save(path,data):
    tmp=path.with_suffix('.part')
    tmp.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
    tmp.replace(path)
def read(p):return json.loads(p.read_text())
def execute(d,log,cmd,limit=750,env=None):
    with (d/log).open('w') as stream:
        proc=sp.run(cmd,cwd=d,stdout=stream,stderr=sp.STDOUT,timeout=limit,env=env)
    if proc.returncode:raise RuntimeError(log+' '+(d/log).read_text()[-650:])
def verify_platform(p):
    spec=read(BASE/'assets.lock.json')
    names={'Nangate45.lib':'cells.lib','NangateOpenCellLibrary.tech.lef':'tech.lef','make_tracks.tcl':'tracks.tcl','setRC.tcl':'rc.tcl'}
    for k in list(spec)[:15]:
        f=Path(k).name
        if sha(p/names.get(f,f))!=spec[k]['sha256']:raise ValueError(f+' platform fingerprint mismatch')
def gen(q):return matmul if q['op']=='matmul' else fir
def vec_dir(d,variant):return d.parent/('overlap' if variant=='early' else 'standard')
def design(q,name,d,p,seed=332811,rtl=None):
    d.mkdir(parents=True,exist_ok=True)
    v=vec_dir(d,name)
    if not (v/'vectors.json').exists():write_vectors(v,q,seed,name=='early')
    text=rtl if rtl is not None else gen(q).generate(q,name)
    (d/'dut.sv').write_text(text)
    execute(d,'rtl_build.log',['iverilog','-g2012','-s','tb','-o','rtl.vvp',V/'tb.sv','dut.sv'])
    execute(d,'rtl.log',['vvp','rtl.vvp',f'+VECTORS={v}/regression.txt'])
    if 'PASS ticks=' not in (d/'rtl.log').read_text():raise ValueError('no functional test results')
    # A symlink leaves the Tcl / Yosys commands invariant if a working directory contains spaces.
    if not (d/'cells.lib').exists():(d/'cells.lib').symlink_to(p/'cells.lib')
    cmd='read_verilog -sv dut.sv; hierarchy -top stencil; synth -top stencil -noabc; dfflibmap -liberty cells.lib; abc -liberty cells.lib; read_liberty -lib cells.lib; clean; check -assert; stat -liberty cells.lib; splitnets; clean -purge; insbuf -buf BUF_X1 A Z; write_verilog -noattr -noexpr -nodec mapped.v'
    execute(d,'synth.log',['yosys','-Q','-p',cmd])
    net=d/'mapped.v'
    net.write_text(net.read_text().replace(' signed [',' ['))
    return float(re.search(r'Chip area for module .*?: ([\d.]+)',(d/'synth.log').read_text())[1])
def geometry(area):
    # One immutable outline per input, derived only from mapped baseline.
    side=max(66.5,math.ceil(math.sqrt(area/.31)+6.5))
    op=.14*max(8,int((side-9)/32/.14)); ip=.14*max(12,int((side-14)/9/.14))
    return dict(SIDE=side,CX=side-3.04,CY=side-2.8,CLK=round((side/2-.095)/.19)*.19+.095,
                I0=7.07,IP=ip,O0=4.55,OP=op,OV=4.55+32*op)
def route(d,p,geo,knobs=(.60,.30)):
    script=(BASE/'route.tcl').read_text()
    script=script.replace('density 0.60',f'density {knobs[0]:.2f}').replace('metal2-metal3 0.30',f'metal2-metal3 {knobs[1]:.2f}')
    for name,val in geo.items():script=script.replace('@'+name+'@',str(round(val,4)))
    (d/'route.tcl').write_text(script)
    shutil.copyfile(BASE/'clock.sdc',d/'clock.sdc')
    execute(d,'route.log',['openroad','-no_init','-threads','1','-exit','route.tcl'],env={**os.environ,'PLATFORM':str(p)})
    r=(d/'route.log').read_text()
    if 'FINISH_ROUTE' not in r or 'ROUTED 1' not in r:raise ValueError('route incomplete')
def front(q,base,name,p,seed=332811):
    d=base/name
    area=design(q,name,d,p,seed)
    f=base/'geometry.json'
    if name=='baseline':save(f,geometry(area))
    print(base.name,name,'launch P&R',area,read(f)['SIDE'],flush=True)
    route(d,p,read(f))
    print(base.name,name,'routed',flush=True)
def init(q,base,seed=332811):
    parse(q);base.mkdir(parents=True,exist_ok=True)
    save(base/'task.json',q);write_vectors(base/'standard',q,seed,False)
    if q['op']=='matmul':write_vectors(base/'overlap',q,seed,True)
