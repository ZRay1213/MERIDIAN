"""Audit an exported native OpenROAD run. Replays the actual post-route netlist."""
import argparse
import os
from pathlib import Path
import re
import subprocess
import sys
import time
import traceback

from compare45 import ROOT, DEFAULT, CORES, active_route, compare, js, save, read, require, sha, last, manifest, replay, timing
from compare45 import antenna_scope

NATIVE=ROOT/'native'

def route_coverage(d):
    text=read(d/'final.def')
    nets=re.search(r'\nNETS (\d+) ;(.*?)END NETS',text,re.S)
    require(nets is not None,'missing DEF nets')
    rows=[x.strip() for x in nets[2].split(';') if x.strip()]
    require(len(rows)==int(nets[1]) and all(x.startswith('- ') for x in rows),'invalid NETS count')
    needed=[x for x in rows if x.split('+',1)[0].count('(')>1]
    absent=[x.split()[1] for x in needed if not re.search(r'\+\s+(ROUTED|FIXED|COVER)\s+\w+',x)]
    return dict(nets=len(rows),multi_pin=len(needed),missing=len(absent),examples=absent[:5],
                passed=bool(needed and not absent))
def native(tag,d,argv):
    env=os.environ.copy()
    env['PYTHONPATH']=os.pathsep.join([str(ROOT/'phys'),str(NATIVE),env.get('PYTHONPATH','')])
    with (d/(tag+'.log')).open('wb') as log:
        result=subprocess.run([sys.executable,'-u',*argv],cwd=NATIVE,stdout=log,stderr=subprocess.STDOUT,
                              timeout=10800,env=env)
    return result.returncode

def audit(d):
    log=read(d/'run.log')
    require('MERIDIAN DONE' in log and 'MERIDIAN STA' in log,'incomplete OpenROAD log')
    rc=last(log,r'Extract (\d+) nets, (\d+) rsegs, (\d+) caps, (\d+) ccs',lambda a:list(map(int,a)))
    sta=timing(log.split('MERIDIAN STA')[-1])
    drt=[int(n) for n in re.findall(r'Number of violations = (\d+)',log)]
    drc=js(d/'final.drc.json')
    info=js(d/'lvs.json')
    logical=js(d/'cdl_v.json')
    ann=js(d/'annotation.json')
    limit=read(d/'post.limits.rpt')
    require((d/'post.limits.rpt').is_file(),'missing electrical report')
    spef=read(d/'final.spef')
    power=last(read(d/'power.rpt'),r'^Total\s+\S+\s+\S+\s+\S+\s+(\S+)')
    m=dict(sta=sta,drt_violations=drt,drt_complete='Complete detail routing.' in log,def_routes=route_coverage(d),
        design_is_routed=last(log,r'^ROUTED (\w+)',str),
        drt_report_bytes=(d/'route.drc').stat().st_size,gds_drc=drc,
        antenna_nets=last(log,r'Found (\d+) net violations\.',int),
        antenna_pins=last(log,r'Found (\d+) pin violations\.',int),
        connected_supplies=all('All shapes on net '+n+' are connected.' in log for n in ('VDD','VSS')),
        rcx=dict(zip(('nets','rsegs','caps','coupling_caps'),rc)) if rc else None,
        spef_nets=spef.count('\n*D_NET '),annotation=ann,limit_violations=limit.count('VIOLATED'),
        metal_um=last(log,r'Total wire length = (\d+) um',int),
        vias=last(log,r'Total number of vias = (\d+)',int),
        vectorless_mW=1000*power if power is not None else None,
        lvs={k:v for k,v in info.items() if k not in ('library','sample')},
        cdl_vs_verilog={k:logical[k] for k in ('passed','compared','missing','mismatches')},
        tool_errors=[x for x in log.splitlines() if 'OPTIONAL FAILED' in x or '[ERROR ' in x])
    # Some builds do not export design_is_routed. In that case require both
    # per-net DEF geometry and independent GDS connectivity against CDL.
    unavailable=any('invalid command name "design_is_routed"' in x for x in m['tool_errors'])
    route_status=m['design_is_routed']
    checks=dict(
        detailed_route=bool(m['drt_complete'] and drt and drt[-1]==m['drt_report_bytes']==0
                            and m['def_routes']['passed'] and
                            (route_status in ('1','true') or
                             (route_status is None and unavailable and info['passed'] and logical['passed']))),
        parasitics=bool(rc and min(rc[:3])>0 and m['spef_nets']>0 and ann['passed']),
        timing=bool(sta and min(sta['setup_ns'],sta['hold_ns'])>=0 and sta['setup_tns_ns']==sta['hold_tns_ns']==0),
        electrical=m['limit_violations']==0,antenna=m['antenna_nets']==m['antenna_pins']==0,
        power_grid=m['connected_supplies'],gds_drc=drc['total']==0,
        lvs=info['passed'] and not any(info[x] for x in ('opens','shorts','missing','bad_masters')),
        cdl_vs_verilog=logical['passed'],tool_execution=all(
            'invalid command name "design_is_routed"' in x for x in m['tool_errors']))
    m['checks']=checks
    return m

def post(r,d):
    manifest(r)
    parent=r/'native45'
    batch=js(r/'flow/results/Abin/batch.json')
    require('MERIDIAN DONE' in read(d/'run.log'),'OpenROAD did not finish')
    files=['run.log','final.def','final.v','final.cdl','final.spef','route.drc','power.rpt',
           'post.setup.rpt','post.hold.rpt','annotation.rpt','post.limits.rpt']
    require(all((d/f).is_file() for f in files),'missing exported reports')
    hashes={f:sha(d/f) for f in files}
    print(r.name,'stream and check',flush=True)
    codes={}
    codes['gds']=native('stream',d,[ROOT/'phys/stream.py',d,'final.def','--drc'])
    if (d/'final.gds').exists():
        codes['lvs']=native('lvs',d,['lvs.py',d])
    codes['crosscheck']=native('crosscheck',d,['-c',
        'from review import logical; from miss import annotation_audit; import sys,pathlib; '
        'd=pathlib.Path(sys.argv[1]); print(logical(d),annotation_audit(d))',d])
    codes['gate']=native('replay',d,['-c',
        'from gate import soc; import sys,pathlib; soc(*map(pathlib.Path,sys.argv[1:]))',d,r])
    require(hashes=={f:sha(d/f) for f in files},'export changed during verification')
    result=audit(d)
    result['checks']['top_ports']=result['lvs']['ports']==78
    current=active_route(parent)
    require(d.parent==current,'different physical attempt')
    if current!=parent: result['resume_sha256']=sha(current/'resume.json')
    result.update(directory=d.relative_to(parent).as_posix(),manifest_sha256=sha(parent/'manifest.json'),
                  exported_sha256=hashes,stage_codes=codes,gate=replay(d,batch))
    result['checks']['gate']=bool(result['gate'] and result['gate']['passed'] and
        sha(d/'images.hex')==sha(r/'flow/results/Abin/images.hex'))
    result['checks']['programs']=set(codes)=={'gds','lvs','crosscheck','gate'} and not any(codes.values())
    antenna_scope(parent,result)
    save(parent/'checks.json',result)
    print(r.name,result['checks'],flush=True)
    return result

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out',type=Path,default=DEFAULT)
    p.add_argument('--watch',action='store_true')
    p.add_argument('--retry',action='store_true')
    p.add_argument('--interval',type=int,default=90)
    p.add_argument('cores',nargs='*',default=list(CORES))
    args=p.parse_args()
    base=args.out.resolve()
    pending=set(args.cores)
    require(pending.issubset(CORES),'unknown core')
    failed=set()
    while pending:
        compare(base)
        for n in sorted(pending):
            r=base/n
            d=r/'native45'
            if (d/'checks.json').exists() and not args.retry:
                if not js(d/'checks.json')['physical_pass']: failed.add(n)
                pending.remove(n)
                continue
            # vmcheckpoint removes the tar only after exporting all files.
            d=active_route(d)
            exports=[t for t in d.glob('result*') if t.is_dir() and (t/'run.log').exists()
                     and not (d/('out'+t.name[6:]+'.tar')).exists()]
            if not exports:
                serial=max(d.glob('console*.log'),key=lambda x:x.stat().st_mtime,default=d/'console.log')
                console=read(serial)
                if args.watch and 'reboot: Power down' not in console: continue
                if args.watch and time.time()-serial.stat().st_mtime<180: continue
                print(n,'no completed export',flush=True)
                pending.remove(n)
                failed.add(n)
                continue
            require(len(exports)==1,'ambiguous route export')
            try:
                result=post(r,exports[0])
                if not result['physical_pass']: failed.add(n)
            except Exception:
                failed.add(n)
                (d/'audit-error.log').write_text(traceback.format_exc(),encoding='utf-8')
                traceback.print_exc()
            pending.remove(n)
            compare(base)
        if pending: time.sleep(args.interval)
    if failed: raise SystemExit('Unclosed or missing evidence for '+', '.join(sorted(failed)))

if __name__=='__main__': main()
