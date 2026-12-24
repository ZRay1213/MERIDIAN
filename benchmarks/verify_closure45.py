"""Read-only checks for the portable bundle. Optionally rerun all four ABC proofs."""
from pathlib import Path
from zipfile import ZipFile
from package_closure45 import ARCHIVE,DEST
from arch45 import predict
from score45 import oracle
from compare45 import ROOT,CORES,sha,js,require
from grid_metrics45 import rail
import re,csv,hashlib,json,subprocess as sp,argparse,tempfile,math

def digest(data):
    return hashlib.sha256(data).hexdigest()

def architecture(core,z):
    suite_root=ROOT/'results/ibex_repair/scores'
    frozen=json.loads(z.read('arch/predictions.json'))
    require(frozen['model']==sha(ROOT/'benchmarks/arch45.py'),'architecture source differs')
    items=json.loads(z.read(f'arch/{core}/model.json'))
    require(len(items)==len({(x['suite'],x['variant']) for x in items})==14,'missing suites')
    with ZipFile(suite_root/'traces.zip') as old:
        for x in items:
            suite,tag=x['suite'],x['variant']
            if suite=='fresh':
                prefix=f'arch/{core}/flow/results/{tag}/'
                source=json.loads(z.read('arch/fresh.json'))
                archive=z
            else:
                prefix=f'{core}/{suite}/{tag}/'
                source=js(suite_root/core/suite/'input.json')
                archive=old
                if core=='ibex' and suite=='bounds45':
                    require([len(t['a']) for t in source['tasks'] if len(t['a'])>128]==[129,192],'changed boundary')
                    source={'tasks':[t for t in source['tasks'] if len(t['a'])<=128]}
            p=predict(core,source)
            if suite=='fresh':require(frozen['predictions'][core]==p,'forecast changed')
            require(digest(archive.read(prefix+'rtl.log'))==x['commits'],'RTL trace mismatch')
            rows=list(csv.DictReader(archive.read(prefix+'commits.csv').decode().splitlines()))
            require(len(rows)==x['outputs']==x['events_match']==x['exact']==len(p),'row count')
            require(sum(y['cycles'] for y in p)==x['predicted']==x['observed'],'cycle total')
            require(math.isclose(sum(abs(y['cycles']-y['base']) for y in p)/len(p),x['mae_without_stalls']),'ablation')
            values=[v for task in source['tasks'] for v in oracle(task)]
            for a,b,expected in zip(p,rows,values,strict=True):
                require(all(int(b[k])==a[k] for k in ['cycles','reads','muls']) and
                        int(b['actual'])==int(b['gold'])==expected,'prediction or value mismatch')
    return items

def check(core,z,rerun,bundle_only):
    model=architecture(core,z)
    root=ROOT/'results/ibex_compare'/core
    native=root/'native45'
    a=js(native/'activity-power.json')
    ck=js(native/'checks.json')
    f=DEST/core
    def fetch(key):return json.loads(z.read(core+'/'+key))
    lec=fetch('lec/result.json')
    metrics=fetch('grid/metrics.json')
    log=z.read(core+'/lec/proof.log').decode(errors='replace')
    require('no model found: SUCCESS' in log and 'model found: FAIL' in log and
            digest(z.read(core+'/lec/miter.sv'))==lec['miter'],'LEC transcript')
    neg={x['name']:x['wave'][0] for x in fetch('lec/witness.json')['signal']}
    require(neg['d1']!=neg['t1'] and neg['mutant_equal']=='0','negative control')
    require(lec['gate']==metrics['source']['netlist']==a['netlist_sha256']==ck['exported_sha256']['final.v'] and
            lec['gold']==sha(native/'input/top.v') and metrics['source']['inputs']['post.saif']==a['pin_saif_sha256'] and
            metrics['source']['inputs']['final.spef']==a['spef_sha256'],'provenance')
    with tempfile.TemporaryDirectory() as tmp:
        d=Path(tmp)
        for prefix,exp in [('', 'ibex_compare'),('repair/', 'ibex_repair')]:
            key=prefix+core+'/premap/'
            result=json.loads(z.read(key+'result.json'))
            r=ROOT/'results'/exp/core
            require(result['mapped']==sha(r/'native45/input/top.v') and result['proved'] and
                    result['source']['rtl']==sha(r/'flow/results/Abin/soc.sv'),'CEC inputs')
            require('Networks are equivalent' in z.read(key+'cec.log').decode(),'CEC transcript')
            if not prefix:
                require(result['compared_bits']==34+sum(lec['pin_counts'].values()) and
                        result['flops']==lec['flop_count'],'state cut')
            for label,h in result['aig'].items():
                name=label+'.aig'
                data=z.read(key+name)
                require(digest(data)==h,'AIG changed')
                (d/name).write_bytes(data)
            if rerun:
                s=sp.check_output(['yosys-abc','-s','-c','cec -T 300 reference.aig mapped.aig'],cwd=d)
                require(b'Networks are equivalent' in s,'CEC replay')
        for name,h in metrics['files'].items():
            require(name==Path(name).name,'filename')
            data=z.read(core+'/grid/result/'+name)
            require(digest(data)==h,'PDNSim/SDF artifact changed')
            (d/name).write_bytes(data)
        drops={}
        for k in ['VDD','VSS']:
            widths={n.split('-')[0]:v['width_um'] for n,v in metrics[k]['peak_by_layer'].items() if 'width_um' in v}
            row,drops[k],_=rail(d,k,(d/'run.log').read_text(),widths)
            require(row==metrics[k],'PDN metrics')
        require(drops['VDD'].keys()==drops['VSS'].keys(),'supply pairing')
        loss=[round(x+drops['VSS'][i],6) for i,x in drops['VDD'].items() if not i.startswith('FILLER_')]
        require(len(loss)==metrics['paired']['cells'] and max(loss)==metrics['paired']['max_loss_mV'],'paired IR')
        s=(d/'routed.sdf').read_text()
        ann=fetch('gls/annotation.json')
        require(s.count('(INTERCONNECT ')==ann['wire_records'] and s.count('(IOPATH ')==ann['iopath_records']
                and s.count('(TIMINGCHECK')==lec['flop_count'] and z.read(core+'/gls/cell.sdf').count(b'(IOPATH ')==ann['pin_pairs'],'SDF records')
    print(core,'architecture, CEC, LEC, SDF and static grid verified',flush=True)
    if bundle_only:return
    for n,record in [('pdn',metrics),('model',model),('lec',lec),('mapping',fetch('premap/result.json')),
                     ('mapping_repair',json.loads(z.read('repair/'+core+'/premap/result.json')))]:
        require(js(f/(n+'.json'))==record,n)
    edges=fetch('gls/edges.json')
    require(edges==js(f/'edges.json') and edges['sdc']==sha(native/'input/clock.sdc'),'edge inputs')
    for key,name in [('bench','edges.sv'),('transcript','edges.log'),('netlist','routed.v'),('arcs','cell.sdf')]:
        require(edges[key]==digest(z.read(core+'/gls/'+name)),key)
    batch=js(root/'flow/results/Abin/batch.json')
    require(edges['samples']==[dict(input_ps=t,image=i,cycles=batch[i]['cycles'],gold=batch[i]['gold'])
                               for t in (350,1250) for i in (0,52)],'edge samples')
    row_matches=re.findall(r'COMMIT (\d+) (\d+) (\S+)',z.read(core+'/gls/edges.log').decode())
    require([(int(i),int(t),int(v,16)) for i,t,v in row_matches]==
            [(i,s['cycles'],s['gold']&0xffffffff) for i,s in enumerate(edges['samples'])],'edge commits')
    gls=js(f/'gls.json')
    log=(f/'timed.log').read_text()
    require(sha(f/'timed.log')==gls['transcript'] and gls['netlist']==lec['gate'] and gls['matched'] and
            gls['sdf']==metrics['files']['routed.sdf'] and gls['stimulus']==digest(z.read(core+'/gls/images.hex'))==
            sha(root/'flow/results/Abin/images.hex') and all(gls[k]==v for k,v in ann.items()),'gate artifacts')
    require(re.findall(r'ROOT_FS (\d+)',log)==[str(ann['clock_probe_fs'])] and ann['clock_probe_fs']>0,'missing delay')
    got=[(int(i),int(t),int(v,16)) for i,t,v in re.findall(r'COMMIT (\d+) (\d+) (\S+)',log)]
    expect=js(root/'flow/results/Abin/batch.json')
    require(got==[(x['id'],x['cycles'],x['gold']&0xffffffff) for x in expect] and len(got)==55,'timed commits')
    summary=js(DEST/'summary.json')['results'][core]
    require(summary['cycles']==a['cycles']==sum(x[1] for x in got) and
            summary['physical_pass']==ck['physical_pass'] and not summary['em_signoff'] and
            summary['paired_loss_mV']==metrics['paired']['max_loss_mV'] and
            math.isclose(summary['total_mW'],a['total_mW']) and
            math.isclose(summary['energy_nJ'],a['period_ns']*a['cycles']*a['total_mW']/1000),'summary')
    print(core,'timed gate commits verified',len(got),flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--abc',action='store_true')
    p.add_argument('--bundle-only',action='store_true',help='omit timed-log and published JSON checks')
    args=p.parse_args()
    if not args.bundle_only:require(sha(ARCHIVE)==js(DEST/'summary.json')['archive'],'bundle digest')
    with ZipFile(ARCHIVE) as z:
        for c in CORES:check(c,z,args.abc,args.bundle_only)
