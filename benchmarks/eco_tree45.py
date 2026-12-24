"""Canonical signal wires for incremental OpenDB / OpenRCX import."""
import re
from collections import defaultdict
from compare45 import require

def describe(line):
    m=re.fullmatch(r'metal(\d+) (?:TAPER )?\( (\d+) (\d+)(?: \d+)? \) (?:\( ([*\d]+) ([*\d]+)(?: \d+)? \)|(via\S+))',line)
    require(m is not None,line)
    l,x,y,u,v,via=m.groups()
    l,x,y=int(l),int(x),int(y)
    return (x,y,l),(x,y,l+1) if via else (x if u=='*' else int(u),y if v=='*' else int(v),l)
def seg(a,b):
    x,y,l=a;u,v,_=b
    return f'metal{l} ( {min(x,u)} {min(y,v)} ) ( '+(str(max(x,u)) if y==v else '*')+' '+(str(max(y,v)) if x==u else '*')+' )'

def graph(lines):
    pieces=[(*describe(line),line)for line in lines]
    pts=set(p for a,b,_ in pieces for p in [a,b])
    for a,b,_ in pieces:
        if a[1:]!=b[1:]:continue
        for u,v,_ in pieces:
            if u[0]!=v[0] or u[2]!=v[2] or u[2]!=a[2]:continue
            if min(a[0],b[0])<=u[0]<=max(a[0],b[0]) and min(u[1],v[1])<=a[1]<=max(u[1],v[1]):
                pts.add((u[0],a[1],a[2]))
    edges={}
    for a,b,ln in pieces:
        if a[2]!=b[2]:
            edges[a,b]=ln
            continue
        x,y,z=a;u,v,_=b
        hits=sorted(p for p in pts if z==p[2] and min(x,u)<=p[0]<=max(x,u) and min(y,v)<=p[1]<=max(y,v))
        for h,j in zip(hits,hits[1:]):edges[h,j]=seg(h,j)
    return edges

def tree(lines):
    edges=graph(lines)
    # Preserve every via1 tap. Remove cycles and now-unused trunk ends.
    parent={}
    def root(p):
        while p!=parent.setdefault(p,p):
            parent[p]=parent[parent[p]]
            p=parent[p]
        return p
    nbr=defaultdict(set)
    for a,b in sorted(edges,key=lambda e:(e[0][2]==e[1][2],abs(e[0][0]-e[1][0])+abs(e[0][1]-e[1][1]),e)):
        r,s=root(a),root(b)
        if r==s:continue
        parent[r]=s
        nbr[a].add(b);nbr[b].add(a)
    prune=[p for p in nbr if p[2]!=1 and len(nbr[p])<=1]
    while prune:
        a=prune.pop()
        if len(nbr[a])==1:
            b=nbr[a].pop()
            nbr[b].remove(a)
            if b[2]!=1 and len(nbr[b])==1:prune.append(b)
    for a in list(nbr):
        if len(nbr[a])!=2:continue
        b,c=sorted(nbr[a])
        if b[2]!=c[2] or b[2]!=a[2] or (b[0]!=c[0] and b[1]!=c[1]):continue
        nbr[a].clear();nbr[b].remove(a);nbr[c].remove(a)
        nbr[b].add(c);nbr[c].add(b);edges[b,c]=seg(b,c)
    return [edges[a,b] for a in sorted(nbr) for b in sorted(nbr[a]) if a<b]

def check_tree(lines,terminals):
    """Lower bound on disconnected physical groups after allowing several
    contacts to meet on each M1 pin. Not a substitute for extracted LVS."""
    edges=graph(lines)
    nbr=defaultdict(set)
    for a,b in edges:
        nbr[a].add(b);nbr[b].add(a)
    pins=sum(a[2]==1 for a in nbr)
    groups=0
    while nbr:
        q=[next(iter(nbr))]
        groups+=1
        while q:
            a=q.pop()
            if a in nbr:q.extend(nbr.pop(a))
    require(groups>=1 and pins>=terminals and groups<=pins-terminals+1,
            f'detached tree: {groups} groups, {pins} contacts, {terminals} logical endpoints')
