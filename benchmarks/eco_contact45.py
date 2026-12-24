"""Close measured enclosure/spacing errors using actual GDS neighborhoods.
Every accepted local change still requires a full post-fill deck and LVS.
"""
from pathlib import Path
import time,sys,re,argparse
from collections import defaultdict
from compare45 import ROOT,sha,save,read,require,js
from eco_tree45 import seg
sys.path.insert(0,str(ROOT/'native'))
from kdb import db

def region(top,index,window,exclude=None):
    r=db.Region()
    it=top.begin_shapes_rec_touching(index,window)
    while not it.at_end():
        s=it.shape()
        if s.is_box() or s.is_path() or s.is_polygon():
            trans=it.trans()
            if exclude and it.cell().name==exclude[0] and (trans*s.bbox()).center()==exclude[1]:
                it.next();continue
            r.insert(s.polygon.transformed(trans))
        it.next()
    return r.merged()

def patch(base,prior,dest):
    start=time.perf_counter()
    d=base/'audit/result'
    text=read(prior/'final.def')
    require(sha(base/'final.v')==sha(prior/'final.v'),'logic changed')
    require(not dest.exists(),'choose a fresh tag')
    layout=db.Layout()
    layout.read(str(d/'final.gds'))
    top=layout.top_cell()
    sc=round(1/layout.dbu/2000)
    assert sc==5
    def box(x,y,w,h):return db.Box((x-w)*sc,(y-h)*sc,(x+w)*sc,(y+h)*sc)
    def pad(x,y,v):return box(x,y,*((70,140)if v=='via1_4'else(140,70)))
    items=read(d/'final.lyrdb').split('<item>')[1:]
    edits=[];errors=[]
    raw=text.split('\nNETS ')[1].split('END NETS')[0]
    nearby=defaultdict(list)
    for row in raw.split(';')[1:]:
        if not row.strip():continue
        net=row.split()[1]
        for line,u,v,via in re.findall(r'(metal1 \( (\d+) (\d+) \) (via1_[47]))',row):
            u,v=int(u),int(v)
            nearby[u//1000,v//1000].append((u,v,via,net,line))
    repl={};seen=set()
    for item in items:
        if "'METAL1.2'" not in item:continue
        s=item.split('edge-pair: ')[1].split('<')[0]
        pts=[(round(float(u)*2000),round(float(v)*2000))for u,v in re.findall(r'([-\d.]+),([-\d.]+)',s)]
        a,b=pts[0]
        options=[]
        for i in range(a//1000-1,a//1000+2):
            for j in range(b//1000-1,b//1000+2):
                for x,y,via,k,ln in nearby[i,j]:
                    if min(abs(x-u)+abs(y-v)for u,v in pts)<420:options.append((min(abs(x-u)+abs(y-v)for u,v in pts),x,y,via,k,ln))
        ok=False
        for _,x,y,via,k,line in sorted(options):
            window=box(x,y,1400,1400)
            test=box(x,y,410,410)
            skip=('VIA_'+via,db.Point(x*sc,y*sc))
            m1=region(top,layout.layer(11,0),window,skip)
            def fails(r,spacing):
                return not r.merged().space_check(spacing*sc).interacting(db.Region(test)).is_empty()
            old=db.Region(pad(x,y,via))
            if not fails(m1+old,130):continue
            if (x,y) in seen:ok=True;break
            if fails(m1,130):continue
            via1=region(top,layout.layer(12,0),window,skip)
            m2=region(top,layout.layer(13,0),window,skip)
            moves=[(0,0)]
            for i in range(10,201,10):moves.extend([(0,i),(0,-i),(i,0),(-i,0)])
            for dx,dy in moves:
                a1,b1=x+dx,y+dy
                for v in ['via1_4','via1_7']:
                    new=db.Region(pad(a1,b1,v))
                    if not (m1.interacting(old)^m1.interacting(new)).is_empty():continue
                    if (m1&new).area()<50*50*sc*sc or fails(m1+new,130):continue
                    if not (via1&db.Region(box(a1,b1,219,219))).is_empty():continue
                    m2pad=db.Region(box(a1,b1,70,140))
                    replacement=f'metal1 ( {a1} {b1} ) {v}'
                    if dx or dy:
                        m2pad.insert(db.Box((min(x,a1)-70)*sc,(min(y,b1)-70)*sc,(max(x,a1)+70)*sc,(max(y,b1)+70)*sc))
                        replacement+='\n      NEW '+seg((x,y,2),(a1,b1,2))
                    if fails(m2+m2pad,140):continue
                    if not (m2.interacting(m2pad)-m2.interacting(db.Region(box(x,y,70,140)))).is_empty():continue
                    repl[line]=replacement
                    edits.append(dict(net=k,old=line,new=replacement))
                    seen.add((x,y))
                    ok=True;break
                if ok:break
            if ok:break
        if not ok:errors.append((a,b,s))
    for old,new in repl.items():
        require(text.count(old)==1,'contact collision')
        text=text.replace(old,new)
    for item in items:
        if "'VIA2.2'" not in item:continue
        edge=item.split('edge-pair: ')[1].split('<')[0]
        pts=[(round(float(u)*2000),round(float(v)*2000))for u,v in re.findall(r'([-\d.]+),([-\d.]+)',edge)]
        x=sum(q[0]for q in pts)//len(pts)
        lo=min(t[1]for t in pts)-70
        hi=max(t[1]for t in pts)+70
        require(hi-lo==280,'unexpected cut pitch')
        lower=f'metal2 ( {x} {lo} ) via2_5'
        upper=f'metal2 ( {x} {hi} ) via2_5'
        row=next(s for s in text.split('\nNETS ')[1].split(';') if lower in s and upper in s)
        require(seg((x,lo,2),(x,hi,2))in row,'not an adjacent pair on a common signal')
        # Join the two M3 arms directly. The upper via reaches the M2 trunk.
        new=seg((x,lo,3),(x,hi,3))
        text=text.replace(row,row.replace(lower,new))
        edits.append(dict(net=row.split()[1],old=lower,new=new))
    if any("'METAL3.2'" in item for item in items):
        # Resolve a notch between the vertical arm and the via enclosure
        # on the clock input, retaining both upper and lower landing points.
        head,nets=text.split('\nNETS ',1)
        k='meridian_port_clk'
        old=next(r for r in nets.split(';') if '- '+k+' 'in r)
        for x,y in re.findall(r'metal3 \( (\d+) (\d+) \) via3_1',old):
            x,y=int(x),int(y)
            m=re.search(r'metal3 \( (\d+) '+str(y)+r' \) \( '+str(x)+r' \* \)',old)
            if not m:continue
            x0=int(m[1])
            if x-x0!=160:continue
            new=old.replace(str(x0)+' '+str(y),str(x-80)+' '+str(y))
            new=new.replace(str(x0)+' *',str(x-80)+' *')
            require(new!=old,'notch')
            text=text.replace(old,new)
            edits.append(dict(net=k,x_before=x0,x_after=x-80))
    print('layout corrections',len(edits),edits[:2],'unresolved',errors[:4],flush=True)
    if errors:raise ValueError('unresolved metal1')
    dest.mkdir(parents=True)
    (dest/'final.def').write_bytes(text.encode())
    (dest/'final.v').write_bytes((prior/'final.v').read_bytes())
    save(dest/'edits.json',dict(source=sha(prior/'final.def'),report=sha(d/'final.lyrdb'),edits=edits,seconds=time.perf_counter()-start))
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('base',type=Path)
    p.add_argument('prior',type=Path)
    p.add_argument('dest',type=Path)
    args=p.parse_args()
    patch(args.base,args.prior,args.dest)
