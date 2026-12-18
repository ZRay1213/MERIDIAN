"""Automate every independent verification, preserve all failures."""
from vm import *
def step(k,name,args):
    d=P(k)
    with open(d/(name+'-status.log'),'wb')as f:
        rc=sp.run(args,stdout=f,stderr=sp.STDOUT).returncode
    print(k,name,rc,flush=True)
    return rc
def after(k,wait):
    d=P(k);out=d/'result'
    if wait:
        while not (out/'final.spef').exists() or (d/'out.raw').exists():
            if 'reboot: Power down' in (d/'console.log').read_text(errors='replace')[-450:] and not (d/'out.raw').exists() and not (out/'final.spef').exists():raise RuntimeError('Incomplete route '+k)
            time.sleep(15)
    assert 'MERIDIAN DONE' in (out/'run.log').read_text()
    py=sys.executable
    if k.removesuffix('-eco') in ('full','cost'):
        if step(k,'activity',['node','activity.mjs',k])!=0:print('activity failed',flush=True)
    if step(k,'review',[py,'review.py',k])==0:
        step(k,'replay',[py,'replay.py',k])
    else:raise RuntimeError('review failure '+k)
if __name__=='__main__':after(sys.argv[1],'--wait' in sys.argv)
