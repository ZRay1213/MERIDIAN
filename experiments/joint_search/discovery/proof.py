"""Independently ask Z3 for exact integer counterexamples; the post-proc proof checks hardware widths."""
from language import *
def integer(k):
    if type(k)!=int:raise TypeError(k)
    return str(k) if k>=0 else f'(- {-k})'
def miter(q,spec):
    if q['op']=='matmul':
        h=integer(spec['h']);names=list('abcd')
        lhs='(+ (* a b) (* c d))'
        rhs=f'(+ (* (+ a (* {h} c)) b) (* c (- d (* {h} b))))'
    else:
        w=weights(q);names=[f'g{i}' for i in range(len(w))]
        values=lambda cs:[f'(* {integer(c)} {n})'for c,n in zip(cs,names,strict=True)]
        lhs='(+ 0 '+' '.join(values(w))+')'
        terms=values(spec['residual'])
        for i,j,h,t in spec['program']:
            terms.append(f'(* {integer(t)} (+ g{i} (* {integer(h)} g{j})))')
        rhs='(+ 0 '+' '.join(terms)+')'
    return '\n'.join([f'(declare-const {n} Int)'for n in names]+[f'(assert (not (= {lhs} {rhs})))','(check-sat-using (then (using-params simplify :som true) smt))',''])
def prove_math(q,spec):
    src=miter(q,spec)
    run=sp.run(['z3','-in'],input=src,text=True,capture_output=True,timeout=10,check=True)
    if run.stdout.strip()!='unsat':raise ValueError('unproved algebra '+run.stdout[:100])
    return {'sha256':hashlib.sha256(src.encode()).hexdigest(),'negated_identity':'unsat'}
