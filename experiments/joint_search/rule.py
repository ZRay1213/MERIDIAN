"""Extract a two-group linear rewrite from an actual DAG and recompile for new coefficients."""
from joint import *
from test_fir_search import replay
from collections import Counter
def extract_rule(c):
    replay(c)
    terms=c['nodes'];u,shift,sign=c['root']
    # Backpropagate signed powers of two to get each intermediate's coefficient at the output.
    weight=Counter({u:sign*(1<<shift)});parents=Counter()
    for node in reversed(terms[c['taps']:]):
        i=node['id'];a,b,k,s=node['op']
        parents[a]+=1;parents[b]+=1
        weight[a]+=weight[i];weight[b]+=weight[i]*s*(1<<k)
    assert [weight[i]for i in range(c['taps'])]==c['coefficients']
    for node in reversed(terms[c['taps']:]):
        i=node['id'];a,b,k,s=node['op']
        if not weight[i] or parents[i]<2:continue
        A,B=terms[a]['form'],terms[b]['form']
        if all(x in (0,1) and y in (0,1) and x+y==1 for x,y in zip(A,B)) and sum(A) and sum(B):
            if len({v for v,x in zip(c['coefficients'],A)if x})!=1:continue
            if len({v for v,y in zip(c['coefficients'],B)if y})!=1:continue
            return dict(kind='linear_pair',factor=s*(1<<k),weight=weight[i])
    raise ValueError('No shared two-group cut')
def compile_rule(q,r):
    if set(r)!={'kind','factor','weight'} or r['kind']!='linear_pair':raise ValueError('unsupported rule')
    t,h=r['weight'],r['factor']
    if any(type(x)!=int or not 1<=abs(x)<=255 for x in (t,h)) or abs(h)&(abs(h)-1):raise ValueError('invalid scale')
    L,b=fir._params(parse(q));K=len(b)
    if len(set(b))!=2:raise ValueError('exactly two tap values required')
    # Select which group goes first by residual signed-digit cost only.
    def estimate(pair):
        a,d=pair
        return sum(len(list(fir._digits(v))) for v in (a-t,d-t*h))
    a,d=min([sorted(set(b)),sorted(set(b),reverse=True)],key=estimate)
    left,right=a-t,d-t*h
    if (t+left,t*h+right)!=(a,d):raise ValueError('failed identity')
    A=[j for j,x in enumerate(b) if x==a];B=[j for j,x in enumerate(b) if x==d]
    # The only accepted proposal fields are integers, never Verilog fragments.
    taps=['x'+str(j) for j in range(K)]
    expr=lambda indices:fir._tree(taps[j]for j in indices)
    # Bound absolute values at every partial signed-digit accumulation.
    scale=lambda n:sum(1<<j for _,j in fir._digits(n))
    mag=128*(len(A)+abs(h)*len(B))
    peak=max(mag,scale(t)*mag+128*(scale(left)*len(A)+scale(right)*len(B)))
    width=1+peak.bit_length()
    if width>32:raise ValueError('temporary arithmetic exceeds 32 bits')
    # The fixed streaming shell comes from the original FIR compiler.
    orig=fir.generate(q,'baseline');front,rest=orig.split('  wire signed ',1)
    body='  always @(posedge clk)'+rest.split('  always @(posedge clk)',1)[1]
    decl=[f'  wire signed [{width-1}:0] x0=pixel;']
    for i in range(1,K):
        decl.append(f'  reg signed [7:0] d{i};')
        decl.append(f'  wire signed [{width-1}:0] x{i}=d{i};')
    for var,formula in [('u',expr(A)),('v',expr(B)),('common','u + '+fir._scaled('v',h))]:
        decl.append(f'  (* keep *) wire signed [{width-1}:0] {var} = {formula};')
    formula=fir._tree(fir._scaled(name,value)for name,value in [('v',right),('u',left),('common',t)] if value)
    decl.append(f'  wire signed [{fir._width(b)-1}:0] y = {formula};')
    rtl=front+'\n'.join(decl)+'\n'+body
    return rtl,dict(groups=[A,B],coefficients=[a,d],residuals=[left,right],width=width,rule=r)
def demo(root,p):
    src=read(BASE/'evidence/selected/f2.json')
    r=extract_rule(src['certificate'])
    import random
    rng=random.Random(412019)
    q=dict(op='fir',a=[rng.randint(-128,127)for _ in range(34)],b=[13,-25,13,-25,13,-25,-25])
    rtl,info=compile_rule(q,r);pr=proof(q,rtl,'derived')
    print(info,pr,flush=True)
    if root is None:return
    verify_platform(p)
    root.mkdir(parents=True);init(q,root)
    save(root/'rewrite.json',info)
    def run(k):
        d=root/k
        if k=='transferred':
            design(q,k,d,p,P['seed'],rtl)
            route(d,p,read(root/'geometry.json'))
        else:front(q,root,k,p)
        m=measure(q,d,p)
        accept(q,d,p,m,proof(q,(d/'dut.sv').read_text(),k))
        print(k,m['feasible'],flush=True)
    run('baseline')
    parallel(old_names(q)[1:]+['transferred'],run,4)
if __name__=='__main__':
    if not __debug__:raise SystemExit('assertions required')
    demo(Path(sys.argv[1]).resolve() if len(sys.argv)>1 else None,Path(os.environ.get('PDK','.')))
