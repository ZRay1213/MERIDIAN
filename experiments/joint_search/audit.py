from physical import *
from layout.validate import verify
def check_layout(d,p):
    if not (d/'connectivity.json').exists():
        execute(d,'audit.log',[sys.executable,'-B',BASE/'layout/audit.py',p,d],limit=1200)
    z=verify(d)
    if z['drc'] or not z['connectivity']:raise ValueError(f'layout audit failed {z}')
    return z
if __name__=='__main__':
    import concurrent.futures as cf
    p=Path(sys.argv[1]).resolve()
    def runone(f):
        d=Path(f).resolve()
        try:
            x=check_layout(d,p)
            print(d.parent.name,d.name,x['drc'],x['connectivity'],flush=True)
        except Exception as e:print(d,'FAIL',str(e)[-260:],flush=True);return False
        return True
    with cf.ThreadPoolExecutor(max_workers=int(os.getenv('AUDIT_JOBS','3'))) as pool:
        if not all(list(pool.map(runone,sys.argv[2:]))):sys.exit(1)
