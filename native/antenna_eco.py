"""Select track-aligned M4-to-M6 bridges from actual KLayout antenna polygons."""
from kdb import *
from collections import defaultdict
import hashlib,shutil
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def markers(f):
    out=[]
    for item in f.read_text().split('<item>')[1:]:
        name=re.search(r'<category>(.*?)</category>',item)[1]
        if name!='METAL4_ANTENNA':continue
        poly=re.search(r'polygon: \(([^)]*)\)',item)[1]
        a=[list(map(float,p.split(',')))for p in poly.split(';')]
        x,y=zip(*a)
        nums={n:float(v)for n,v in re.findall(r'\[#(\w+)\] float: ([\d.]+)',item)}
        out.append(dict(box=[min(x),min(y),max(x),max(y)],**nums))
    return out
def prepare(key):
    run=P('round2')/key;src=run/'olresume/result';dest=run/'antenna/result'
    text=(src/'final.def').read_text();dbu=int(re.search(r'UNITS DISTANCE MICRONS (\d+)',text)[1]);assert dbu==2000
    header,nets=text.split('\nNETS ',1)
    found=markers(src/'final.lyrdb')
    assert found
    l=db.Layout();l.read(str(src/'final.gds'));c=l.top_cell()
    scale=l.dbu*dbu
    # Conservative occupancy of M5 and M6 with all vias, including power structures.
    occ={i:[] for i in range(18,23)}
    for layer,boxes in occ.items():
        region=db.Region(c.begin_shapes_rec(l.layer(layer,0)))
        for shape in region.each():
            b=shape.bbox();boxes.append(tuple(round(scale*v)for v in [b.left,b.bottom,b.right,b.top]))
    seen=defaultdict(list)
    segments=re.compile(r'(?m)^( +(?:NEW|\+ ROUTED) metal4 )\( (\d+) (\d+) \) \( \* (\d+) \) *$')
    for m in segments.finditer(nets):
        x,b,t=map(int,m.groups()[1:])
        for v in found:
            x0,y0,x1,y1=[round(q*dbu)for q in v['box']]
            if abs(2*x-x0-x1)>2 or abs(b-y0-140)>2 or abs(t-y1+140)>2:continue
            start=nets.rfind('\n    - ',0,m.start())
            net=nets[start:].split(None,2)[1];seen[net].append((t-b,x,b,t,m,v))
    assert sum(map(len,seen.values()))==len(found),(list(seen.keys()),found)
    edits=[]
    def conflicts(box,objects,space):
        x,y,X,Y=box
        return any(not(a>=X+space or b>=Y+space or c<=x-space or d<=y-space)for a,b,c,d in objects)
    for net,parts in sorted(seen.items()):
        length,x,b,t,segment,v=max(parts,key=lambda a:a[0])
        low=round(v['ametal']*dbu/0.14/2)
        goal=round(low/560)*560
        center=round(((b+t)/2-goal/2-140)/560)*560+140
        margin=560 if net=='clk'else 280
        nearby={i:[box for box in occ[i]if box[0]<x+15000 and box[2]>x-15000 and box[1]<t+3000 and box[3]>b-3000]for i in occ}
        def solutions():
            for delta in [0,-2,2,-5,5,-10,10]:
                piece=goal+delta*560
                if piece/2000*.14/v['agate']>=294 or (v['ametal']-(piece-280)/2000*.14)/v['agate']>=294:continue
                for hop in [u*s for u in range(1,22)for s in (1,-1)]:
                    z=x+560*hop
                    if abs(hop)==1 and net=='clk':continue
                    for off in [0]+[u*s for u in range(1,1+length//1120)for s in (1,-1)]:
                        y=center+off*560;Y=y+piece
                        if y<b+1680 or Y>t-1680:continue
                        m6=(z-140,y-140,z+140,Y+140)
                        if conflicts(m6,nearby[21],margin) or conflicts(m6,nearby[22],340):continue
                        m5=[(min(x,z)-140,h-140,max(x,z)+140,h+140)for h in (y,Y)]
                        if any(conflicts(a,nearby[i],max(margin,340))for a in m5 for i in (18,19,20)):continue
                        yield z,y,Y,m6,m5
        choice=next(solutions(),None)
        if not choice:raise RuntimeError('no free track for '+net)
        z,y,Y,m6,m5=choice;occ[21].append(m6);occ[19].extend(m5)
        extra=[f'metal4 ( {x} {b} ) ( * {y} )',f'metal4 ( {x} {Y} ) ( * {t} )',f'metal6 ( {z} {y} ) ( * {Y} )']
        for h in (y,Y):
            extra.extend([f'metal5 ( {min(x,z)} {h} ) ( {max(x,z)} * )',f'metal4 ( {x} {h} ) via4_0',f'metal5 ( {z} {h} ) via5_0'])
        new=segment[1].split('metal4')[0]+'\n      NEW '.join(extra)
        assert nets.count(segment[0]+'\n')==1
        nets=nets.replace(segment[0]+'\n',new+'\n')
        edits.append(dict(net=net,markers=len(parts),original=segment[0],replacement=new,ratio=v['ratio'],moved_um=(Y-y)/dbu))
    dest.mkdir(parents=True,exist_ok=True)
    final=dest/'final.def'
    data=header+'\nNETS '+nets
    revert=data
    for ed in edits:revert=revert.replace(ed['replacement'],ed['original'])
    assert revert==text
    if final.exists():assert final.read_text()==data
    final.write_bytes(data.encode())
    for name in ('final.cdl','final.v'):shutil.copyfile(src/name,dest/name)
    report=dict(source=sha(src/'final.def'),written=sha(final),undo_equals_source=True,edits=edits)
    (dest/'edits.json').write_bytes(json.dumps(report,indent=2).encode())
    for e in edits:print(e['net'],e['moved_um'],e['ratio'])
if __name__=='__main__':prepare(sys.argv[1])
