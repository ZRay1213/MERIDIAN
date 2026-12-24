"""Replay decisions on training metrics, then evaluate the frozen choices on test frames."""
from collect import cases
from controls import frozen_program
from joint import *
from statistics import geometric_mean as gm
import csv,itertools
def table(f,rows):
    with f.open('w',newline='') as s:
        writer=csv.DictWriter(s,fieldnames=list(dict.fromkeys(k for item in rows for k in item)),lineterminator='\n')
        writer.writeheader();writer.writerows(rows)
def changes(x,y):return 100*(x/y-1)
def pairtest(ratios):
    logs=list(map(math.log,ratios));t=abs(sum(logs))
    return sum(abs(sum(a*b for a,b in zip(s,logs)))>=t-1e-12 for s in itertools.product((-1,1),repeat=len(logs)))/(2**len(logs))
def source(q,name,rows,tr):
    if name in old_names(q):return gen(q).generate(q,name),{}
    if name in ('new_default','legacy_retuned'):
        orig=next(t['source']for t in tr['cross'] if t['name']==name)
        return source(q,orig,rows,tr)
    return derived(q,rows[name]['proposal']['genes'])
def replay(q,ds):
    rows=ds['rows'];tr=ds['traces'];legacy=old_names(q);base=rows['baseline']['metrics']
    assert base['feasible']
    arms=['guided']+['rand'+str(s)for s in P['random_seeds']]
    for key,item in rows.items():
        m=item['metrics']
        if 'failure' in item:
            assert not m['feasible']
            continue
        rtl,cert=source(q,key,rows,tr)
        assert hashlib.sha256(rtl.encode()).hexdigest()==m['rtl_sha']==item['proof']['sha256'],key
        assert m['feasible']==all(m['checks'].values())
        assert item['layout']['drc']==0 and item['layout']['connectivity']
        assert all(m[k]==base[k]for k in ('pin_sha','sdc_sha','side','cycles','outputs'))
        knobs=item['physical']
        geo=geometry_from_baseline(base)
        assert m['sdc_sha']==sha(BASE/'clock.sdc')
        assert m['route_sha']==hashlib.sha256(render(geo,knobs).encode()).hexdigest()
    for arm in arms+['frozen']:
        hist=tr[arm]
        if arm=='frozen':hist=[tr['guided'][0]]+hist
        assert len(hist)==P['trials_including_baseline']
        for i,r in enumerate(hist):
            name=r['name'];row=rows[name];m=row['metrics']
            assert all(r['metrics'][k]==v for k,v in filtered(m).items())
            assert not any(k.startswith('test_')for k in r['metrics'])
            if 'failure' not in row:assert r['metrics']['wire_excess']==row['wire']['def_um']/row['wire']['fixed_um']-1
            assert r['score']==cost(m,base)
            if i:
                assert name==arm+'_'+str(i)
                g,why=frozen_program(q,hist[0]['metrics'])[i-1] if arm=='frozen' else plan(q['op'],arm,hist[:i])
                assert g==r['genes']==row['proposal']['genes'] and why==r['reason']==row['proposal']['reason']
                assert physical_settings(g)==row['proposal']['knobs']
                if arm!='frozen':assert choose(hist[:i+1])['name']==r['incumbent']
    def win(keys):
        return min((k for k in keys if rows[k]['metrics']['feasible']),key=lambda k:cost(rows[k]['metrics'],base))
    winners={'legacy':win(legacy)}
    for arm in arms+['frozen']:
        winners[arm]=win(['baseline']+[r['name']for r in tr[arm] if r['name']!='baseline'])
    for row in tr['cross']:
        name=row['name'];src=row['source'];x=rows[name]
        if 'failure' not in x:assert x['fingerprint']==rows[src]['fingerprint']
        if name=='new_default':assert x['physical']==rows['baseline']['physical']
        if name=='legacy_retuned':assert src==winners['legacy']
    return winners

def geometry_from_baseline(b):
    side=b['side']
    op=.14*max(8,int((side-9)/32/.14));ip=.14*max(12,int((side-14)/9/.14))
    return dict(SIDE=side,CX=side-3.04,CY=side-2.8,CLK=round((side/2-.095)/.19)*.19+.095,
                I0=7.07,IP=ip,O0=4.55,OP=op,OV=4.55+32*op)

def render(geom,knobs):
    script=(BASE/'route.tcl').read_text()
    script=script.replace('density 0.60',f'density {knobs[0]:.2f}').replace('metal2-metal3 0.30',f'metal2-metal3 {knobs[1]:.2f}')
    for name,val in geom.items():script=script.replace('@'+name+'@',str(round(val,4)))
    return script

def case_report(case,out):
    task=read(BASE/'heldout'/(case+'.json'))
    ds=read(out/(case+'.json'));rows=ds['rows'];tr=ds['traces']
    winners=replay(task,ds)
    old=old_names(task);known={rows[k]['fingerprint']for k in old}
    b=rows['baseline']['metrics']
    def measure_key(k,test=True):return cost(rows[k]['metrics'],b,test)
    def at(k):return measure_key(winners[k])
    rnd=[at('rand'+str(s)) for s in P['random_seeds']]
    g=at('guided');o=at('legacy');rv=gm(rnd)
    z=dict(case=case,op=task['op'],legacy=winners['legacy'],guided=winners['guided'],legacy_test=o,guided_test=g,
           random_test=rv,random_min=min(rnd),random_max=max(rnd),frozen_test=at('frozen'),
           vs_random_pct=changes(g,rv),vs_legacy_pct=changes(g,o),vs_frozen_pct=changes(g,at('frozen')),
           guided_is_new=rows[winners['guided']]['fingerprint']not in known)
    for seed,val in zip(P['random_seeds'],rnd):
        key='rand'+str(seed);z[key]=val;z[key+'_winner']=winners[key]
    for kind in ('guided','legacy','frozen'):
        k=winners[kind];m=rows[k]['metrics'];z[kind+'_train']=measure_key(k,False)
        for field in ('area','test_energy','max_mhz','period','wire'):z[kind+'_'+field]=m[field]
    z['cross_source']=tr['cross'][0]['source']
    for k in ('new_default','legacy_retuned'):z[k]=measure_key(k)
    tests=[];records=[]
    for k,v in rows.items():
        m=v['metrics']
        arm='legacy' if k in old else 'cross' if k in ('new_default','legacy_retuned') else k.rsplit('_',1)[0]
        row=dict(case=case,arm=arm,key=k,selected=winners.get(arm)==k,train=measure_key(k,False),test=measure_key(k),feasible=m['feasible'],
                 reason=','.join(s for s,v in m['checks'].items()if not v),genes='-'.join(map(str,v['proposal']['genes'])) if v.get('proposal')else '',
                 fingerprint=v.get('fingerprint'),novel=(v['fingerprint'] not in known) if 'fingerprint'in v else None)
        for field in ('area','energy','test_energy','power','test_power','max_mhz','period','hold','wire','vias','dff','cycles','outputs','gate_valid'):
            row[field]=m.get(field)
        tests.append(row)
    if winners['guided']!='baseline':
        k=winners['guided'];rtl,cert=source(task,k,rows,tr)
        f=out/'selected';f.mkdir(exist_ok=True)
        (f/(case+'.sv')).write_text(rtl)
        save(f/(case+'.json'),dict(name=k,certificate=cert,proposal=rows[k]['proposal']))
    return z,tests

def main(out):
    if not __debug__:raise RuntimeError('assertions required')
    for line in (BASE/'frozen.sha256').read_text().splitlines():
        h,path=line.split();assert sha(BASE/path)==h,path
    summary=[];designs=[]
    for k in cases():
        z,table_rows=case_report(k,out)
        summary.append(z);designs.extend(table_rows)
        print(k,z['legacy'],z['guided'],'vs random %.2f vs legacy %.2f vs frozen %.2f'%(z['vs_random_pct'],z['vs_legacy_pct'],z['vs_frozen_pct']))
    table(out/'summary.csv',summary);table(out/'trials.csv',designs)
    agg={}
    for family in ['all','fir','matmul']:
        subset=[z for z in summary if family=='all' or z['op']==family]
        pairs={}
        for k in ('legacy','random','frozen'):
            ratios=[z['guided_test']/z[k+'_test']for z in subset]
            pairs[k]=dict(pct=changes(gm(ratios),1),wins=sum(r<1 for r in ratios),ties=sum(r==1 for r in ratios),paired_sign_flip_p=pairtest(ratios))
        agg[family]=pairs
    gen=[r for r in designs if r['arm']=='guided']
    agg['counts']=dict(total=len(designs),feasible=sum(r['feasible'] for r in designs),gate_outputs=sum(r['gate_valid'] or 0 for r in designs),
        guided=len(gen),novel=sum(bool(r['novel'])for r in gen),unique_guided=len(set((r['case'],r['fingerprint'])for r in gen if r['fingerprint'])),
        guided_chosen_novel=sum(z['guided_is_new'] for z in summary))
    save(out/'aggregate.json',agg);print(json.dumps(agg))
if __name__=='__main__':main(Path(sys.argv[1]) if len(sys.argv)>1 else BASE/'evidence')
