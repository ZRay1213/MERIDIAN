"""Extract conservative mixed-version wire and via conflicts from MERIDIAN's two v5 DEF route fragments."""
from collections import defaultdict
import re,hashlib
pat=re.compile(rb'  (?:\+ ROUTED|  NEW) metal(\d+) \( (\d+) (\d+) \) (?:\( (\d+) (\d+) \)|via(\d+)_\d+)(?: ;)?$')
def read(path):
    data={}
    for line in path.read_bytes().splitlines():
        if line.startswith(b' - '):
            name=line.split()[1].decode()
            if name in data: raise ValueError('duplicate net')
            data[name]=[line,[],0,0]
            continue
        if line in (b'END NETS',b'END DESIGN'):continue
        m=pat.fullmatch(line)
        if not m:
            if line==b' ;':continue
            raise ValueError(line)
        z,x,y,u,v,w=[int(n or 0) for n in m.groups()]
        d=data[name]
        if w:
            if w!=z: raise ValueError('unsupported via')
            d[1].extend([(l,x,y,x,y) for l in (z,z+1)])
            d[3]+=1
        else:
            if x!=u and y!=v: raise ValueError('non-Manhattan segment')
            d[1].append((z,min(x,u),min(y,v),max(x,u),max(y,v)))
            d[2]+=abs(x-u)+abs(y-v)
    return data
def tiles(seg):
    z,x,y,u,v=seg
    for a in range(x//2000,u//2000+1):
        for b in range(y//2000,v//2000+1):
            yield z,a,b
def intersect(a,b):
    return a[1]<=b[3] and b[1]<=a[3] and a[2]<=b[4] and b[2]<=a[4]
# Nangate45 v5 uses 2000 DBU/um. Expand each centerline by the maximum
# via landing half-size plus half a minimum spacing, including cut spacing.
# Strict box overlap permits equality at the spacing boundary.
HALO=(0,220,230,230,300,300,300,840,840,1680,1680)
def box(s):
    z,x,y,u,v=s
    h=HALO[z]
    return (z,x-h,y-h,u+h-1,v+h-1)

def extract(files):
    a,b=map(read,files)
    if not a or a.keys()!=b.keys() or any(a[n][0]!=b[n][0] for n in a): raise ValueError('endpoints')
    names=[n for n in a if a[n][1]!=b[n][1]]
    ids={n:i for i,n in enumerate(names)}
    edges=set()
    index=defaultdict(list)
    # Only cross-version combinations can create new interactions.
    # The homogeneous inputs still require separate physical qualification.
    for n in names:
        for s in a[n][1]:
            seg=box(s)
            for t in tiles(seg):
                index[t].append((ids[n],seg))
    for n in names:
        i=ids[n]
        for s in b[n][1]:
            seg=box(s)
            for t in tiles(seg):
                for j,r in index.get(t,()):
                    if i!=j and intersect(seg,r):
                        edges.add((i,j))
    nodes=[[n,*a[n][2:],*b[n][2:]] for n in names]
    return dict(core='ibex',dbu_per_um=2000,hashes=[hashlib.sha256(f.read_bytes()).hexdigest() for f in files],total_nets=len(a),nodes=nodes,edges=sorted(edges))

def blocks(raw):
    suffix=b'END NETS'
    body,tail=raw.split(suffix)
    matches=list(re.finditer(rb'(?m)^ - (\S+) ',body))
    if not matches or matches[0].start(): raise ValueError('NETS')
    return {m[1].decode():body[m.start():matches[i+1].start() if i<len(matches)-1 else len(body)] for i,m in enumerate(matches)},suffix+tail

def native(files,program):
    import subprocess
    raw=subprocess.run([program,*files],stdout=subprocess.PIPE,check=True).stdout
    lines=iter(raw.decode('ascii').splitlines())
    count=int(next(lines))
    nodes=[]
    for line in lines:
        if line=='EDGES': break
        name,l,u,r,v=line.split()
        nodes.append([name,int(l),int(u),int(r),int(v)])
    else: raise ValueError('missing edge section')
    edges=[tuple(map(int,s.split())) for s in lines]
    if any(i==j or min(i,j)<0 or max(i,j)>=len(nodes) for i,j in edges):
        raise ValueError('projected edge')
    return dict(core='ibex',dbu_per_um=2000,hashes=[hashlib.sha256(f.read_bytes()).hexdigest() for f in files],
                total_nets=count,nodes=nodes,edges=edges)
