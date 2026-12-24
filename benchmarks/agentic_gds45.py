"""Stream filled DEF with its actual tap LEF. Check gates against independent extracted GDS."""
import argparse,re,os
from pathlib import Path
from compare45 import ROOT,CORES,sha,require,read,js,save
from post45 import native

def reference(p,cdl):
    # Use the proven logical netlist, never the DEF NETS section, as the reference.
    text=read(ROOT/'native/nangate.cdl').replace('\n+',' ')
    library={n:pins.split() for n,pins in re.findall(r'(?im)^\.SUBCKT (\S+) ([^\n]+)',text)}
    v=read(p/'final.v')
    ports=['clk','rstn','load','trap','done']+[f'{n}[{i}]' for n,w in [('index',7),('word',32),('result',32)] for i in range(w)]
    netlist=['.SUBCKT meridian_soc '+' '.join(ports+['VDD','VSS'])]
    missing=0
    dummy_loads=0
    for m,i,body in re.findall(r'(?m)^\s*(\w+)\s+(\S+)\s*\(([^;]*)\)\s*;',v):
        if m=='module':continue
        pins=dict(re.findall(r'\.(\w+)\s*\(([^)]+)\)',body))
        require(set(pins)<=set(library[m]),m)
        nets=[]
        for pin in library[m]:
            if pin in ('VDD','VSS'):nets.append(pin)
            elif pin in pins:nets.append(pins[pin].strip())
            else:
                # OpenROAD's clock-load instances deliberately leave their
                # output floating. Give every physical output its own NC net.
                unused_ff=m.startswith('DFF') and pin in ('Q','QN')
                unused_load=(i.startswith('clkload') and
                             ((m.startswith(('CLKBUF_','BUF_')) and pin=='Z') or
                              (m.startswith('INV_') and pin=='ZN')))
                require(unused_ff or unused_load,m+'/'+pin)
                if unused_load:dummy_loads+=1
                nets.append('NC_'+str(missing));missing+=1
        netlist.append('X'+i+' '+' '.join(nets)+' '+m)
    meta=js(p/'activity.json')
    require(len(netlist)==1+meta['logic']+meta['regs']+dummy_loads,'bad cell count')
    if dummy_loads:
        require(len(netlist)==1+js(p/'audit/mapped.json')['cells'],'mapped cell count')
    cdl.write_bytes(('\n'.join(netlist+['.ENDS meridian_soc',''])).encode())

def check_deck(d):
    """Read an existing GDS in a separate process so LVS can run concurrently."""
    setup="""from kdb import *
sys.path.insert(0,sys.argv[1])
import klayout_drc,klayout.rdb as rdb
os.chdir(sys.argv[2])
rc=klayout_drc.main(['--deck',str(P(sys.argv[1])/'FreePDK45_drc.py'),'--in-gds','final.gds','--report-file','final.lyrdb'])
if rc:raise SystemExit(rc)
report=rdb.ReportDatabase('check')
report.load('final.lyrdb')
stats=dict(total=report.num_items(),errors={c.name():c.num_items() for c in report.each_category() if c.num_items()})
P('final.drc.json').write_text(json.dumps(stats,indent=2))
"""
    return native('drc',d,['-c',setup,ROOT/'phys/pd',d])

def check(p,drc=True,resume=False):
    a=p/'audit'
    d=a/'result'
    inputs=js(a/'inputs.json')
    require('MERIDIAN DONE' in read(d/'run.log') and inputs['design.def']==sha(p/'final.def'),'incomplete audit')
    require(js(p/'cec/result.json')['mapped']==sha(p/'final.v')==inputs['netlist'],'netlist identity')
    lef=a/'input/macro.mod.lef'
    os.environ['MERIDIAN_CELL_LEF']=str(lef)
    if not (d/'final.cdl').is_file():reference(p,d/'final.cdl')
    if resume:
        require((d/'final.gds').exists() and js(d/'final.geometry.json')['top']=='meridian_soc'
                and sha(d/'cells.lef')==sha(lef) and 'No orphan cells' in read(d/'merge.log')
                and (d/'final.gds').stat().st_mtime >= (d/'final.def').stat().st_mtime,'invalid prior stream')
    else:
        require(native('merge',d,[ROOT/'phys/stream.py',d,'final.def','--macro-lef',lef])==0,'merge')
    require('dummy macro' not in read(d/'merge.log').lower(),'stream')
    info=dict(gds=sha(d/'final.gds'),def_sha=sha(d/'final.def'),lef=sha(lef),cdl=sha(d/'final.cdl'))
    print('stream',p,info['gds'],flush=True)
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(max_workers=1) as pool:
        if drc:task=pool.submit(check_deck,d)
        info['lvs_exit']=native('lvs',d,['lvs.py',d])
        if drc:code=task.result()
    print('LVS',p,read(d/'lvs.log')[-482:],flush=True)
    save(d/'gds-audit.json',info)
    if drc:
        require(code==0 and (d/'final.drc.json').is_file(),'DRC execution')
        require(sha(d/'final.gds')==info['gds'],'GDS changed during checks')
        print(p,read(d/'final.drc.json')[:370],flush=True)
        info['drc']=js(d/'final.drc.json')
        info['drc_gds']=sha(d/'final.gds')
        save(d/'gds-audit.json',info)
    require(info['lvs_exit']==0 and js(d/'lvs.json')['passed'],'LVS failed')

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('core',choices=CORES)
    parser.add_argument('--work',type=Path,required=True)
    parser.add_argument('--banks',type=int,choices=[1,4],default=1)
    parser.add_argument('--tag',default='pnr')
    parser.add_argument('--lvs-only',action='store_true')
    parser.add_argument('--resume-stream',action='store_true',help='Repeat DRC and LVS after an interrupted check on an existing stream.')
    args=parser.parse_args()
    check(args.work.resolve()/args.core/('bank'+str(args.banks))/args.tag,not args.lvs_only,args.resume_stream)
