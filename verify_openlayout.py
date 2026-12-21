"""Offline audit of measured rows. No OpenROAD or third-party packages required."""
from pathlib import Path
from zipfile import ZipFile
import hashlib,json,csv,re
def sha(data):return hashlib.sha256(data).hexdigest()
def read(f):return json.loads(f.read_bytes())
def check(value,message):
    if not value:raise ValueError(message)

def cap_pins(file,kind='capacitance'):
    report=file.read_text()
    blocks=re.split(r'(?m)^max (\w+)\s*$',report)
    check(not blocks[0].strip() and set(blocks[1::2])<={'slew','capacitance'},str(file))
    s='\n'.join(chunk for key,chunk in zip(blocks[1::2],blocks[2::2])if kind==key)
    a=re.findall(r'(?m)^(\w+/\w+)\s+([\d.]+)\s+([\d.]+)\s+(-[\d.]+)\s+\(VIOLATED\)',s)
    check(len(a)==s.count('VIOLATED'),str(file))
    return {p:{'limit':float(l),'cap'if kind=='capacitance'else'slew':float(c),'slack':float(t)}for p,l,c,t in a}

def audit_soc(src,files,row):
    k=row['key']
    ref=src/k/'olresume/result'
    before=cap_pins(src/k/'olgrt/result/olgrt.limits.rpt')
    after=cap_pins(ref/'post.limits.rpt')
    c=read(src/k/'correlation.json')
    check(c['by_pin']=={p:dict(estimated=before.get(p),extracted=after.get(p))for p in before.keys()|after.keys()},k+' pins')
    check((c['pre'],c['post'],c['tp'],c['missed'],c['disappeared'])==(len(before),len(after),len(before.keys()&after.keys()),len(after.keys()-before.keys()),len(before.keys()-after.keys())),k+' correlation')
    slew=cap_pins(ref/'post.limits.rpt','slew')
    check(slew==c.get('slew_ns',{}) and len(slew)==row['max_slew'] and len(after)==row['max_cap'],k+' typed limits')
    check(len(after)+len(slew)==row['limits'] and sum(c['classes'].values())==len(after),k+' measured limits')
    m=read(ref/'metrics.json')
    check(m==read(ref.parent/'measured.json') and m['annotation']==read(ref/'annotation.json'),k+' annotation')
    check(m['annotation']['raw']==m['annotation']['no_receiver']+m['annotation']['absent_output'] and m['annotation']['unresolved']==m['annotation']['partial']==0,k+' unexpected SPEF gaps')
    log=(ref/'run.log').read_text()
    check([int(a)for a in re.findall(r'Number of violations = (\d+)',log)]==m['drt_steps'] and m['drt_steps'][-1]==row['drt'],k+' iterations')
    check(row['verified']==bool(row['drt']==row['drc']==row['limits']==row['antenna']==0 and row['lvs'] and row['cdl'] and row['supply'] and row['spef_nets']>0 and min(row['hold_ps'],row['setup_ps'])>=0 and row['delta_ps']<=.5),k+' qualification')
    gate=[(int(i),int(t),int(v,16))for i,t,v in re.findall(r'COMMIT (\d+) (\d+) (\w+)',(ref/'gate.log').read_text())]
    check(len(gate)==32 and gate==[(a['index'],a['cycle'],a['value']&0xffffffff)for a in read(ref/'commits.json')],k+' Icarus outputs and cycles')
    alias=read(ref/'alias_control.json')
    lv=read(ref/'lvs.json')
    check(lv['passed']==row['lvs'] and lv['missing']==lv['opens']==lv['shorts']==0 and lv['signal_instances']==alias['compared']==c['signal_instances'],k+' LVS')
    check(alias['after']==0 and alias['detected']>0 and alias['aliases']==len(read(ref/'cdl_v.json')['alias_map']),k+' swapped outputs')
    power=src/k/'pin_power'
    pin=read(power/'result/pin_power.json')
    ph=read(power/'input.json')
    prefix=k+'/pin_power/'
    for n in ['final.odb','final.spef']:
        check(ph[n]==files[k+'/olresume/result/'+n],prefix+n)
    check(ph['post.saif']==files[prefix+'input/post.saif'] and ph['net_saif']==files[k+'/olresume/result/post.saif'] and ph['netlist']==row['net_sha256'],prefix+'activity inputs')
    watts=float(re.search(r'(?m)^Total\s+\S+\s+\S+\s+\S+\s+(\S+)',(power/'result/workload.rpt').read_text())[1])
    check(watts*1000==pin['pin_mW']==row['pin_mW'] and row['pin_nJ']==row['pin_mW']*5*row['cycles']/1000,prefix+'power')
    check(pin['mapped']==row['direct_pins']==pin['cell_pins']+pin['ports'] and pin['unannotated']==row['unannotated_pins']==row['absent_output'],prefix+'coverage')
    check(pin['mapped']==int(re.search(r'Annotated (\d+) pin activities.',(power/'result/run.log').read_text())[1]),prefix+'log')
    check(row['spef_nets']+row['no_receiver']==row['extracted_nets'] and row['cycles']==sum(t for i,t,v in gate),k+' extraction')
    prev='olgrt'
    failures=after|slew
    for d in sorted((src/k).glob('post_eco*')):
        # A stopped exploratory round can retain its input and console log
        # without a completed ECO result. It is evidence of an unfinished
        # branch and is excluded from the measured audit.
        if not (d/'result/eco.json').is_file():
            continue
        r=d/'result'
        stage=k+'/'+d.name+'/'
        inp=read(d/'sha256.json')
        for n,h in read(d/'outputs.json').items():check(h==files[stage+'result/'+n],stage+n)
        check(inp['original.spef']==files[k+'/olresume/result/final.spef'] and inp['grt.odb']==files[k+'/'+prev+'/result/grt.odb'] and inp['run.tcl']==files[stage+'input/run.tcl'],stage+'inputs')
        change=read(d/'change.json')
        check(change.keys()=={n.split('/')[0]for n in failures},stage+' selection')
        s=(r/'run.log').read_text()
        for n,(a,b)in change.items():
            check(a.endswith(('_X1','_X2')) and b==a[:-1]+str(2*int(a[-1])) and f'SWAP {n} {a} {b}'in s,stage+n)
        q=read(r/'eco.json')
        check(q['cases']==32 and q['same_annotation'] and not q['post_route_qualified'] and q['resized']==len(change),stage+' status')
        check(files[stage+'result/commits.json']==files[k+'/olresume/result/commits.json'],stage+' workload')
        failures=cap_pins(r/'proxy.limits.rpt')
        edge=cap_pins(r/'proxy.limits.rpt','slew')
        check(len(failures)+len(edge)==q['frozen_limits'] and (r/'olgrt.limits.rpt').read_text().count('VIOLATED')==q['grt_limits'],stage+' proxy')
        failures.update(edge)
        if not failures and q['grt_limits']:
            failures=cap_pins(r/'olgrt.limits.rpt') | cap_pins(r/'olgrt.limits.rpt','slew')
        prev=d.name
    check(not after or prev!='olgrt',k+' missing post-route feedback')
    if not m['drc']['total']:return
    bridge=src/k/'antenna'
    edits=read(bridge/'result/edits.json')
    prefix=k+'/antenna/'
    check(edits['source']==files[k+'/olresume/result/final.def'] and edits['written']==files[prefix+'result/final.def']==read(bridge/'reextract/input.json')['final.def'],k+' DEF chain')
    for name in ('final.v','final.cdl'):check(files[prefix+'result/'+name]==files[k+'/olresume/result/'+name],k+' unchanged '+name)
    check(edits['undo_equals_source'] and sum(e['markers']for e in edits['edits'])==m['drc']['total'],k+' marker mapping')
    for e in edits['edits']:
        source=e.get('source_layer',4)
        target=e.get('target_layer',6)
        check(f'metal{source} 'in e['original'] and f'metal{target} 'in e['replacement'] and e['replacement'].count(' via')==e.get('new_vias',4),k+' layers and vias')
    check(read(bridge/'result/lvs.json')==lv,k+' bridge connectivity')
    check(read(bridge/'result/final.drc.json')['total']==0,k+' independent DRC')
    r=bridge/'reextract/result'
    a=read(r/'assessment.json')
    stats=read(r/'bridge_metrics.json')
    ctl=read(bridge/'control/result/control.json')
    check(files[k+'/olresume/result/final.def']==read(bridge/'control/input.json')['final.def'],k+' control DEF')
    check(ctl['nets']==ctl['matched_pin_groups']==stats['nets']==row['spef_nets'] and stats['pin_differences']==0,k+' SPEF connectivity')
    check(ctl['baseline_to_import']==0 and ctl['import_to_repair']==stats['changed_total_cap'],k+' unedited control')
    check(a['private_nodes']==row['absent_output'] and a['negative_control'] and a['annotation_same'],k+' CDL disconnect probe')
    trace=(r/'run.log').read_text()
    check(a['cdl_differences']==0 and a['supply'] and a['spef_nets']==row['spef_nets'] and 'MERIDIAN DONE'in trace,k+' extracted result')
    check((r/'post.limits.rpt').read_text().count('VIOLATED')==a['electrical'],k+' new RC limits')
    for mode,field in [('max','setup_ns'),('min','hold_ns')]:
        check(a[field]==float(re.findall('worst slack '+mode+r' (\S+)',trace)[-1]),k+' bridge delay')


def main():
    home=Path(__file__).resolve().parent
    src=home/'results/openlayout';root=home/'artifacts/openlayout'
    files={}
    for name,record in read(src/'packages.json').items():
        archive=root/name
        check(archive.stat().st_size==record['bytes'] and sha(archive.read_bytes())==record['sha256'],name)
        with ZipFile(archive)as z:
            idx=json.loads(z.read('inventory.json'))
            check(len(idx)+1==len(z.infolist()) and set(idx)|{'inventory.json'}==set(z.namelist()),'inventory '+name)
            for p,m in idx.items():
                b=z.read(p)
                check(len(b)==m['bytes'] and sha(b)==m['sha256'],p)
                if (src/p).is_file():check((src/p).read_bytes()==b,'copy changed '+p)
                check(p not in files,p)
                files[p]=m['sha256']
    table=read(src/'metrics.json')
    with open(src/'metrics.csv',encoding='utf-8-sig',newline='')as stream:
        rows=list(csv.DictReader(stream))
    check(len(rows)==len(table),'row count')
    for row,expected in zip(rows,table):
        for key,value in expected.items():check(row[key]==(''if value is None else str(value)),key)
    unique={(row['key'],row['lane'])for row in table}
    check(len(unique)==len(table) and {(k,s)for k in ('cost','full')for s in ('place','olgrt')}|{(k,s)for k in ('ctrl','balanced') for s in ('native','ol')}<=unique,'paired experiments')
    for row in table:
        k,s=row['key'],row['lane'];base=k+'/'+s+'/'
        r=src/base;result=r/'result'
        check(files[base+'result/'+('grt.v' if row['stage']=='GRT' else 'final.v')]==row['net_sha256'],base+'net')
        for n,digest in read(r/'outputs.json').items():
            check(files[base+'result/'+n]==digest,base+n)
        log=(result/'run.log').read_text()
        for test,delay in [('max','setup_ps'),('min','hold_ps')]:
            check(round(1000*float(re.findall('worst slack '+test+r' (\S+)',log)[-1]),3)==row[delay],base+test)
        if k in ('full','cost'):
            arch='baseline'if k=='full'else'area'
            with open(home/'results/soc'/arch/'flow/results/Abin/commits.csv')as fp:ref=list(csv.DictReader(fp))
            obs=read(result/'commits.json')
            check(len(obs)==len(ref)==32 and [(x['index'],x['cycle'],x['value'])for x in obs]==[(i,int(x['cycles']),int(x['gold'])) for i,x in enumerate(ref)],base+'commits')
            if (r/'icarus/check.json').exists():
                meta=read(r/'icarus/check.json')
                check(meta['matches']==32 and meta['netlist_sha256']==row['net_sha256'] and meta['cycles']==row['cycles'],base+' Icarus')
                gate=[(int(i),int(t),int(z,16))for i,t,z in re.findall(r'COMMIT (\d+) (\d+) (\w+)',(r/'icarus/gate.log').read_text())]
                check(gate==[(x['index'],x['cycle'],x['value']&0xffffffff)for x in obs],base+' Icarus values')
            if s.startswith(('olgrt','cap20')):check(read(r/'sha256.json')['cts.odb']==files[k+'/place/result/cts.odb'],base+'CTS input')
            if s.startswith(('capfix','hybrid')) or s=='olresume':
                i=int(s[6:]or '1') if s.startswith(('capfix','hybrid'))else 1
                before='olgrt'if i==1 else 'capfix'if i==2 else 'capfix'+str(i-1)
                if s.startswith('hybrid'):before=before.replace('olgrt','cap20').replace('capfix','hybrid')
                check(read(r/'sha256.json')['grt.odb']==files[k+'/'+before+'/result/grt.odb'],base+'GRT input')
                if s.startswith(('capfix','hybrid')):
                    rec=read(result/'repair.json')
                    check(row['resized']==rec['resized']==len(rec['changes']),base+'resizing')
                    for name,(a,b)in rec['changes'].items():check(a.endswith(('_X1','_X2')) and a[:-1]+str(2*int(a[-1]))==b and 'SWAP '+name+' '+a+' '+b in log,base+'swap')
        if row['stage']=='GRT':
            check('MERIDIAN CHECKPOINT_READY' in log and row['cases']==32,base)
            limits=(result/('grt.limits.rpt'if s=='place'else'olgrt.limits.rpt')).read_text()
            check(limits.count('VIOLATED')==row['limits']and sum(a['cycle']for a in obs)==row['cycles'],base+'limits')
            check('drc' not in row and 'verified' not in row,base+'stage')
        else:
            m=read(r/'measured.json');f=read(r/'fresh/result/metrics.json')
            check('MERIDIAN DONE' in log and max(map(abs,f['delta_ps'].values()))==row['delta_ps'],base+'replay')
            check(m['pass']==row['verified'] or (row['delta_ps']>.5 and not row['verified']),base+'status')
            check(row['length_um']==int(re.findall(r'Total wire length = (\d+) um',log)[-1])and row['vias']==int(re.findall(r'Total number of vias = (\d+)',log)[-1]),base+'routing')
            check(row['drc']==read(result/'final.drc.json')['total'] and row['cdl']==read(result/'cdl_v.json')['passed'],base+'checks')
            if k in ('full','cost'):audit_soc(src,files,row)
            if k=='ctrl':
                p=read(r/'proof/proof.json');w=read(r/'proof/miswire/witness.json')[-1]
                check(p['reset']==p['induction']=='proved' and p['miswire']=='counterexample' and p['source_sha256']==row['net_sha256'] and w['rv_spec']==0 and w['rv_gate']==1,base+'proof')
            if k=='balanced':
                check(re.search(r'PASS all\s+65536 pairs',(result/'pairs.log').read_text()) and row['cases']==65536,base+'products')
    for k,selected in read(src/'selected.json').items():
        viable=[r for r in table if r['stage']=='GRT' and r['key']==k and r['overflow']==0 and r['limits']==0 and min(r['setup_ps'],r['hold_ps'])>=0]
        check(bool(viable) and selected['estimated_um2']==min(r['cell_um2']for r in viable),k+' selection')
        check(any(r['lane']==selected['lane'] and r['net_sha256']==selected['net_sha256']for r in viable),k+' netlist')
        check(selected['post_route_qualified'] is False,k+' cannot qualify GRT only')
    for n,h in read(src/'restore.json').items():
        check(h==files['ctrl/ol/result/'+n]==files['ctrl/ol/result-pos1/'+n],n)
    print('OpenLayout audit OK,',len(files),'files,',len(table),'rows')
if __name__=='__main__':main()
