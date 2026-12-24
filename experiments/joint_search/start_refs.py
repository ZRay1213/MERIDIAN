"""Run every legacy implementation under the frozen default physical recipe."""
from physical import *
from evaluate import measure
from concurrent.futures import ThreadPoolExecutor
import traceback
def old_names(q):
    opts=gen(q).variants(q)
    if q['op']=='matmul' and len(q['b'])>=4 and len(q['b'])%2==0:opts+=['winograd']
    return opts
def execute_ref(pair):
    d,k=pair
    try:
        p=Path(os.environ['PDK']).resolve()
        q=read(d/'task.json')
        if k!='baseline':
            for _ in range(2400):
                if (d/'geometry.json').exists():break
                time.sleep(.5)
        front(q,d,k,p)
        measure(q,d/k,p)
    except Exception:
        (d/(k+'.failed')).write_text(traceback.format_exc())
        print('ERROR',d.name,k,flush=True)
if __name__=='__main__':
    work=Path(sys.argv[1]).resolve()
    verify_platform(Path(os.environ['PDK']))
    jobs=[]
    for f in sorted((BASE/'heldout').glob('[fm][1-4].json')):
        q=parse(read(f));base=work/f.stem
        if base.exists():raise FileExistsError(base)
        init(q,base)
        for i,k in enumerate(old_names(q)):jobs.append((i,base,k))
    assert len([x for x in jobs if not x[0]])==8
    with ThreadPoolExecutor(max_workers=int(os.getenv('JOBS','8'))) as ex:list(ex.map(execute_ref,[(d,k) for _,d,k in sorted(jobs)]))
