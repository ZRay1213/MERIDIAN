from gate import soc
from pathlib import Path as P
import sys,json,shutil,hashlib,re
def check(key,lane):
    d=P('round2')/key/lane;src=d/'result/grt.v';w=d/'icarus'
    h=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
    p=json.loads((d/'outputs.json').read_bytes())
    assert h(src)==p['grt.v']
    w.mkdir(exist_ok=True)
    shutil.copy2(src,w/'final.v')
    soc(w,d.parent/'programs')
    commits=json.loads((d/'result/commits.json').read_bytes())
    observed=[(int(i),int(t),int(z,16))for i,t,z in re.findall(r'COMMIT (\d+) (\d+) (\w+)',(w/'gate.log').read_text())]
    assert observed==[(v['index'],v['cycle'],v['value']&0xffffffff)for v in commits]
    r=dict(matches=len(observed),cycles=sum(a[1]for a in observed),netlist_sha256=h(src),gate_sha256=h(w/'gate.log'))
    (w/'check.json').write_bytes(json.dumps(r,indent=2).encode())
    print(r)
if __name__=='__main__':check(*sys.argv[1:])
