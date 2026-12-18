from common import *
def app(c,q):return f'(t{c} {q})'
def choose(sel,opts):
    z=opts[-1]
    for j,v in reversed(list(enumerate(opts[:-1]))):z=f'(ite (= {sel} {bit(j,3)}) {v} {z})'
    return z
def solve(d,tag,obs,n,versus=None,horizon=5):
    # Moore machine with symbolic transition and output functions. No reset, expiry,
    # prefetch lifetime, or store policy in the constraints. State 0 is the start.
    s=['(set-logic QF_UFBV)','(set-option :timeout 25000)','(define-sort Q () (_ BitVec 2))']
    get=[]
    for c in ALPH+'D':
        r='Bool' if c=='D' else 'Q'
        s.append(f'(declare-fun t{c} (Q) {r})')
        for k in range(n):
            v=f'v{c}{k}';get.append(v)
            s.append(f'(define-fun {v} () {r} {app(c,bit(k))})')
            if c!='D':s.append(f'(assert (bvult {v} {bit(n)}))')
    for w,value in obs.items():
        q=bit(0)
        for c in w:q=app(c,q)
        s.append(f'(assert (= (tD {q}) {str(bool(value)).lower()}))')
    if versus is not None:
        h=versus
        def fn(c,v):
            vals=h[c]
            r='true' if c=='out' else bit(0)
            for k,e in enumerate(vals):
                ans=str(bool(e)).lower() if c=='out' else bit(e)
                r=f'(ite (= {v} {bit(k)}) {ans} {r})'
            return r
        s+=['(define-fun a0 () Q #b00)','(define-fun b0 () Q #b00)','(define-fun d0 () Bool true)']
        conditions=[]
        for j in range(horizon+1):
            a,b,e=f'a{j}',f'b{j}',f'e{j}'
            sel=fn('out',b)
            conditions.append(f'(and d{j} (xor (tD {a}) {sel}))')
            if j==horizon:break
            get.append(e)
            s+=[f'(declare-const {e} (_ BitVec 3))',f'(assert (bvult {e} #b101))',
                f'(define-fun a{j+1} () Q '+choose(e,[app(c,a) for c in ALPH])+')',
                f'(define-fun b{j+1} () Q '+choose(e,[fn(c,b) for c in ALPH])+')',
                f'(define-fun d{j+1} () Bool (ite (= {e} #b000) (and d{j} {sel}) (or (not (= {e} #b100)) d{j})))']
        s.append('(assert (or '+' '.join(conditions)+'))')
    s.append('(check-sat)')
    path=d/(tag+'.smt2')
    query='\n'.join(s)+'\n'
    def z3(body):
        put(path,body)
        return cmd(d,tag,['z3',path.name])
    # Single solver invocation. A model request is sent only on SAT.
    pr=sp.Popen(['z3','-in'],stdin=sp.PIPE,stdout=sp.PIPE,text=True,cwd=d)
    pr.stdin.write(query);pr.stdin.flush()
    verdict=pr.stdout.readline().strip()
    rest='(get-value ('+' '.join(get)+'))\n' if verdict=='sat' else ''
    reply=pr.communicate(input=rest+'(exit)\n',timeout=36)[0]
    put(path,query+rest);put(d/(tag+'.log'),verdict+'\n'+reply)
    if pr.returncode or verdict not in ('sat','unsat'):raise RuntimeError(tag+': '+verdict+reply[-350:])
    if verdict=='unsat':return None
    tokens=dict(re.findall(r'\((\w+) (true|false|#b[01]+)\)',reply))
    val=lambda name:int(tokens[name][2:],2) if tokens[name].startswith('#b') else int(tokens[name]=='true')
    h={('out' if c=='D' else c):[val(f'v{c}{k}') for k in range(n)] for c in ALPH+'D'}
    return h
def fit(d,tag,obs):
    for n in range(1,4):
        now=solve(d,tag+'-q'+str(n),obs,n)
        if now:return now
    raise ValueError('beyond three states')
def discover(d,model,base,feedback=None):
    d.mkdir(parents=True,exist_ok=True)
    obs={};trace=[];initial=None
    def ask(w,why):
        q,_=probe(w,base)
        got=model.ask([q])[0]
        labels=teach(w,got,base)
        assert all(obs.get(k,v)==v for k,v in labels.items())
        obs.update(labels)
        trace.append(dict(word=w,answer=got,labels=labels,source=why))
    ask('RPR','workload seed')
    if feedback:ask(feedback,'triage counterexample')
    for i in range(110):
        tag=f'{i:03d}'
        h=fit(d,tag,obs)
        if not initial:initial=h
        alt=solve(d,tag+'-miter',obs,3,h)
        if not alt:break
        w=shortest(h,alt)
        assert w and len(w)<=6 and w[:-1] not in obs,(w,h,alt)
        ask(w,'SMT disagreement')
        trace[-1].update(hypothesis=h,alternative=alt)
        dump(d/'queries.json',trace)
    else:raise ValueError('query budget')
    order=[0]
    for k in order:
        for c in ALPH:
            if h[c][k] not in order:order.append(h[c][k])
    h={**{c:[order.index(h[c][i]) for i in order] for c in ALPH},'out':[h['out'][i] for i in order]}
    assert all(h['L'][s]==0 and h['X'][s]==s for s in range(len(h['out']))),h
    dump(d/'spec.json',h);dump(d/'initial.json',initial);dump(d/'queries.json',trace)
    dump(d/'labels.json',obs)
    print(d.parent.name,len(trace),'queries',h,flush=True)
    return h
def holdout(d,h,model):
    # Exhaustive histories through 6 events (including final read) and disjoint longer strings.
    rng=random.Random(919)
    tests=[''.join(t)+'R' for i in range(6) for t in it.product(ALPH,repeat=i)]
    long=[''.join(rng.choices(ALPH,k=rng.randrange(7,25)))+'R' for _ in range(512)]
    data=[]
    for family,ws in [('short',tests),('long',long)]:
        for start in range(0,len(ws),64):
            batch=ws[start:start+64]
            result=model.ask([probe(w)[0] for w in batch])
            for word,ans in zip(batch,result):
                for pre,label in teach(word,ans).items():
                    q=0
                    for c in pre:q=h[c][q]
                    if h['out'][q]!=label:raise ValueError('independent history refuted model: '+word)
                data.append(dict(set=family,word=word,answer=' '.join(f'{x:08x}' for x in ans)))
    rows(d/'histories.csv',data)
    return len(data)
