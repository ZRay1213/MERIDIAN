"""Binary routing candidate solver. Dinic plus an independent cut/flow equality check."""
from collections import deque

def problem(d,via=1000):
    diff=[b-a+via*(v-u) for name,a,u,b,v in d['nodes']]
    return diff,d['edges']
def network(d,edges):
    if any(type(i)!=int or not 0<=i<len(d) for e in edges for i in e):
        raise ValueError('bad vertex')
    s,t=len(d),len(d)+1
    big=sum(abs(v) for v in d)+1
    return [(s,i,-v) if v<0 else (i,t,v) for i,v in enumerate(d) if v]+[(i,j,big) for i,j in edges]
def solve(d,edges):
    s,t=len(d),len(d)+1
    arcs=network(d,edges)
    adj=[[] for _ in range(t+1)]
    for i,j,w in arcs:
        a=[j,w,None];b=[i,0,a];a[2]=b
        adj[i].append(a);adj[j].append(b)
    def push(v,lim):
        # Deep implication chains can exceed Python's recursion limit.
        path=[]
        while v!=t:
            while pos[v]<len(adj[v]):
                a=adj[v][pos[v]]
                if a[1] and lv[a[0]]==lv[v]+1:
                    path.append((v,a,lim))
                    v,lim=a[0],min(lim,a[1])
                    break
                pos[v]+=1
            else:
                if not path:return 0
                v,_,lim=path.pop()
                pos[v]+=1
        for _,a,_ in path:
            a[1]-=lim
            a[2][1]+=lim
        return lim
    total=sum(abs(v) for v in d)
    while True:
        lv=[-1]*(t+1);lv[s]=0;q=deque([s])
        while q:
            u=q.popleft()
            for v,w,_ in adj[u]:
                if w and lv[v]<0:lv[v]=lv[u]+1;q.append(v)
        if lv[t]<0:break
        pos=[0]*(t+1)
        while push(s,total):pass
    # Both orientations can occur. Recover forward flows from paired residuals by arc order.
    curs=[0]*(t+1);values=[]
    for i,j,w in arcs:
        values.append(adj[i][curs[i]][2][1]);curs[i]+=1;curs[j]+=1
    for row in adj:
        for a in row:a[2]=None
    return dict(x=[int(l>=0) for l in lv[:s]],flow=values)
def verify(d,e,cert):
    x=cert['x'];s,t=len(d),len(d)+1
    arcs=network(d,e)
    if len(x)!=s or any(type(i)!=int or i not in (0,1) for i in x) or any(x[i]>x[j] for i,j in e):raise ValueError('infeasible')
    y=x+[1,0];balance=[0]*(t+1);cut=0
    for (i,j,w),f in zip(arcs,cert['flow'],strict=True):
        if type(f)!=int or f<0 or f>w:raise ValueError('capacity')
        balance[i]-=f;balance[j]+=f
        if y[i]>y[j]:cut+=w
    cost=sum(a*b for a,b in zip(d,x))
    if balance!=[0]*s+[-cut,cut] or cost!=cut+sum(min(v,0) for v in d):raise ValueError('duality')
    return cost
