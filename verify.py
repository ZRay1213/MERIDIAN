"""Read-only checks of the committed experiment data. No external EDA tools needed."""
import json, csv, math
from pathlib import Path as P
root=P(__file__).resolve().parent/'results'
def load(p):return json.loads(p.read_bytes())
def csvrows(p):
    with p.open()as f:return list(csv.DictReader(f))
def check(v,msg):
    if not v:raise ValueError(msg)
def main():
    gold=None;rom=None
    for tag in ('baseline','area','serial','balanced'):
        d=root/'soc'/tag
        batch=csvrows(d/'flow/results/Abin/commits.csv')
        results=load(d/'flow/out/Abin.json')
        h=load(d/'hashes.json')
        check(len(batch)==results['gateMatches']==32,tag+' samples')
        check(sum(int(r['cycles']) for r in batch)==results['cycles'],tag+' latency')
        check(all(x['actual']==x['gold'] for x in batch),tag+' values')
        values=[x['actual'] for x in batch]
        image=h['flow/results/Abin/images.hex']
        if gold is None:gold=values;rom=image
        check(rom==image and gold==values,tag+' cross-architecture mismatch')
        checks=csvrows(d/'proof/system.csv')
        check([x['mode']for x in checks]==4*['BOUNDED']+['CEX'],tag+' formal controls')
        check(all(x['rtl']==h['flow/results/Abin/soc.sv']for x in checks),tag+' wrong RTL under proof')
        print(tag,results['cycles'],'cycles, 32 matches, 4 BMC + 1 negative')
    for k in ('ctrl','parallel-eco','serial-eco','balanced','full','cost','full-eco','cost-eco'):
        d=root/k;f=d/'result/metrics.json'
        if not f.exists():
            if k in ('full','cost'):print(k,'NO POST-ROUTE VERDICT')
            elif not k.endswith('-eco') or k in ('parallel-eco','serial-eco'):raise ValueError(k+' missing')
            continue
        m=load(f)
        check(m['lvs'] and m['cdl_v'] and m['power_grid'],k+' connectivity')
        check(m['drc_iters'][-1]==0 and not m['drt_bytes'],k+' router')
        if k in ('full','cost') and (root/(k+'-eco')/'result/metrics.json').exists():
            print(k,'raw route, see fill ECO for acceptance');continue
        check(m['drc']==0 and m['antenna']==0,k+' physical violations')
        fresh=load(d/'fresh/result/metrics.json')
        check(max(map(abs,fresh['delta_ps'].values()))<=0.5,k+' STA replay')
        if k!='ctrl':check(m['coverage']['passed'],k+' annotation')
        if k=='parallel-eco':check(m['setup_ns']<0 and not m['physical_pass'],k+' expected timing miss')
        else:check(m['physical_pass'] and min(m['setup_ns'],m['hold_ns'])>=0,k+' unexpected failure')
        if k in ('parallel-eco','serial-eco','balanced'):
            check(m['gate_cases']==65536,k+' exhaustive pairs')
            p=load(d/'pinpower/result/power.json')
            check(p['products']==482 and math.isclose(p['per_product_pJ'],p['mW']*p['duration_ps']/482000),k+' energy')
        if k.startswith(('cost','full')):check(m['gate_cases']==32,k+' post-route replay')
        print(k,m['setup_ns'],m['hold_ns'],'ns')
    check(load(root/'ctrl/result/lvs-open.json')['missing']>0,'port negative')
    check(load(root/'ctrl/result/lvs-short.json')['shorts']>0,'supply negative')
    check(load(root/'parallel/result/final.drc.json')['errors'].get('WELL.4',0)==1,'raw well rule')
    check(len(load(root/'library.json'))==127 and all(x['pass']for x in load(root/'library.json').values()),'library')
    print('Recorded evidence and negative controls consistent.')
if __name__=='__main__':main()
def archive_integrity():
    from hashlib import sha256
    from zipfile import ZipFile
    home=root.parent
    inv=load(home/'artifacts/inventory.json')
    for name,meta in inv.items():
        f=home/meta['path']
        check(f.name==name and f.stat().st_size==meta['bytes'],name+' bytes')
        check(sha256(f.read_bytes()).hexdigest()==meta['sha256'],name+' SHA-256')
        if f.suffix=='.zip':
            with ZipFile(f)as z:check(z.testzip() is None,name+' CRC')
    for k,s in load(root/'stop.json')['runs'].items():
        check(sha256((root/k/'console.log').read_bytes()).hexdigest()==s['log_sha256'],k+' console')
    print(len(inv),'deliverables verified, interrupted routes recorded separately')
if __name__=='__main__':archive_integrity()
