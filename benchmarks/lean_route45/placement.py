"""Bounded same-row placement proposals on disjoint data nets of the retained parent."""
from collections import defaultdict
def require(ok,message):
    if not ok:raise ValueError(message)

def data_nets(path):
    lines=path.read_bytes().splitlines()
    i=22+int(lines[21])
    size=int(lines[i])
    i+=1
    result={}
    for _ in range(size):
        name,clk,n=lines[i].decode().split()
        i+=1
        pins=[tuple(map(int,x.split())) for x in lines[i:i+int(n)]]
        i+=len(pins)
        require(len(pins)==int(n) and name not in result,'route.db shape')
        result[name]=(clk,pins)
    return result

def span(pins):
    return sum(max(c)-min(c) for c in zip(*[p[1:3] for p in pins]))

def proposals(src,cells,nets,rows,width,sx,k,edits,place):
    require(1<=k<=15,'expected 1..15 local buffers')
    data=data_nets(src/'route.db')
    changed={e[0] for e in edits}
    uses=defaultdict(list)
    blocked=set(changed)
    for name,t in nets.items():
        pins=t[2::2]
        clk,coords=data[name]
        require(clk==t[1] and len(pins)==len(coords),'route.db pin mismatch')
        if clk!='0' or len(coords)<2 or changed.intersection(pins) or 'PIN' in pins:
            blocked.update(pins)
        for idx,inst in enumerate(pins):
            if inst.startswith('local_buf_'):uses[inst].append((name,idx))
    options=[]
    for inst,links in uses.items():
        if inst in blocked or len(links)!=2 or len({n for n,j in links})!=2:continue
        m,x,y,o=cells[inst]
        if not m.startswith('BUF_X'):continue
        size=width(m)
        for shift in (-2,2,-1,1):
            a=x+shift
            if a<0 or a+size>len(rows[y]):continue
            if any(rows[y][j] and not x<=j<x+size for j in range(a,a+size)):continue
            gain=0
            for name,j in links:
                pts=data[name][1].copy()
                z,u,v,w=pts[j]
                pts[j]=(z,u+shift*sx,v,w)
                gain+=span(data[name][1])-span(pts)
            if gain>0:options.append((-gain,inst,shift))
    used=set()
    picked=[]
    for cost,inst,shift in sorted(options):
        m,x,y,o=cells[inst]
        names={n for n,_ in uses[inst]}
        if names & used:continue
        size=width(m)
        a=x+shift
        if any(rows[y][j] and not x<=j<x+size for j in range(a,a+size)):continue
        place(x,y,size,0)
        place(a,y,size,1)
        cells[inst]=m,a,y,o
        used.update(names)
        picked.append(dict(cell=inst,nets=sorted(names),dx=shift*sx,gain=-cost))
        if len(picked)==k:break
    require(len(picked)==k,'insufficient free sites')
    offers=[dict(cell=i,dx=shift*sx,gain=-cost) for cost,i,shift in sorted(options)]
    return dict(moves=picked,offers=offers,options=len(options),gain=sum(v['gain'] for v in picked),
                upper_bound=sum(-c for c,_,_ in sorted(options)[:k]))

def validate(src,out,plan):
    before=data_nets(src/'route.db')
    after=data_nets(out/'route.db')
    seen=set()
    for move in plan['moves']:
        total=0
        for name in move['nets']:
            require(name not in seen,'overlapping moves')
            seen.add(name)
            clk,p=before[name]
            clk2,q=after[name]
            diff=[(a,b) for a,b in zip(p,q,strict=True) if a!=b]
            require(clk==clk2=='0' and len(diff)==1,'unexpected moved terminal')
            a,b=diff[0]
            require(a[0]==b[0]==1 and a[2:]==b[2:] and b[1]-a[1]==move['dx'],'pin mismatch')
            total+=span(p)-span(q)
        require(move['gain']==total>0,'incorrect HPWL gain')
    require(plan['gain']==sum(m['gain'] for m in plan['moves'])<=plan['upper_bound'],'gain mismatch')

def certificate(plan):
    """Primal and dual witness on the relaxed list of improving moves."""
    offers=plan['offers']
    chosen=plan['moves']
    k=len(chosen)
    keys={(m['cell'],m['dx'],m['gain']) for m in chosen}
    require(len(keys)==len({m['cell'] for m in chosen})==k and 0<k<=len(offers),'bad move set')
    require(len({n for m in chosen for n in m['nets']})==2*k,'shared net')
    values=[(m['cell'],m['dx'],m['gain']) for m in offers]
    require(len(values)==len(set(values))==plan['options'] and keys<=set(values),'offer list')
    price=sorted([v for i,d,v in values],reverse=True)[k-1]
    gain=sum(v for i,d,v in keys)
    bound=k*price+sum(max(v-price,0) for i,d,v in values)
    require(gain==plan['gain'] and bound==plan['upper_bound'] and gain<=bound,'invalid objective')
    # A greedily chosen set can be legal without attaining this relaxed bound.
    if gain!=bound:return None
    lines=[f'{len(offers)} {k} {price} {gain}']
    lines.extend(f'{v} {int((i,d,v) in keys)}' for i,d,v in values)
    return '\n'.join(lines)+'\n'
