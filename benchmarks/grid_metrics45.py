"""Validate the PDNSim report and resolve VDD, VSS and current hotspots."""
from compare45 import ROOT, CORES, js, sha, save, require
from collections import defaultdict
from pathlib import Path
from math import isclose,ceil,isfinite
import csv,re,argparse

def p99(values):
    return sorted(values)[ceil(.99*len(values))-1]

def widths(path):
    text=path.read_text()
    units=int(re.search(r'UNITS DISTANCE MICRONS (\d+)',text)[1])
    nets=text.split('SPECIALNETS ')[1].split('END SPECIALNETS')[0]
    res={}
    for k,v in re.findall(r'(metal\d+) (\d+) \+ SHAPE',nets):
        if int(v)==0:continue
        require(res.setdefault(k,int(v)/units)==int(v)/units,'multiple PDN widths')
    return res

def rail(d,name,log,width):
    require('All shapes on net '+name+' are connected.' in log,'supply disconnected')
    part=log.split('AUDIT45 '+name+' ')[1].split('AUDIT45 ')[0]
    def field(title):
        return float(re.search(r'^'+title+r'\s*:\s*(\S+)',part,re.M)[1])
    drops={}; locations={}
    with (d/(name+'.volt')).open() as f:
        rows=csv.reader(f);next(rows)
        for inst,terminal,layer,x,y,v in rows:
            require(terminal==name and inst not in drops and isfinite(float(v)),'bad voltage row')
            drops[inst]=round((1.1-float(v) if name=='VDD' else float(v))*1000,6)
            locations[inst]=[float(x),float(y)]
    amps=defaultdict(list);peak={}
    with (d/(name+'.em')).open() as f:
        rows=csv.reader(f);next(rows)
        for a,x,y,b,u,v,raw in rows:
            val=abs(float(raw))*1e6
            require(isfinite(val),'bad current')
            k=a+'-'+b
            amps[k].append(val)
            if k not in peak or val>peak[k]['max_uA']:
                peak[k]=dict(max_uA=val,from_um=[float(x),float(y)],to_um=[float(u),float(v)])
    for k,data in peak.items():
        a,b=k.split('-')
        data.update(branches=len(amps[k]),p99_uA=p99(amps[k]))
        if a==b:
            data['width_um']=width[a]
            data['max_uA_per_um']=data['max_uA']/width[a]
    currents=[i for group in amps.values() for i in group]
    require(len(currents)==field('Number of resistors') and
            isclose(max(currents),field('Maximum current')*1e6,rel_tol=.005),'current cross-check')
    require(isclose(max(drops.values()),field('Worstcase IR drop')*1000,rel_tol=.006),'drop cross-check')
    worst=max(drops,key=drops.get)
    return dict(connected=True,terminals=len(drops),worst_drop_mV=drops[worst],worst_instance=worst,
                worst_xy_um=locations[worst],p99_drop_mV=p99(drops.values()),branches=len(currents),
                max_uA=max(currents),p99_uA=p99(currents),peak_by_layer=peak),drops,locations

def collect(r,grid):
    d=grid/'result'
    log=(d/'run.log').read_text()
    require('AUDIT45 DONE' in log and not re.search('FAILED|ERROR',log),'incomplete OpenROAD')
    a=js(r/'native45/activity-power.json')
    src=js(grid/'source.json')
    require(src['netlist']==a['netlist_sha256'] and src['inputs']['post.saif']==a['pin_saif_sha256']
            and src['inputs']['final.spef']==a['spef_sha256'] and src['core']==r.name,'source mismatch')
    for name,h in src['inputs'].items():require(sha(grid/'input'/name)==h,name)
    power=float(re.search(r'^Total\s+\S+\s+\S+\s+\S+\s+(\S+)',log,re.M)[1])*1000
    require(isclose(power,a['total_mW'],rel_tol=1e-6) and f"Annotated {a['mapped']} pin activities." in log,'different SAIF power')
    for k,term in [('max','setup_ns'),('min','hold_ns')]:
        require(abs(float(re.search('worst slack '+k+r' (\S+)',log)[1])-a['sta'][term])<=1e-6,'different timing')
    route=r/'native45'/js(r/'native45/checks.json')['directory']
    width=widths(route/'final.def')
    info=dict(core=r.name,source=src,method='OpenROAD PDNSim FULL, static SAIF at 1.1 V, 25 C',power_mW=power,
              signoff_em=False,limits='no qualified metal/via EM limits',files={p.name:sha(p) for p in d.glob('*') if p.is_file()})
    info['VDD'],supply,pos=rail(d,'VDD',log,width)
    info['VSS'],ground,_=rail(d,'VSS',log,width)
    require(supply.keys()==ground.keys(),'unpaired terminals')
    loss={k:round(v+ground[k],6) for k,v in supply.items() if not k.startswith('FILLER_')}
    require(len(loss)==a['cells'],'unmatched instances')
    hot=sorted(loss,key=loss.get,reverse=True)[:10]
    info['paired']=dict(cells=len(loss),min_effective_V=round(1.1-loss[hot[0]]/1000,9),
                        max_loss_mV=loss[hot[0]],max_loss_pct=loss[hot[0]]/11,p99_loss_mV=p99(loss.values()),
                        top=[dict(instance=k,vdd_xy_um=pos[k],vdd_drop_mV=supply[k],
                                  vss_rise_mV=ground[k],total_mV=loss[k]) for k in hot])
    save(grid/'metrics.json',info)
    print(r.name,info['paired']['top'][0],info['paired']['p99_loss_mV'],power,flush=True)
    return info

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('core',choices=CORES)
    p.add_argument('--experiment',default='ibex_compare')
    p.add_argument('--work',type=Path,required=True)
    a=p.parse_args()
    collect(ROOT/'results'/a.experiment/a.core,a.work)
