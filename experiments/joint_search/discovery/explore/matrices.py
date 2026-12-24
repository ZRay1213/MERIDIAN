"""Coefficient certificate and independent exact integer polynomial checks."""
import subprocess
import hashlib

def inspect(spec):
    if not isinstance(spec,dict) or set(spec) != {"P","Q"}:
        return dict(accepted=False,reason="expected two integer matrices P and Q")
    P,Q=spec["P"],spec["Q"]
    if not all(type(x) is list and len(x)==2 and
               all(type(r) is list and len(r)==2 and all(type(c) is int for c in r) for r in x) for x in (P,Q)):
        return dict(accepted=False,reason="expected integer matrices of size 2 by 2")
    coeff=[[sum(P[r][i]*Q[r][j] for r in range(2)) for j in range(2)] for i in range(2)]
    out=dict(accepted=False,PtQ=coeff)
    for i in range(2):
        for j in range(2):
            if coeff[i][j]!=int(i==j):
                x,y=[int(i==s) for s in range(2)],[int(j==s) for s in range(2)]
                return dict(out,reason="wrong coefficient",counterexample=dict(x=x,y=y,actual=coeff[i][j],expected=int(i==j)))
    if any(not any(all(r) for r in mat) for mat in (P,Q)):
        return dict(out,reason="identity or signed permutation. No row mixes both inputs")
    return dict(out,accepted=True)

def miter(spec):
    def term(k,v):
        literal = str(k) if k>=0 else f"(- {-k})"
        return f"(* {literal} {v})"
    def form(row,names):
        return "(+ "+" ".join(term(k,v) for k,v in zip(row,names,strict=True))+")"
    parts=[f"(* {form(x,'ac')} {form(y,'bd')})" for x,y in zip(spec["P"],spec["Q"],strict=True)]
    program=[f"(declare-const {name} Int)" for name in "abcd"]
    program += ["(assert (not (= (+ (* a b) (* c d)) (+ "+" ".join(parts)+"))))",
                "(check-sat-using (then (using-params simplify :som true) smt))"]
    return "\n".join(program)+"\n"

def verify(spec):
    result=inspect(spec)
    if "PtQ" in result:
        script=miter(spec)
        run=subprocess.run(["z3","-in"],input=script,text=True,capture_output=True,check=True,timeout=10)
        verdict=run.stdout.strip()
        expected="sat" if "counterexample" in result else "unsat"
        if verdict!=expected:
            raise ValueError("Z3 discrepancy "+verdict)
        result.update(z3_negated_identity=verdict,z3_sha256=hashlib.sha256(script.encode()).hexdigest())
    return result
