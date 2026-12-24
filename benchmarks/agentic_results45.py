"""Collect matched post-route experiments, never substitute a screening estimate for OpenSTA."""
import argparse,csv,sys,re,shutil,gzip,statistics
from pathlib import Path
from collections import Counter
from compare45 import ROOT,CORES,require,read,js,sha,save,timing,last
from activity45 import electrical
from post45 import route_coverage
from agentic45 import source
sys.path.insert(0,str(ROOT/'native'))
from miss import annotation_audit

def def_area(path,lef):
    text=read(path)
    size={m:float(x)*float(y) for m,x,y in re.findall(r'(?ms)^MACRO (\w+).*?SIZE (\S+) BY (\S+) ;',read(lef))}
    block=text.split('\nCOMPONENTS ')[1].split('END COMPONENTS')[0]
    masters=dict(re.findall(r'(?m)^\s*-\s+(\S+)\s+(\S+)',block))
    require(len(masters)==int(block.split()[0]),'component count')
    n=Counter(masters.values())
    area=lambda filt:round(sum(size[m]*count for m,count in n.items() if filt(m)),3)
    active=area(lambda m:not m.startswith(('TAPCELL','FILLCELL')))
    tap=area(lambda m:m.startswith('TAPCELL'))
    return dict(active_um2=active,tap_um2=tap,with_taps_um2=round(active+tap,3)),masters

def check_connections(p,masters):
    gates={};nets={};ports=set()
    for cell,i,body in re.findall(r'(?m)^\s*(\w+)\s+(\S+)\s*\(([^;]*)\)\s*;',read(p/'final.v')):
        if cell=='module':continue
        require(i not in gates and masters[i]==cell,'cell mismatch')
        gates[i]=cell
        for pin,net in re.findall(r'\.(\w+)\s*\(([^)]+)\)',body):
            require((i,pin) not in nets,'duplicate pin')
            nets[i,pin]=net.strip()
    require({i:m for i,m in masters.items() if not m.startswith(('TAPCELL','FILLCELL'))}==gates,'instance set')
    block=read(p/'final.def').split('\nNETS ')[1].split('END NETS')[0]
    for row in block.split(';')[1:]:
        if not row.strip():continue
        name=row.split()[1]
        for i,pin in re.findall(r'\(\s*(\S+)\s+(\S+)\s*\)',row.split('+')[0]):
            if i=='PIN':
                require(pin==name and pin not in ports,'port')
                ports.add(pin)
            else:require(nets.pop((i,pin))==name,'net mismatch')
    require(not nets and len(ports)==76,'DEF connectivity')
    return len(gates)

def limits(r):
    tab=electrical(r/'pinpoint.rpt')
    counts=Counter(k.split()[-1]for k,p in tab)
    return {k:counts[k]for k in ('capacitance','slew','fanout')}

def correlation(p,reported,fast):
    """Join exact driver identifiers. Never compare counts alone."""
    drivers={}
    for line in read(p/'best.layout').splitlines():
        if not line.startswith('N '):continue
        _,name,_,inst,pin,*_=line.split()
        if inst=='PIN':continue
        require((inst,pin) not in drivers,'duplicate net driver')
        drivers[inst,pin]=name
    with (p/'before.time').open() as stream:
        approx={r['net']:r for r in csv.DictReader(stream,delimiter='\t')}
    tab=electrical(reported)
    summary={}
    for category,field,key in [('max capacitance','cap_ff','cap'),('max slew','slew','slew')]:
        matches=[];missed=[];ratios=[]
        for (kind,pin),values in tab.items():
            if kind!=category:continue
            net=drivers.get(tuple(pin.rsplit('/',1)))
            if net not in approx:
                missed.append(pin)
                continue
            value=float(approx[net][field])
            if value>0:ratios.append(values['actual']/value)
            if value>values['limit']:matches.append(pin)
            else:missed.append(pin)
        summary[key]=dict(screen=fast[key],independent=len(matches)+len(missed),overlap=len(matches),
                          missed=missed,median_actual_over_estimate=statistics.median(ratios) if ratios else None)
    return summary

def independent(p,a):
    r=a/'result'
    log=read(r/'run.log')
    if 'MERIDIAN DONE' not in log:return None
    inputs=js(a/'inputs.json')
    require(inputs['netlist']==sha(p/'final.v') and inputs['design.def']==sha(p/'final.def'),'wrong audit')
    for k,v in inputs.items():
        if k!='netlist':require(sha(a/'input'/k)==v,'changed input '+k)
    require('ROUTED 1' in log and '[ERROR' not in log and 'OPTIONAL FAILED' not in log,'audit errors')
    require(timing(log) and 'RCX-' in log,'missing RCX/STA')
    meta=js(a/'mapped.json')
    act=read(r/'activity.rpt')
    mapped=last(act,r'^saif\s+(\d+)',int)
    miss=last(act,r'^unannotated\s+(\d+)',int) or 0
    absent=set()
    if 'Unannotated pins:' in act:
        absent={s.strip() for s in act.split('Unannotated pins:')[-1].splitlines() if s.strip()}
    unused=set()
    for cell,inst,pins in re.findall(r'(?m)^\s*(\w+)\s+(\S+)\s*\(([^;]*)\)\s*;',read(p/'final.v')):
        if cell.startswith(('INV_','BUF_','CLKBUF_','DFF')):
            for pin in (['QN','Q'] if cell.startswith('DFF')else ['ZN']if cell.startswith('INV_')else ['Z']):
                if '.'+pin+'(' not in pins:unused.add(inst+'/'+pin)
    require(meta['ports']+meta['cell_pins']==mapped and miss==len(absent) and absent==unused,'incomplete pin activity')
    if not (r/'final.v').exists():shutil.copyfile(p/'final.v',r/'final.v')
    audit=annotation_audit(r)
    require(audit['passed'],str(audit))
    pw=last(read(r/'workload.rpt'),r'^Total\s+(\S+)\s+(\S+)\s+(\S+)\s+(\S+)',lambda vals:[1000*float(x)for x in vals])
    require(pw and min(pw)>0,'SAIF power')
    cycles=js(p/'activity.json')['cycles']
    return dict(**timing(log),**limits(r),mapped=mapped,unused=miss,rc=audit,
        total_mW=pw[3],internal_mW=pw[0],switching_mW=pw[1],leakage_mW=pw[2],energy_nJ=pw[3]*.005*cycles,
        spef_sha256=sha(r/'final.spef'),sta_input=sha(a/'inputs.json'),def_after_fill=sha(r/'final.def'))

def capture(p,d,files):
    d.mkdir(exist_ok=True,parents=True)
    for name in files.split():
        if not (p/name).exists():continue
        (d/name).parent.mkdir(exist_ok=True,parents=True)
        shutil.copyfile(p/name,d/name)

def summarize(root,out,tag,archive=False):
    rows=[]
    for c in CORES:
        base=source(c,1)
        ref=base/'native45'
        ck=js(ref/'checks.json')
        pw=js(ref/'activity-power.json')
        r=ref/ck['directory']
        lef=ref/'input/macro.mod.lef'
        area,_=def_area(r/'final.def',lef)
        require(abs(area['active_um2']-pw['sta']['area_um2'])<1,'baseline area')
        batch=js(base/'flow/results/Abin/batch.json')
        rows.append(dict(core=c,banks=1,flow='OpenROAD',**area,cycles=pw['cycles'],commits=pw['commits'],
              independent=dict(**pw['sta'],**limits(r.parent/'pin_power/result'),total_mW=pw['total_mW'],
                               energy_nJ=pw['energy_nJ']),filled_drc=ck['gds_drc'],lvs=ck['lvs']['passed']))
        for b in [1,4]:
            parent=root/c/('bank'+str(b))
            prov=js(parent/'provenance.json')
            for name in dict.fromkeys(('pnr','eco','leaneco','trim',tag)):
                p=parent/name
                if not all((p/f).exists() for f in ['completed.json','cec/result.json','activity.json','commits.json']):continue
                meta=js(p/'completed.json')
                proof=js(p/'cec/result.json')
                require(proof['source']==sha(parent/'gold.v')==prov['gold'] and
                    proof['mapped']==meta['netlist']==sha(p/'final.v') and proof['proved'],'proof identity')
                require(meta['def_sha']==sha(p/'final.def')==js(p/'screen.json')['def_sha'],'DEF identity')
                activity=js(p/'activity.json')
                commits=js(p/'commits.json')
                require(len(commits)==55 and commits==[dict(index=i,cycle=x['cycles'],value=x['gold']) for i,x in enumerate(batch)],'replay mismatch')
                require(activity['cycles']==pw['cycles'] and activity['regs']==proof['flops'],'cycle/state mismatch')
                area,masters=def_area(p/'final.def',lef)
                require(check_connections(p,masters)==activity['logic']+activity['regs'],'connectivity')
                routes=route_coverage(p)
                require(routes['passed'],'unrouted nets')
                checks=js(p/'screen.json')
                with (p/'before.tsv').open() as f:slacks=list(csv.DictReader(f,delimiter='\t'))
                screen={k+'_ns':min(float(s['slack_ns']) for s in slacks if s['check']==k) for k in ('setup','hold')}
                screen.update({k:checks[k] for k in ('cap','slew')})
                a=p/'audit'
                result=independent(p,a)
                v=a/'result'
                obj=dict(core=c,banks=b,flow=name,**area,cycles=activity['cycles'],commits=len(commits),
                        cec_outputs=proof['compared_bits'],flops=proof['flops'],screen=screen,route=routes,
                        def_sha=meta['def_sha'],independent=result)
                if result:obj['screen_vs_sta']=correlation(p,v/'pinpoint.rpt',screen)
                if (p/'edits.json').exists():
                    obj['edits']={k:v for k,v in js(p/'edits.json').items() if k!='changes'}
                if (p/'final.drc.json').exists():obj['before_fill_drc']=js(p/'final.drc.json')
                if (p/'final.antenna.json').exists():obj['before_fill_antenna']=js(p/'final.antenna.json')
                if (v/'final.drc.json').exists():obj['filled_drc']=js(v/'final.drc.json')
                if (v/'lvs.json').exists():obj['lvs']=js(v/'lvs.json')['passed']
                d=out/c/parent.name/name
                capture(parent,d.parent,'provenance.json')
                capture(p,d,'final.drc.json final.antenna.json final.antenna.lyrdb')
                if (p/'final.lyrdb').exists():
                    (d/'final.lyrdb.gz').write_bytes(gzip.compress((p/'final.lyrdb').read_bytes(),mtime=0))
                capture(p,d,'screen.json completed.json edits.json commits.json activity.json cec/cec.log cec/result.json route.1.log route.eco.log route.retry.log route.long.log route_flags.json')
                capture(a,d/'audit','mapped.json inputs.json input/run.tcl')
                if result:capture(v,d/'audit','run.log annotation.json pinpoint.rpt min.rpt max.rpt workload.rpt activity.rpt check_setup.rpt lvs.json final.drc.json final.geometry.json gds-audit.json')
                if archive:
                    for file in ('final.def','final.v','best.layout'):
                        archive_file(p/file,d/(file+'.gz'))
                    if name=='pnr' and b==1:archive_file(p/'before.time',d/'before.time.gz')
                    if result and 'lvs' in obj and 'filled_drc' in obj:
                        archive_file(v/'final.lyrdb',d/'audit/final.lyrdb.gz')
                        if (c,b,name) in {('ibex',1,'trim'),('picorv32',1,'leaneco'),
                                         ('ibex',4,'eco'),('picorv32',4,'cellfix')}:
                            artifacts={}
                            for f in ['final.gds','final.spef','final.cdl','final.def']:
                                archive_file(v/f,d/'audit'/(f+'.gz'))
                                artifacts[f]=sha(v/f)
                            archive_file(a/'input/post.saif',d/'audit/post.saif.gz')
                            save(d/'audit/outputs.json',artifacts|{'post.saif':sha(a/'input/post.saif')})
                rows.append(obj)
                print(c,b,name,area['active_um2'],screen,'STA',None if not result else (result['total_mW'],result['capacitance'],result['slew']),flush=True)
    save(out/'comparison.json',rows)
    write_csv(out/'comparison.csv',rows)
    matrix(out,rows)
    return rows

def matrix(out,rows):
    lines=['# 双核布线对照的原始记录','',
           '[分析报告](../../docs/agentic45.md) · [复核方法](../../docs/agentic45-reproduction.md) · [CSV](comparison.csv) · [JSON](comparison.json)','',
           '面积为含井接触的 OpenROAD 报告值，单位 µm²。功耗为相同工作负载执行窗口的估算值。空项表示缺少独立检查结果。','',
           '| 核 | 分区数 | 实现及证据 | 面积 | 功耗 mW | 能耗 nJ | 建立 / 保持 ns | 电容 / 转换 / 扇出 | 天线 / 其他 DRC | LVS |',
           '|---|---:|---|---:|---:|---:|---:|---:|---:|---|']
    for row in rows:
        c,b,n=row['core'],row['banks'],row['flow']
        a=row['independent']
        link=f'[{n}]({c}/bank{b}/{n}/)' if n!='OpenROAD' else f'[OpenROAD](../ibex_compare/{c}/native45/)'
        values=['—']*5
        if a:
            values=[f"{a['area_um2']:.0f}",f"{a['total_mW']:.5f}",f"{a['energy_nJ']:.2f}",
                    f"{a['setup_ns']:+.6f} / {a['hold_ns']:+.6f}",f"{a['capacitance']} / {a['slew']} / {a['fanout']}"]
        drc='—'
        if 'filled_drc' in row:
            marks=row['filled_drc']
            ant=sum(v for k,v in marks['errors'].items() if 'ANTENNA' in k)
            drc=f"{ant} / {marks['total']-ant}"
        lvs={None:'—',True:'通过',False:'未通过'}[row.get('lvs')]
        lines.append('| '+' | '.join([c,str(b),link,*values,drc,lvs])+' |')
    (out/'README.md').write_bytes(('\n'.join(lines)+'\n').encode())

def write_csv(path,rows):
    fields=('core banks flow commits cycles area_um2 active_um2 tap_um2 setup_ns hold_ns '
            'setup_tns_ns hold_tns_ns total_mW energy_nJ capacitance slew fanout '
            'before_fill_antenna_marks filled_antenna_marks filled_other_marks '
            'lvs screen_cap screen_slew cec_outputs').split()
    with path.open('w',encoding='utf-8-sig',newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=fields,extrasaction='ignore')
        writer.writeheader()
        for row in rows:
            record={**row,**(row.get('independent') or {})}
            if 'screen' in row:
                record.update(screen_cap=row['screen']['cap'],screen_slew=row['screen']['slew'])
            for scope,key in [('before_fill','before_fill_antenna'),('before_fill','before_fill_drc'),('filled','filled_drc')]:
                if key not in row:continue
                marks=row[key]
                ant=sum(n for k,n in marks['errors'].items() if 'ANTENNA' in k)
                record[scope+'_antenna_marks']=ant
                if scope=='filled':record['filled_other_marks']=marks['total']-ant
            writer.writerow(record)

def archive_file(src,dest):
    fingerprint=sha(src)
    if not dest.exists() or sha_gz(dest)!=fingerprint:
        dest.write_bytes(gzip.compress(src.read_bytes(),compresslevel=5,mtime=0))
    require(sha_gz(dest)==fingerprint,'archive mismatch')

def sha_gz(path):
    import hashlib
    with gzip.open(path,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--work',type=Path,required=True)
    p.add_argument('--out',type=Path,default=ROOT/'results/agentic45')
    p.add_argument('--tag',default='cellfix')
    p.add_argument('--archive',action='store_true')
    a=p.parse_args()
    summarize(a.work.resolve(),a.out.resolve(),a.tag,a.archive)
