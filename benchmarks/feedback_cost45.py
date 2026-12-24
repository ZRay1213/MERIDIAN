"""Attribute elapsed intervals from explicit stage markers. Never sum parallel
job durations to estimate human waiting time or call nonzero exits wasted time.
"""
import argparse, csv, re, statistics
from pathlib import Path
from compare45 import ROOT,CORES,read,save,js,require
from agentic45 import source

def clocks(path):
    marks={k:int(v)for k,v in re.findall(r'(?m)^MERIDIAN ([A-Z]+) (\d+)',read(path))}
    if 'DONE' not in marks:return {}
    keys=['DRT','FILL','RCX','STA','DONE'] if 'DRT' in marks else ['LOAD','RCX','STA']+(['CHECKS','EXPORT'] if 'CHECKS' in marks else [])+['DONE']
    require(all(k in marks for k in keys),path.name+' timing markers')
    pairs=list(zip(keys,keys[1:]))
    require(all(marks[a]<=marks[b]for a,b in pairs),'guest clock order')
    return {('sta_through_done' if (a,b)==('STA','DONE')else a.lower())+'_s':marks[b]-marks[a] for a,b in pairs}|dict(guest_total_s=marks[keys[-1]]-marks[keys[0]])

def physical(d):
    out={}
    if (d/'lvs.log').exists():
        match=re.search(r'\} ([0-9.]+)\s*$',read(d/'lvs.log'))
        if match:out['lvs_s']=float(match[1])
    for name in ('merge.log','drc.log'):
        if not (d/name).is_file():continue
        text=read(d/name)
        m=re.findall(r'([\d.]+)s Total violations:',text)
        if m:out['deck_s']=float(m[-1])
    return out

def collect(apr,eco):
    rows=[]
    for c in CORES:
        r=source(c,1)/'native45'
        f=r/js(r/'checks.json')['directory']/'run.log'
        rows.append(dict(case=c+'/openroad/original',**clocks(f)))
        for p in list((apr/c).glob('bank*/*'))+list((eco/c).glob('*')):
            a=p/'audit'
            if not (a/'console.log').is_file():continue
            spans=clocks(a/'console.log')
            if not spans:continue
            fields={}
            for name,k in [('completed.json','solver_s'),('edits.json','patch_s')]:
                if (p/name).is_file()and 'seconds' in js(p/name):fields[k]=js(p/name)['seconds']
            rows.append(dict(case=p.relative_to(apr if apr in p.parents else eco).as_posix(),**fields,**spans,**physical(a/'result')))
    return rows

def report(rows,d):
    d.mkdir(parents=True,exist_ok=True)
    with (d/'timings.csv').open('w',newline='',encoding='utf8')as f:
        writer=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for r in rows for k in r)))
        writer.writeheader();writer.writerows(rows)
    v5=[r for r in rows if '/bank' in r['case']]
    summary={}
    for k in ['solver_s','load_s','rcx_s','sta_s','checks_s','export_s','guest_total_s','deck_s','lvs_s']:
        vals=[r[k]for r in v5 if k in r]
        if vals:summary[k]=dict(n=len(vals),median=round(statistics.median(vals),2),maximum=round(max(vals),2))
    save(d/'v5-stage-summary.json',summary)
    print(summary)

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--apr',type=Path,required=True)
    parser.add_argument('--eco',type=Path,required=True)
    parser.add_argument('--out',type=Path,default=ROOT/'results/openroad_local45')
    args=parser.parse_args()
    report(collect(args.apr,args.eco),args.out)
