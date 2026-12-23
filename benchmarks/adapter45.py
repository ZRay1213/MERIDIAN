"""Cross the two CPUs with both link settings, keeping each original ROM and testbench."""
import argparse
from pathlib import Path
import re
import shutil
import subprocess

import sys
from compare45 import ROOT, DEFAULT, js, read, require, save, sha
sys.path.insert(0,str(ROOT/'phys'))
from mul_observer import monitor,validate

def run(base,name,line):
    r=base/name
    src=r/'flow/results/Abin'
    original=read(src/'soc.sv')
    rtl,n=re.subn(r'joint_link #\(\.LINE\(\d+\)\)',f'joint_link #(.LINE({line}))',original)
    require(n==1,'expected exactly one link instance')
    d=r/'adapter'/f'line{line}'
    d.mkdir(exist_ok=True,parents=True)
    for f in ('images.hex','observer.sv'): shutil.copyfile(src/f,d/f)
    tb=read(src/'tb.sv')
    if 'MUL_EVENT' not in tb: tb=monitor(tb,name)
    (d/'tb.sv').write_text(tb)
    (d/'soc.sv').write_bytes(rtl.encode())
    info=dict(core=name,line=line,baseline=original==rtl,source=sha(src/'soc.sv'),
              variant=sha(d/'soc.sv'),images=sha(d/'images.hex'),passed=False)
    save(d/'result.json',info)
    for tag,args in [('build',['iverilog','-g2012','-s','tb','-o','adapter.vvp','soc.sv','observer.sv','tb.sv']),
                     ('rtl',['vvp','adapter.vvp'])]:
        p=subprocess.run(args,cwd=d,capture_output=True,timeout=600)
        (d/(tag+'.log')).write_bytes(p.stdout+p.stderr)
        if p.returncode:
            info.update(failed_at=tag,returncode=p.returncode)
            save(d/'result.json',info)
            return info
    log=read(d/'rtl.log')
    records=[(int(i),int(t),int(v,16)) for i,t,v in re.findall(r'COMMIT (\d+) (\d+) (\w+)',log)]
    events=[tuple(map(int,v)) for v in re.findall(r'EVENTS (\d+) (\d+) (\d+)',log)]
    batch=js(src/'batch.json')
    info['products_checked']=validate(log,batch)
    info['product_trace']='decode operands and RF writeback' if name=='ibex' else 'PCPI'
    require(len(batch)==len(records)==len(events),'missing outputs')
    for x,(i,t,v),(j,reads,muls) in zip(batch,records,events):
        require(i==x['id']==j and v==x['gold']&0xffffffff and muls==x['n'] and reads>=2*muls,'mismatch')
        if info['baseline']: require(t==x['cycles'],'baseline differs')
    info.update(passed=True,commits=len(records),cycles=sum(v[1] for v in records),
                reads=sum(v[1] for v in events),muls=sum(v[2] for v in events),
                by_op={op:sum(rec[1] for x,rec in zip(batch,records) if x['op']==op)
                       for op in sorted({x['op'] for x in batch})})
    save(d/'result.json',info)
    return info

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out',type=Path,default=DEFAULT)
    base=p.parse_args().out.resolve()
    rows=[]
    for name,line in [('picorv32',0),('ibex',4),('picorv32',4),('ibex',0)]:
        rows.append(run(base,name,line))
        print(rows[-1],flush=True)
    save(base/'link-ablation.json',rows)
    if not all(x['passed'] for x in rows): raise SystemExit('Some configurations failed. Check RTL logs.')
