"""Sample both post-route netlists on the full batch, then replay pin SAIF with extracted RC."""
import argparse
from collections import Counter
from pathlib import Path
import re
import shutil
import subprocess
import sys

from compare45 import CORES, DEFAULT, ROOT, active_route, js, last, manifest, read, require, save, sha, timing

def electrical(path):
    table={}
    for part in re.split(r'(?m)(?=^max (?:slew|capacitance|fanout))',read(path)):
        if not part.strip(): continue
        category=part.splitlines()[0].strip()
        rows=re.findall(r'(?m)^\s*(\S+)\s+(\S+)\s+(\S+)\s+(\S+)\s+\(VIOLATED\)',part)
        require(category.startswith('max ') and len(rows)==part.count('VIOLATED'),'unexpected electrical report')
        for key,limit,actual,slack in rows:
            table[(category,key)]=dict(limit=float(limit),actual=float(actual),slack=float(slack))
    require(len(table)==read(path).count('VIOLATED'),'duplicate or unparsed pins')
    return table

def changes(r,d,precise):
    first=d/'grt.limits.rpt'
    if not first.exists(): first=r/'native45/result/grt.limits.rpt'
    require(first.exists() and precise.exists(),'missing comparison reports')
    pre=electrical(first)
    post=electrical(precise)
    require(set(post)==set(electrical(d/'post.limits.rpt')),'fresh electrical violations differ')
    v=read(d/'final.v')
    cells={inst:typ for typ,inst in re.findall(r'(?m)^\s*(\w+)\s+(\S+)\s+\(',v)}
    summary={}
    for category in ('max slew','max capacitance','max fanout'):
        a={k for k in pre if k[0]==category}
        b={k for k in post if k[0]==category}
        worst=min(b,key=lambda k:post[k]['slack']) if b else None
        summary[category]=dict(grt=len(a),post=len(b),retained=len(a&b),new=len(b-a),cleared=len(a-b),
            worst=dict(pin=worst[1],**post[worst]) if worst else None,
            cell_types=Counter(cells.get(k[1].split('/')[0],'top') for k in sorted(b)))
    summary['distinct_pins']=len({k[1] for k in post})
    save(d/'electrical.json',summary)
    return summary

def verify(r,d,lane):
    hashes=js(lane/'input.json')
    for name,checksum in hashes.items():
        path={'net_saif':d/'post.saif','netlist':d/'final.v'}.get(name,lane/'input'/name)
        require(sha(path)==checksum,'changed replay input '+name)
    for f in ('final.spef','final.odb'):
        require(hashes[f]==sha(d/f),'stale RC or layout')
    require(all(hashes[x]==sha(r/'native45/input'/x) for x in ('clock.sdc','cells.lib')),'different PDK or clock')
    source=js(d/'activity.json')
    batch=js(r/'flow/results/Abin/batch.json')
    commits=js(d/'commits.json')
    require(commits==[dict(index=i,cycle=t['cycles'],value=t['gold']) for i,t in enumerate(batch)],'replay mismatch')
    require(source['cycles']==sum(x['cycles'] for x in batch) and source['outputs']==len(batch),'incomplete activity')
    meta=js(lane/'mapped.json')
    out=lane/'result'
    log=read(out/'run.log')
    require('REPLAY_OK' in log and '[ERROR' not in log,'incomplete independent STA')
    sta=timing(read(d/'run.log').split('MERIDIAN STA')[-1])
    for mode,op,tag in [('max','setup','max'),('min','hold','min')]:
        require(last(log,f'worst slack {mode} '+r'(\S+)')==sta[op+'_ns'] and
                last(log,f'tns {tag} '+r'(\S+)')==sta[op+'_tns_ns'],'independent timing mismatch')
    act=read(out/'activity.rpt')
    mapped=last(act,r'^saif\s+(\d+)',int)
    miss=last(act,r'^unannotated\s+(\d+)',int) or 0
    absent=set()
    if 'Unannotated pins:' in act:
        absent={row.strip() for row in act.split('Unannotated pins:')[-1].splitlines() if row.strip()}
    unused=set()
    for cell,inst,pins in re.findall(r'(?m)^\s*(\w+)\s+(\S+)\s*\(([^;]*)\)\s*;',read(d/'final.v')):
        if cell.startswith(('INV_', 'BUF_', 'CLKBUF_', 'DFF')):
            for pin in (['QN','Q'] if cell.startswith('DFF') else ['ZN'] if cell.startswith('INV_') else ['Z']):
                if '.'+pin+'(' not in pins: unused.add(inst+'/'+pin)
    require(mapped==meta['ports']+meta['cell_pins'] and meta['nets']==source['nets'],'activity coverage mismatch')
    require(len(absent)==miss and absent==unused,'unexplained missing pin activity')
    power=last(read(out/'workload.rpt'),r'^Total\s+(\S+)\s+(\S+)\s+(\S+)\s+(\S+)',lambda vals:[1000*float(x) for x in vals])
    require(power and min(power)>0,'missing SAIF power')
    power_names=('internal_mW','switching_mW','leakage_mW','total_mW')
    record=dict(core=r.name,**dict(zip(power_names,power)),cycles=source['cycles'],commits=len(commits),
                energy_nJ=power[-1]*5*source['cycles']/1000,period_ns=5,
                mapped=mapped,unused_outputs=miss,**meta,sta=sta,netlist_sha256=sha(d/'final.v'),
                spef_sha256=sha(d/'final.spef'),pin_saif_sha256=hashes['post.saif'],
                electrical=changes(r,d,out/'pinpoint.rpt'))
    save(r/'native45/activity-power.json',record)
    print(record,flush=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('core',choices=CORES)
    p.add_argument('--out',type=Path,default=DEFAULT)
    p.add_argument('--vm-root',type=Path)
    p.add_argument('--verify-only',action='store_true')
    args=p.parse_args()
    r=args.out.resolve()/args.core
    manifest(r)
    base=active_route(r/'native45')
    d,=[x for x in base.glob('result*') if x.is_dir() and 'MERIDIAN DONE' in read(x/'run.log')]
    lane=base/'pin_power'
    if not args.verify_only:
        require(not lane.exists(),'existing activity run, use --verify-only')
        subprocess.run([shutil.which('node') or 'node','activity.mjs',base,r,'final.v',d],cwd=ROOT/'native',check=True)
        subprocess.run([sys.executable,'-c','from pin_saif import expand_trace;import pathlib,sys;'
            'expand_trace(*map(pathlib.Path,sys.argv[1:]))',d,lane],cwd=ROOT/'native',check=True)
        if args.vm_root:
            subprocess.run([sys.executable,'-u','-c','import vmcheckpoint,sys;vmcheckpoint.route(sys.argv[1],2,save=False)',lane],
                           cwd=args.vm_root,check=True)
        else:
            sys.path.insert(0,str(ROOT/'native'))
            from vm import local_run
            local_run(lane)
    verify(r,d,lane)

if __name__=='__main__': main()
