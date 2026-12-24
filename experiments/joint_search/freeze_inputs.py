"""Precommitted inputs. Run once with --create. No backend reads or writes."""
from pathlib import Path
import json,hashlib,random,sys
ROOT=Path(__file__).resolve().parent
HELD=ROOT/'heldout'
SPEC={'m1':(235001,2,2,5),'m2':(235019,5,2,4),'m3':(235037,3,3,4),'m4':(235063,2,4,3),
      'f1':(771233,19,4),'f2':(771253,26,6),'f3':(771259,37,9),'f4':(771289,41,10)}
def generate(name):
    seed,*shape=SPEC[name]
    rnd=random.Random(seed)
    vec=lambda n: [rnd.randint(-128,127) for _ in range(n)]
    if name.startswith('m'):
        m,k,n=shape
        assert min(m,k,n)>=2 and (m+n)*k<=23
        return dict(op='matmul',a=[vec(k) for _ in range(m)],b=[vec(n) for _ in range(k)])
    l,k=shape
    a=vec(l)
    if name=='f1': b=[rnd.randrange(-15,16) for _ in range(k)]
    elif name=='f2': b=[11,-23,11,11,-23,-23]
    elif name=='f3': b=[1,2,4,8,16,8,4,2,-1]
    elif name=='f4': b=vec(k)
    else: raise ValueError(name)
    assert len(b)==k
    return dict(op='fir',a=a,b=b)
def freeze(create=False):
    if create: HELD.mkdir(exist_ok=False)
    payload={f'{key}.json':(json.dumps(generate(key),indent=2)+'\n').encode() for key in SPEC}
    payload['SHA256SUMS']=''.join(f'{hashlib.sha256(d).hexdigest()}  {fn}\n' for fn,d in payload.items()).encode()
    for fn,d in payload.items():
        f=HELD/fn
        if create:
            with f.open('xb') as s:s.write(d)
        if f.read_bytes()!=d: raise RuntimeError(f'fixture mismatch: {f}')
    if set(f.name for f in HELD.glob('*.json'))!=set(payload)-{'SHA256SUMS'}: raise RuntimeError('fixture set changed')
    print('Verified 8 held-out tasks. SHA256SUMS fingerprint',hashlib.sha256(payload['SHA256SUMS']).hexdigest())
if __name__=='__main__':
    if sys.argv[1:] not in ([],['--create']):raise SystemExit('usage: python3 freeze_inputs.py [--create]')
    freeze(bool(sys.argv[1:]))
