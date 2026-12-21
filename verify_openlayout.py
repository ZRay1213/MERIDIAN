"""Offline audit of measured rows. No OpenROAD or third-party packages required."""
from pathlib import Path
from zipfile import ZipFile
import hashlib,json,csv,re
def sha(data):return hashlib.sha256(data).hexdigest()
def read(f):return json.loads(f.read_bytes())
def check(value,message):
    if not value:raise ValueError(message)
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
