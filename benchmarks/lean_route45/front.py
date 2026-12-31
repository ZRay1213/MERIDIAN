"""Rebuild the sealed Ibex Abin frontend and bind mapping to the v5 checkpoint."""
import gzip, hashlib, json, os, re, shutil, subprocess as sp, sys, time
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path[:0]=[str(ROOT/'phys'),str(ROOT/'benchmarks')]
from compare45 import js, save, require, sha
from frontend import design, lower_tasks
from discover import discover,holdout
from common import Target,BASE
from mul_observer import monitor,validate

# Only the probe words from the first direct-A run are retained. Every
# observation, including each training label, is obtained from the live oracle.
WORDS="""RPR PR XR LR FXR FR LXR FPR PPR XXR RRPR LPR PRPR PXR FRPR XPR RLR RFR
PFR PLR LRPR LLR RFPR XLR FFR XFR FLR LFR XRFR RPPR RRFR RXLR RPFR RPXR RPLR
RFXR RLPR PRFR RRLR FRFR RXPR RFFR RLXR FRLR RLFR XRPR RXFR PRLR RRPXR LRFR
RLLR LRLR RFLR RXPXR RXLXR RRFXR RRLXR RXFXR XRLR""".split()

def batch_discover(d,model,base):
    from common import probe,teach,dump
    from discover import fit,solve
    d.mkdir(parents=True)
    obs={}
    trace=[]
    results=model.ask([probe(w,base)[0] for w in WORDS])
    for w,got in zip(WORDS,results,strict=True):
        labels=teach(w,got,base)
        require(all(obs.get(k,v)==v for k,v in labels.items()),'inconsistent live observations')
        obs.update(labels)
        trace.append(dict(word=w,answer=got,labels=labels,source='live batch'))
    h=fit(d,'batch',obs)
    alt=solve(d,'batch-miter',obs,3,h)
    if alt or len(h['out'])!=1:
        dump(d/'batch-rejected.json',trace)
        return discover(d,model,base)
    dump(d/'spec.json',h)
    dump(d/'initial.json',h)
    dump(d/'labels.json',obs)
    dump(d/'queries.json',trace)
    return h

def frontend(out,reuse_mapping=False,batched=False,parallel=False):
    out=out.resolve()
    out.mkdir(parents=True)
    stages={}
    start=last=time.perf_counter()
    def tick(tag):
        nonlocal last
        now=time.perf_counter()
        stages[tag]=now-last
        last=now
    r=ROOT/'results/ibex_compare/ibex'
    flow=out/'results/ibex_compare/ibex/flow'
    f=flow/'results/Abin'
    f.mkdir(parents=True)
    tasks=ROOT/'benchmarks/generated/machsuite_compatible.json'
    require(sha(tasks)==js(r.parent/'summary.json')['workload_sha256'],'workload')
    batch,shapes=lower_tasks(js(tasks),'ibex')
    model=Target(BASE/'oracles/A.py')
    try:
        h=(batch_discover if batched else discover)(out/'learn',model,batch[0]['words'][80]&0xffffff00)
        holdout(out/'learn',h,model)
    finally:
        model.close()
    require(h==js(r/'spec.json')['memory']=={k:[0] for k in ('R','P','F','L','X','out')},'requires direct A')
    _,rtl=design(h,'ibex')
    (f/'soc.sv').write_bytes(rtl.encode())
    mapping=js(ROOT/'results/closure45/ibex/mapping.json')
    source=mapping['source']
    require(sha(f/'soc.sv')==source['rtl'],'RTL differs from mapped checkpoint; regenerate mapping and physical inputs')
    tick('discover_rtl')
    sp.run([os.environ.get('SV2V','sv2v'),'--top=meridian_soc','--write=soc.converted.v','results/ibex_compare/ibex/flow/results/Abin/soc.sv'],cwd=out,check=True)
    shutil.move(out/'soc.converted.v',f/'soc.converted.v')
    converted=f/'soc.converted.v'
    if sha(converted)!=source['synth']:
        converted.write_bytes(converted.read_bytes().replace(b'\r\n',b'\n').replace(b'\n',b'\r\n'))
    require(sha(converted)==source['synth'],'sv2v hash')
    tick('convert')
    def simulate():
        begin=time.perf_counter()
        tb=r/'flow/results/Abin'
        shutil.copyfile(tb/'observer.sv',f/'observer.sv')
        (f/'tb.sv').write_text(monitor((tb/'tb.sv').read_text(),'ibex'))
        (f/'images.hex').write_bytes(''.join(f'{v:08x}\n' for row in batch for v in row['words']).encode())
        sp.run([os.environ.get('MERIDIAN_NODE','node'),HERE/'simulate.mjs'],cwd=f,check=True)
        log=(f/'rtl.log').read_text()
        rows=[dict(index=int(i),cycle=int(t),value=(int(v,16)+2**31)%2**32-2**31)
              for i,t,v in re.findall(r'COMMIT (\d+) (\d+) (\w+)',log)]
        require(len(rows)==len(batch)==55 and all(a['id']==b['index'] and a['gold']==b['value'] for a,b in zip(batch,rows)),'outputs')
        for a,b in zip(batch,rows): a['cycles']=b['cycle']
        require(validate(log,batch)==276,'MUL events')
        require(rows==js(ROOT/'results/agentic45/ibex/bank1/trim/commits.json'),'gate-level trace')
        save(out/'commits.json',rows)
        return rows,time.perf_counter()-begin
    def synthesize():
        begin=time.perf_counter()
        (flow/'lab').mkdir()
        lib=r/'native45/input/cells.lib'
        require(sha(lib)==source['library'],'library')
        shutil.copyfile(lib,flow/'lab/Nangate45.lib')
        if reuse_mapping:
            # Reuse the exact gate graph sealed by closure45. The yosys generic
            # intermediate is a different artifact and has a different command.
            archived=r/'flow/out'
            inputs=js(archived/'meridian_soc-Abin.inputs.json')
            require(all(inputs[k]==source[k] for k in ('rtl','synth','library')),'archived inputs')
            (flow/'out').mkdir()
            for suffix in ('inputs.json','json.gz'):
                name='meridian_soc-Abin.'+suffix
                shutil.copyfile(archived/name,flow/'out'/name)
        else:
            sp.run([os.environ.get('MERIDIAN_NODE','node'),ROOT/'benchmarks/map45.mjs','ibex'],cwd=flow,check=True)
        mapped=gzip.decompress((flow/'out/meridian_soc-Abin.json.gz').read_bytes())
        require(hashlib.sha256(mapped).hexdigest()==source['mapping'] and mapping['proved']
                and mapping['mapped']==sha(r/'native45/input/top.v'),'synthesis or archived equivalence mismatch')
        return time.perf_counter()-begin
    if parallel:
        from concurrent.futures import ThreadPoolExecutor
        with ThreadPoolExecutor(max_workers=1) as pool:
            job=pool.submit(synthesize)
            rows,sim_s=simulate()
            map_s=job.result()
    else:
        rows,sim_s=simulate()
        map_s=synthesize()
    stages['simulate']=sim_s
    stages['mapping_reuse' if reuse_mapping else 'synthesis']=map_s
    data=dict(seconds=time.perf_counter()-start,stages=stages,parallel=parallel,batched=batched,rtl=source['rtl'],mapping=source['mapping'],
              gold=mapping['mapped'],cycles=sum(b['cycle'] for b in rows),commits=sha(out/'commits.json'),
              memory=sha(out/'learn/spec.json'),histories_sha=sha(out/'learn/histories.csv'),
              histories=len((out/'learn/histories.csv').read_text().splitlines())-1)
    save(out/'frontend.json',data)
    print(data,flush=True)
if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument('--batched',action='store_true')
    parser.add_argument('--parallel',action='store_true')
    parser.add_argument('out',type=Path)
    parser.add_argument('--reuse-mapping',action='store_true')
    a=parser.parse_args()
    frontend(a.out,a.reuse_mapping,a.batched,a.parallel)
