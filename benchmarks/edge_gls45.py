"""Drive two representative images at each endpoint of the SDC input-delay range."""
from compare45 import ROOT, CORES, js, sha, save, require
from pathlib import Path
import argparse,re,subprocess as sp

def run(core,w):
    d=w/'gls'
    root=ROOT/'results/ibex_compare'/core
    src=root/'flow/results/Abin'
    batch=js(src/'batch.json')
    require(sha(d/'images.hex')==sha(src/'images.hex'),'different inputs')
    sdc=(root/'native45/input/clock.sdc').read_text()
    bounds=[round(float(x)*1000000) for x in re.findall(r'set_input_delay -clock core -m(?:in|ax) (\S+)',sdc)]
    require(bounds==[350000,1250000],'SDC bounds')
    tb=(d/'tb.sv').read_text()
    require(tb.count('#800000;')==2 and '128*j+i' in tb and 'j<55' in tb,'unexpected bench')
    tb=tb.replace('j<55','j<4').replace('128*j+i','128*((j%2)*52)+i')
    tb=tb.replace('#800000;','#(j<2 ? 350000 : 1250000);').replace('disable wait_commit;', '$fflush(); disable wait_commit;')
    tb=tb.replace('if ($time !=','$fflush(); if ($time !=')
    (d/'edges.sv').write_bytes(tb.encode())
    sp.run(['iverilog','-g2012','-Tmax','-gspecify','-s','tb','-o','edges.vvp','cells.v','routed.v','edges.sv'],cwd=d,check=True)
    with (d/'edges.log').open('wb') as f:
        sp.run(['vvp','edges.vvp'],cwd=d,stdout=f,stderr=sp.STDOUT,check=True)
    log=(d/'edges.log').read_text()
    rows=[(int(i),int(t),int(x,16)) for i,t,x in re.findall(r'COMMIT (\d+) (\d+) (\S+)',log)]
    samples=[dict(input_ps=b//1000,image=i,cycles=batch[i]['cycles'],gold=batch[i]['gold']) for b in bounds for i in [0,52]]
    require(not re.search(r'warning|error|fatal',log,re.I) and
            rows==[(j,x['cycles'],x['gold']&0xffffffff) for j,x in enumerate(samples)],'edge replay')
    save(d/'edges.json',dict(samples=samples,bench=sha(d/'edges.sv'),transcript=sha(d/'edges.log'),
                             netlist=sha(d/'routed.v'),arcs=sha(d/'cell.sdf'),sdc=sha(root/'native45/input/clock.sdc')))
    print(core,log,flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('core',choices=CORES)
    p.add_argument('--work',type=Path,required=True)
    args=p.parse_args()
    run(args.core,args.work.resolve())
