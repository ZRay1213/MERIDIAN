"""Replay old MERIDIAN FIR data. No test data, objectives or thresholds are imported from new studies."""
import argparse,csv,hashlib,json,random,re,subprocess,sys,tempfile
from collections import Counter
from pathlib import Path
from fir_search import generate
from fir_dev.prove import prove

here=Path(__file__).resolve().parent
old=here
# Exact old workload identities. Never glob a new dataset.
tags=['fir3','fir6','fir6b','fir6edge','fir8','fir16']
genes0=[[255,255,128,0],[255,255,255,47],[255,0,255,131],[255,255,0,223],
        [255,0,16,14],[0,255,0,78],[0,0,255,250],[132,36,145,107]]
if not __debug__:raise RuntimeError('enable Python assertions')

def replay(c):
    coeff=tuple(c['coefficients']);k=len(coeff)
    assert len(c['nodes'])==k+c['add_sub_count']
    assert c['original_terms']==sum(map(len,c['digits']))
    assert tuple(sum(s*2**j for s,j in d)for d in c['digits'])==coeff
    forms=[]
    for i,node in enumerate(c['nodes']):
        if i<k:
            v=tuple(int(j==i)for j in range(k))
        else:
            u,t,j,s=node['op']
            assert 0<=u<i and 0<=t<i and s in (-1,1) and j>=0
            v=tuple(x+s*2**j*y for x,y in zip(forms[u],forms[t]))
        forms.append(v)
        assert tuple(node['form'])==v
        low=sum(min(-128*x,127*x)for x in v)
        high=sum(max(-128*x,127*x)for x in v)
        w=node['width']
        assert -(1<<(w-1))<=low<=high<1<<(w-1)
    if c['root'] is None:assert all(x==0 for x in coeff)
    else:
        u,j,s=c['root']
        assert tuple(s*2**j*x for x in forms[u])==coeff
    assert c['add_sub_count']+c['saved_nodes']==max(c['original_terms']-1,0)

def vectors(q):
    a,b=q['a'],q['b'];n=len(a);k=len(b)
    reg=[(1,0,0,0,0)]
    def frame(seq,stall=False):
        for i,x in enumerate(seq):
            if stall and i%3==0:reg.extend([(0,0,-128,0,0),(0,0,127,0,0)])
            valid=int(i>=k-1)
            gold=sum(b[j]*seq[i-j]for j in range(k))if valid else 0
            reg.append((0,1,x,valid,gold))
    frame(a);frame(a,True)
    for i in range(k):
        frame(a[:i]);reg.append((1,i%2,127,0,0));frame(a)
    # Extreme assignments exercise partial-width bounds using the same fixed taps.
    for seq in [[-128]*n,[127]*n,[-128 if c>=0 else 127 for c in b[::-1]]+[0]*(n-k),
                [127 if c>=0 else -128 for c in b[::-1]]+[0]*(n-k)]:frame(seq)
    return reg

def one(q,g,mapped=False):
    rtl,cert=generate(q,g);replay(json.loads(json.dumps(cert)))
    # Frame data only appears on pins; the emitted design cannot use its values.
    assert rtl==generate(dict(q,a=[0]*len(q['a'])),g)[0]
    assert cert['rtl_sha256']==hashlib.sha256(rtl.encode()).hexdigest()
    n=prove(q,'derived',rtl=rtl)
    seq=vectors(q)
    with tempfile.TemporaryDirectory(dir=here)as path:
        d=Path(path)
        (d/'input.sv').write_text(rtl)
        (d/'test.txt').write_text(''.join('%s %s %s %s %s\n'%s for s in seq))
        sp=lambda a:subprocess.run(a,cwd=d,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,check=True)
        sp(['iverilog','-g2012','-s','tb','-DGATE','-o','sim',old/'verification/tb.sv','input.sv'])
        sim=sp(['vvp','sim','+VECTORS=test.txt']).stdout
        valid=sum(v[3]for v in seq)
        assert f'PASS ticks={len(seq)} valid={valid}' in sim
        hist=None
        if mapped:
            sp(['yosys','-Q','-q','-p','read_verilog -sv input.sv; synth -top stencil; clean -purge; check -assert; write_json net.json'])
            m=json.loads((d/'net.json').read_text())['modules']['stencil']
            hist=tuple(sorted(Counter(u['type']for u in m['cells'].values()).items()))
    return dict(genes=g,rtl=cert['rtl_sha256'],forms=n,checks=valid,ticks=len(seq),depth=cert['depth'],
                adds=cert['add_sub_count'],saved=cert['saved_nodes'],cell_histogram=hist)

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--synth',action='store_true',help='Also compare generic mapped cell histograms.')
    p.add_argument('--extra',type=int,default=0)
    a=p.parse_args();rng=random.Random(33108)
    gs=genes0+[[rng.randrange(256)for _ in range(4)]for _ in range(a.extra)]
    for tag in tags:
        q=json.loads((old/'workloads'/(tag+'.json')).read_text())
        checks=[one(q,g,a.synth) for g in gs]
        print(json.dumps(dict(case=tag,runs=len(checks),unique_rtl=len(set(x['rtl']for x in checks)),
            unique_cell_histograms=len(set(x['cell_histogram']for x in checks))if a.synth else None,
            ticks=sum(x['ticks']for x in checks),outputs=sum(x['checks']for x in checks),
            forms=sum(x['forms']for x in checks),max_saved=max(x['saved'] for x in checks))),flush=True)
    # Verify that a bad output sign and an early valid both fail the independent proof.
    q=json.loads((old/'workloads/fir6.json').read_text())
    rtl,c=generate(q,genes0[0]);bad=0
    for a,b in [('result<=y;','result<=-y;'),("pos >= 5'd5","pos >= 5'd4")]:
        assert a in rtl
        try:prove(q,'derived',rtl=rtl.replace(a,b))
        except AssertionError as e:
            assert e.args[0][0] in ('valid','coefficients');bad+=1
    assert bad==2;print('Detected both faults')
if __name__=='__main__':main()
