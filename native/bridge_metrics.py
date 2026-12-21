"""Check that rerouted DEF and re-extraction have corresponding signal names, pin groups and units."""
from pathlib import Path as P
import re,sys,json
from collections import defaultdict

def read_spef(path):
    names={}
    cap={}
    pins=defaultdict(list)
    unit=None
    conn=False
    with path.open()as fp:
        for s in fp:
            if s.startswith('*C_UNIT '):
                unit=s.split()[1:]
            elif s.startswith('*D_NET '):
                _,i,c=s.split()
                assert i in names and names[i] not in cap
                net=names[i]
                cap[net]=float(c)*1000
            elif s.startswith('*CONN'):
                conn=True
            elif s.startswith('*CAP'):
                conn=False
            elif conn and s.startswith(('*I ','*P ')):
                _,ident,direction,*_=s.split()
                inst,sep,pin=ident.partition(':')
                pins[net].append((names.get(inst,inst)+sep+pin,direction))
            elif s.startswith('*') and s[1].isdigit() and not cap:
                i,n=s.split()
                names[i]=n.replace('\\','')
    assert unit==['1','PF'] and len(cap)>0
    return cap,{k:sorted(v)for k,v in pins.items()}

def compare(key):
    base=P('round2')/key
    pre=base/'olresume/result'
    d=base/'antenna'
    post=d/'reextract/result'
    e=json.loads((d/'result/edits.json').read_bytes())['edits']
    x,a=read_spef(pre/'final.spef')
    y,b=read_spef(post/'final.spef')
    diff=[k for k in a.keys()|b.keys()if a.get(k)!=b.get(k)]
    print(len(x),len(y),len(a),len(b),len(diff),diff[:3],list(x.keys()-y.keys())[:3])
    if diff:print(a.get(diff[0],[])[:3],b.get(diff[0],[])[:3])
    assert x.keys()==y.keys() and a and not diff
    def loads(root):
        return {line.split()[0]for line in (root/'post.limits.rpt').read_text().splitlines() if 'VIOLATED' in line}
    before,after=loads(pre),loads(post)
    metrics=dict(nets=len(x),pin_groups=len(a),pin_differences=len(diff),changed_total_cap=sum(x[n]!=y[n]for n in x),
        limits_lost=sorted(before-after),limits_new=sorted(after-before),changes=[
           dict(net=z['net'],before_fF=x[z['net']],after_fF=y[z['net']],moved_um=z['moved_um'],markers=z['markers'])for z in e])
    (post/'bridge_metrics.json').write_bytes(json.dumps(metrics,indent=2).encode())
    print(metrics)

if __name__=='__main__':compare(sys.argv[1])
