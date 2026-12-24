"""Hierarchical LVS, part A. Extract standard-cell MOS devices directly from the stream."""
from kdb import *
from collections import Counter,defaultdict
def lib():
    cdl=P('nangate.cdl').read_text().replace('\n+',' ')
    return {n:(pins.split(),[s.split() for s in body.splitlines() if s.startswith('M')]) for n,pins,body in re.findall(r'(?ims)^\.SUBCKT (\S+) ([^\n]+)\n(.*?)^\.ENDS',cdl)}
def access(l,scale):
    import os
    lef=P(os.environ.get('MERIDIAN_CELL_LEF','../phys/pd/NangateOpenCellLibrary.macro.lef')).read_text()
    pins={}
    for body in lef.split('\nMACRO ')[1:]:
        n=body.split()[0]
        pins[n]={}
        for sec in re.split(r'\n\s+PIN ',body)[1:]:
            name=sec.split()[0]
            vals=re.findall(r'\b(RECT|POLYGON)\s+([0-9.\- \t\n]+);',sec.split('END '+name)[0])
            if not vals:continue
            typ,pts=vals[0]
            xy=[round(float(v)*scale) for v in pts.split()]
            if typ=='RECT':poly=db.Polygon(db.Box(*xy))
            else:poly=db.Polygon([db.Point(*p)for p in zip(xy[0::2],xy[1::2])])
            point=max(poly.decompose_trapezoids(),key=lambda t:t.area()).bbox().center()
            assert poly.inside(point)
            pins[n][name]=point
    return pins
def extract(l,name,pins,verbose=False):
    c=l.cell(name)
    engine=db.LayoutToNetlist(name,l.dbu)
    def layer(index):return db.Region(c.begin_shapes_rec(l.layer(index,0))).merged()
    a,poly,ct,m=map(layer,[1,9,10,11])
    data={'poly':poly,'ct':ct,'m':m}
    for i,typ in [(4,'N'),(5,'P')]:
        active=a&layer(i)
        data[typ]=active-poly;data[typ+'G']=active&poly
    for n,r in data.items():
        engine.register(r,n)
    for typ in ('N','P'):
        engine.extract_devices(db.DeviceExtractorMOS3Transistor(typ),{'SD':data[typ],'G':data[typ+'G'],'tG':poly})
    for r in [m,ct,poly,data['N'],data['P']]:engine.connect(r)
    for r in [m,poly,data['N'],data['P']]:engine.connect(r,ct)
    engine.extract_netlist()
    top=engine.netlist().top_circuit()
    if verbose:print(str(top)[:500])
    pi={p:engine.probe_net(m,point).cluster_id for p,point in pins.items()}
    dev=[]
    for d in top.each_device():
        nets=[d.net_for_terminal(t).cluster_id for t in ('S','G','D')]
        dev.append((d.device_class().name,round(1000*d.parameter('W')),round(1000*d.parameter('L')),*nets))
    return pi,dev
if __name__=='__main__':
    l=db.Layout();l.read('../phys/pd/NangateOpenCellLibrary.gds')
    a=access(l,1/l.dbu)
    print(l.dbu,len(a),len(lib()))
    for name in ['INV_X1','DFF_X1']:
        print(name,lib()[name][0],a[name])
        print(extract(l,name,a[name],True))
def ref_devices(lines):
    rows=[]
    for row in lines:
        _,d,g,s,b,typ,w,l=row[:8]
        assert b==('VDD' if typ[0]=='P' else 'VSS')
        size=lambda f:round(1000*float(f.split('=')[1].upper().removesuffix('U')))
        rows.append((typ[0],size(w),size(l),s,g,d))
    return rows
def match(pi,layout,reference):
    # Search an exact net bijection with fixed ports. Source/drain symmetry only.
    if len(set(pi.values()))!=len(pi) or len(layout)!=len(reference):return False
    def roles(devs):
        r=defaultdict(list)
        for t,w,l,s,g,d in devs:
            for k,a in [('S',s),('G',g),('S',d)]:r[a].append((k,t,w,l))
        return {k:sorted(v) for k,v in r.items()}
    x,y=roles(layout),roles(reference)
    if len(x)!=len(y):return False
    m={v:k for k,v in pi.items()}
    if any(x.get(n)!=y.get(a) for n,a in m.items()):return False
    def edges(devs,rename):
        k=Counter()
        for t,w,l,s,g,d in devs:
            if s in rename and g in rename and d in rename:
                k[t,w,l,rename[g],tuple(sorted((rename[s],rename[d])))]+=1
        return k
    desired=edges(reference,{q:q for q in y})
    valid={k:{v for v in y if y[v]==x[k]} for k in x}
    def dfs():
        if edges(layout,m)-desired:return False
        todo=[k for k in x if k not in m]
        if not todo:return True
        u=min(todo,key=lambda n:len(valid[n]-set(m.values())))
        for other in sorted(valid[u]-set(m.values())):
            m[u]=other
            if dfs():return True
            del m[u]
        return False
    return dfs()
def masters(l,used):
    a=access(l,1/l.dbu);library=lib();out={}
    for n in sorted(used):
        p,d=library[n]
        try:
            assert set(p)==set(a[n])
            pi,dev=extract(l,n,a[n]);ref=ref_devices(d)
            ok=match(pi,dev,ref)
            out[n]={'pass':ok,'mos':len(dev),'reference':len(ref),'instances':used[n],'negative_drop_one_rejected':not match(pi,dev[1:],ref)}
        except Exception as e:out[n]={'pass':False,'error':repr(e)}
    return out
