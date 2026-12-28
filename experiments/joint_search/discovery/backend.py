from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from joint import *
from fingerprint import fingerprint
import bilinear,linear
from typed_ir import TypedIR
from bitvector import prove_bitvector
CFG=read(HERE/'protocol.json')
PDK=Path(os.environ.get('PDK',HERE.parent/'.runtime/platform')).resolve()
def inputs(stage):return sorted((HERE/'tasks'/stage).glob('*.json'))
def generate(q,spec):
    if q['op']=='matmul':
        if isinstance(spec,str):return matmul.generate(q,spec),dict(template=spec)
        return bilinear.generate(q,spec)
    return linear.generate(q,spec)
def prove_rtl(q,rtl):
    pr=(bilinear if q['op']=='matmul' else linear).prove(q,rtl)
    if 'sha256' not in pr:pr['sha256']=pr['rtl_sha256']
    return pr
def result(d):
    return read(d/'result.json') if (d/'result.json').exists() else None
def run_one(base,key,spec):
    if not __debug__:raise RuntimeError('assertions required')
    q=read(base/'task.json');d=base/key
    if result(d):return result(d)
    d.mkdir(parents=True,exist_ok=True)
    start=time.monotonic()
    save(d/'spec.json',spec)
    try:
        rtl,manifest=generate(q,spec);save(d/'certificate.json',manifest)
        TypedIR.from_task(q, spec).write(d/'typed_ir.json')
        if isinstance(spec, dict):
            save(d/'bitvector_proof.json', prove_bitvector(q, spec, manifest))
        (d/'dut.sv').write_text(rtl)
        pr=prove_rtl(q,rtl);save(d/'proof.json',pr)
        area=design(q,key,d,PDK,CFG['seed'],rtl)
        if key=='baseline':save(base/'geometry.json',geometry(area))
        route(d,PDK,read(base/'geometry.json'))
        m=measure(q,d,PDK)
        accept(q,d,PDK,m,pr)
        rec=dict(name=key,metrics=m,mapped_graph=fingerprint(d/'mapped.v'))
    except Exception as e:
        (d/'error.log').write_text(traceback.format_exc())
        print('ERROR',base.name,key,str(e)[-160:],flush=True)
        rec=dict(name=key,metrics=dict(feasible=False,checks=dict(execution=False)),error=type(e).__name__)
    rec['seconds']=round(time.monotonic()-start,2)
    save(d/'result.json',rec)
    print(base.name,key,rec['metrics']['feasible'],rec['seconds'],flush=True)
    return rec
def legacy(work,jobs):
    verify_platform(PDK)
    tasks=[]
    for stage in ['train','holdout']:
        for f in inputs(stage):
            q=parse(read(f));base=work/f.stem
            if base.exists() and read(base/'task.json')!=q:raise RuntimeError('task changed')
            init(q,base,CFG['seed'])
            for i,k in enumerate(CFG['legacy'][q['op']]):tasks.append((i,base,k))
    def one(item):
        i,base,k=item
        run_one(base,k,k)
    parallel(tasks[::4],one,jobs)
    parallel([x for x in tasks if x[0]],one,jobs)
if __name__=='__main__':legacy(Path(sys.argv[1]).resolve(),int(sys.argv[2]))
