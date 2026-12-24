"""Typed proposals, deterministic residual synthesis and exact integer obligations."""
from backend import *
import itertools
H=[-8,-5,-4,-3,-2,-1,1,2,3,4,5,8]
M=[-4,-2,-1,0,1,2,4]
def weights(q):
    return [v for v,_ in linear._groups(linear._layout(q)[1])]
def obj(**props):
    return dict(type='object',properties=props,required=list(props),additionalProperties=False)
def enum(values):
    return dict(type='integer' if type(values[0])==int else 'string',enum=list(values))
def pairs(q):
    n=len(weights(q))
    return [f'{i},{j}' for i in range(n) for j in range(n) if i!=j]
def schema(q):
    four=enum(range(4))
    if q['op']=='matmul':
        return obj(h=enum(M),motion=four,cut=four,order=enum(range(min(24,math.factorial(len(q['b']))))),tree=four)
    n=len(weights(q))
    return obj(program=dict(type='array',minItems=0,maxItems=min(3,n-1),
             items=obj(pair=enum(pairs(q) or ['0,0']),h=enum(H),t=dict(type='integer',minimum=1,maximum=128))),
             residual=dict(type='array',items=dict(type='integer',minimum=-2048,maximum=2048),minItems=n,maxItems=n),
             tree=enum([0,1,2]),late=dict(type='boolean'))
def instruction(q):
    if q['op']=='matmul':
        return f"""Dynamic signed INT8 MatMul M,K,N={matmul.shape(q)}, single byte bus A then B then M*N output beats. Design one exact reassociation and register schedule. Pair successive products ab+cd using (a+h*c)*b + c*(d-h*b); h=0 direct. Extra width costs area. order = lexicographic permutation rank of K axes. motion 0 read both by index, 1 rotate A, 2 rotate B, 3 rotate both. cut 0 no pipeline, 1 latch products, 2 latch group sums, 3 latch inputs. tree 0 balanced, 1 left, 2 right, 3 split. Vary motion and cut if needed. Preserve cycle count."""
    w=weights(q)
    return f"""Streaming {q['op']} signed INT8. Signed sample groups G represent equal absolute weights with signs folded into each group. Target ascending group index 0 to {len(w)-1}, weights W={w}. Invent a short shared arithmetic DAG computing sum(W[i]*G[i]). Each program entry pair='i,j' contributes t*(G[i]+h*G[j]). One to three reusable bases allowed or [] for separate signed-digit multipliers. You choose which groups interact, h, t and reduction scheduling. Include explicit residual vector W minus all contributions. Prefer residuals zero or signed powers of two, t cheap to shift, avoid large cancellation. tree 0 balanced,1 arrival,2 width. late true groups current sample last. Signed power-of-two terms lower to shifts and adds."""
def observations(rec,b):
    m=rec['metrics']
    if not m.get('feasible'):return {'failed':[k for k,v in m['checks'].items() if not v]}
    return dict(cost=round(cost(m,b),5),area=m['area'],energy=m['energy'],period=m['period'],wire=m['wire'],fanout=m['max_fanout'],depth=m['logic_depth'],start=m['start'])
def prompt(q,b,hist,rules,seed,frozen):
    seen=[]
    for r in hist:
        a={'proposal':r['raw']}
        if not frozen:
            a.update(measured=r['observation'],verification=r.get('formal'))
        seen.append(a)
    payload=dict(baseline=observations(dict(metrics=b),b),transferred_rules=rules,attempted=seen,round=1+len(seen))
    text=instruction(q)+'\nChoose a new design. Adapt or reuse transferable rules when appropriate. No identical retry. Use only the JSON schema.\n'+json.dumps(payload,separators=(',',':'))
    return dict(messages=[dict(role='system',content='You synthesize verified hardware. Minimize geometric mean of normalized post-route area, energy per output, and period, baseline cost=1. Lower is better. Keep critical paths short and data movement local.'),dict(role='user',content=text)],seed=seed,schema=schema(q))
def infer(queue,name,x):
    f=queue/(name+'.ask');r=queue/(name+'.reply')
    if f.exists():
        if read(f)!=x:raise RuntimeError('request changed '+name)
    else:save(f,x)
    for _ in range(9000):
        if r.exists():
            reply=read(r)
            assert reply['model']==CFG['model']
            return reply
        time.sleep(.2)
    raise TimeoutError(name)
def complete(q,raw):
    if q['op']=='matmul':
        bilinear._schedule(raw)
        return raw,dict(status='integer shear; exact polynomial check in netlist')
    if type(raw)!=dict or set(raw)!={'program','tree','late','residual'}:raise ValueError('proposal keys')
    w=weights(q);res=w[:];terms=[]
    if len(raw['program'])>min(3,len(w)-1):raise ValueError('too many rows')
    for v in raw['program']:
        h,t=v['h'],v['t']
        if v['pair'] not in pairs(q) or type(h)!=int or h not in H or type(t)!=int or not 1<=t<=128:raise ValueError('invalid basis')
        i,j=map(int,v['pair'].split(','));res[i]-=t;res[j]-=h*t
        terms.append([i,j,h,t])
    supplied=raw['residual']
    if supplied is None:status={'status':'completed by construction'}
    elif len(supplied)!=len(w) or any(type(x)!=int for x in supplied):raise ValueError('residual size/type')
    elif res==supplied:status={'status':'exact'}
    else:
        j=next(i for i,(a,b) in enumerate(zip(res,supplied))if a!=b)
        status={'status':'counterexample; compiler solved residual','one_hot_group':j,'expected':w[j],'actual':w[j]+supplied[j]-res[j],'corrected':res}
    spec=dict(program=terms,residual=res,tree=raw['tree'],late=raw['late'])
    linear._decode(w,spec)
    return spec,status
