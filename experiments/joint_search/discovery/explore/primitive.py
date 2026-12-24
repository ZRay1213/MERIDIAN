"""Compile exact two-product integer bases independently of their source."""
from matrices import verify
from quest import language as L
from bilinear import _bounds, _plus, _shell
import mm_search


def repair_P(P):
    """Explicit compiler-only completion. Never attribute this Q to the model."""
    (a,b),(c,d)=P
    det=a*d-b*c
    if abs(det)!=1:
        raise ValueError("P is not invertible over the integers")
    return dict(P=P,Q=[[det*d,-det*c],[-det*b,det*a]])


def generate(task, spec):
    check = verify(spec)
    if not check["accepted"]:
        raise ValueError(check)
    _,k,_=L.matmul.shape(task)
    if k<2:
        raise ValueError("at least two products required")
    shell, control = mm_search.generate(task,[0,0,0,0])
    prefix,suffix = _shell(shell,control["permutation"])
    cert=dict(spec=spec, algebra=check, schedule=[0,0,0,0], nodes=[],
              shape=control["shape"],accepted=control["accepted"], first=control["first_result"])
    body=[]
    def wire(name,expr,poly):
        b=_bounds(poly)
        body.append(f" wire signed [{b['bits']-1}:0] {name} = {expr};")
        cert["nodes"].append(dict(name=name,expr=expr,**b))
        return name,poly

    def form(axis,base,row,r):
        # Use an addition chain for each coefficient. Never multiply by constants.
        scaled=[]
        for j,c in enumerate(row):
            if not c:
                continue
            idx=base+j
            raw=f"{axis}{idx}"
            name=raw
            t=1
            for bit in bin(abs(c))[3:]:
                t*=2
                name,_=wire(f"t_{axis}{r}_{j}_{t}",f"{name} + {name}",{(idx,):t})
                if bit=="1":
                    t+=1
                    name,_=wire(f"t_{axis}{r}_{j}_{t}",f"{name} + {raw}",{(idx,):t})
            scaled.append((c,name,idx))
        poly={(idx,):c for c,name,idx in scaled}
        scaled.sort(reverse=True)
        expr=""
        for c,name,idx in scaled:
            if not expr:
                expr=name if c>0 else "0 - "+name
            else:
                expr+=(" + " if c>0 else " - ")+name
        return wire(f"u_{axis}{r}",expr,poly)

    products=[]
    for j in range(k):
        if j==k-1 and k%2:
            a,b,poly=f"x{j}",f"y{j}",{(j,j):1}
        else:
            a,x=form("x", j-j%2,spec["P"][j%2],j)
            b,y=form("y", j-j%2,spec["Q"][j%2],j)
            poly={u+v:c*d for u,c in x.items() for v,d in y.items()}
        products.append(wire(f"p{j}",f"{a} * {b}",poly))
    name,total = products[0]
    for j,(other,p) in enumerate(products[1:]):
        name,total = wire(f"s{j}",f"{name} + {other}",_plus(total,p))
    if name!=control["output"] or total!={(j,j):1 for j in range(k)}:
        raise ValueError("invalid generated product sum")
    return prefix+"\n".join(body)+"\n"+suffix, cert
