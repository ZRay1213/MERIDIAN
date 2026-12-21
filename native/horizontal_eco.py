"""Handle horizontal M3 and M5 antenna markers from KLayout on Nangate45."""
from kdb import *
import hashlib,shutil,math
from collections import defaultdict

def horizontal(key):
    src=P('round2')/key/'olresume/result'
    dest=src.parent.parent/'antenna/result'
    text=(src/'final.def').read_text()
    assert 'UNITS DISTANCE MICRONS 2000 ;' in text
    header,nets=text.split('\nNETS ',1)
    markers=[]
    for item in (src/'final.lyrdb').read_text().split('<item>')[1:]:
        if not (layer:=re.search('<category>METAL([35])_ANTENNA</category>',item)):continue
        points=re.search(r'polygon: \(([^)]*)\)',item)[1].split(';')
        poly=db.Polygon([db.Point(*(round(float(n)*2000)for n in pair.split(',')))for pair in points])
        vals={n:float(v)for n,v in re.findall(r'\[#(\w+)\] float: ([\d.]+)',item)}
        markers.append((int(layer[1]),poly,vals))
    assert markers
    selected=defaultdict(list)
    hits=defaultdict(set)
    segs=re.compile(r'(?m)^( +(?:NEW|\+ ROUTED) metal([35]) )\( (\d+) (\d+) \) \( (\d+) \*(?: 0)? \) *$')
    for m in segs.finditer(nets):
        layer,b,y,t=map(int,m.groups()[1:])
        for i,(l,p,v)in enumerate(markers):
            if layer!=l or not p.inside(db.Point((b+t)//2,y)):continue
            start=nets.rfind('\n    - ',0,m.start())
            name=nets[start:start+250].split(None,2)[1]
            hits[i].add(name)
            selected[name].append((t-b,b,y,t,m,layer,v,i))
    assert len(hits)==len(markers) and all(len(v)==1 for v in hits.values()),hits
    layout=db.Layout();layout.read(str(src/'final.gds'))
    c=layout.top_cell()
    factor=layout.dbu*2000
    occ={}
    for n in range(16,23):
        occ[n]=[]
        for shape in db.Region(c.begin_shapes_rec(layout.layer(n,0))).each():
            b=shape.bbox()
            occ[n].append(tuple(round(x*factor)for x in (b.left,b.bottom,b.right,b.top)))
    def blocked(n,box,margin):
        x,y,X,Y=box
        return any(u<X+margin and U>x-margin and v<Y+margin and V>y-margin for u,v,U,V in occ[n])
    def up(x):return math.ceil((x-190)/560)*560+190
    def down(x):return math.floor((x-190)/560)*560+190
    def line(l,a,b,y):
        assert b>a
        return f'metal{l} ( {a} {y} ) ( {b} * )'
    edits=[]
    for net,results in sorted(selected.items()):
        length,b,y,t,m,layer,v,i=max(results,key=lambda o:o[0])
        assert all(q[6]['ratio']==v['ratio'] and q[5]==layer for q in results)
        assert not m[0].endswith('0 )')
        added=[]
        spans=[]
        if layer==5:
            # Pick the longest unobstructed M6 intervals across this M5 segment.
            # Each break adds two new square wire ends on both layers.
            lo=up(b+1680);hi=down(t-1680)
            occupied=[]
            for n in (20,21,22):
                for a,r,A,R in occ[n]:
                    if A>lo-1000 and a<hi+1000 and r<y+730 and R>y-730:occupied.append((a-730,A+730))
            windows=[]
            for a,z in sorted(occupied+[(hi,hi)]):
                if min(hi,down(a))>=lo+3360:windows.append((lo,min(hi,down(a))))
                lo=max(lo,up(z))
            goal=round(v['ametal']*2000/.14/1120)*560
            for a,z in sorted(windows,key=lambda p:p[0]-p[1]):
                need=goal-sum(u-s for s,u in spans)
                if need<=0:break
                use=min(z-a,max(3360,need))
                s=a+((z-a-use)//1120)*560
                spans.append((s,s+use))
            amount=sum(u-s for s,u in spans)
            print(net,windows,goal,spans,flush=True)
            assert (v['ametal']-(amount-len(spans)*280)*.14/2000)/v['agate']<297
            assert (amount+len(spans)*280)*.14/2000/v['agate']<297
            for a,z in spans:
                occ[21].append((a-140,y-140,z+140,y+140))
                added.append(line(6,a,z,y))
                for u in (a,z):
                    added.append(f'metal5 ( {u} {y} ) via5_0')
                    occ[20].append((u-140,y-140,u+140,y+140))
            target=6
        else:
            # M3 widths differ from M5. Equal areas would overfill M5.
            goal=up((v['ametal']-260*v['agate'])*2000/.07)-190
            assert goal*.14/2000/v['agate']<290
            def search():
                for dy in [n*s for n in range(840,7000,560)for s in (-1,1)]:
                    Y=y+dy
                    if (Y-140)%560:continue
                    for a in range(up(b+2800),t-goal-2800,560):
                        z=a+goal
                        r=(a-140,Y-140,z+140,Y+140)
                        if any(blocked(n,r,590)for n in (18,19,20)):continue
                        boxes=[(x-140,min(y,Y)-140,x+140,max(y,Y)+140)for x in (a,z)]
                        if any(blocked(n,g,560)for g in boxes for n in (16,17,18)):continue
                        yield a,z,Y,r,boxes
            a,z,Y,r,boxes=next(search())
            spans=[(a,z)]
            occ[19].append(r);occ[17].extend(boxes)
            added.append(line(5,a,z,Y))
            for u in (a,z):
                added.extend([f'metal3 ( {u} {y} ) via3_2',f'metal4 ( {u} {min(y,Y)} ) ( * {max(y,Y)} )',f'metal4 ( {u} {Y} ) via4_0'])
            target=5
        prev=b
        for a,z in sorted(spans):
            added.append(line(layer,prev,a,y));prev=z
        added.append(line(layer,prev,t,y))
        new=m[1].split('metal')[0]+'\n      NEW '.join(added)
        assert nets.count(m[0]+'\n')==1
        nets=nets.replace(m[0]+'\n',new+'\n')
        edits.append(dict(net=net,markers=len(set(q[7]for q in results)),original=m[0],replacement=new,ratio=v['ratio'],
              source_layer=layer,target_layer=target,new_vias=sum(' via'in s for s in added),moved_um=sum(z-a for a,z in spans)/2000))
    data=header+'\nNETS '+nets
    revert=data
    for ed in edits:revert=revert.replace(ed['replacement'],ed['original'])
    assert revert==text
    dest.mkdir(parents=True,exist_ok=True)
    final=dest/'final.def'
    if final.exists():assert final.read_text()==data
    final.write_bytes(data.encode())
    for name in ('final.cdl','final.v'):shutil.copyfile(src/name,dest/name)
    sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
    report=dict(source=sha(src/'final.def'),written=sha(final),undo_equals_source=True,edits=edits)
    (dest/'edits.json').write_bytes(json.dumps(report,indent=2).encode())
    for ed in edits:print(ed['net'],ed['new_vias'],ed['moved_um'])
if __name__=='__main__':horizontal(sys.argv[1])
