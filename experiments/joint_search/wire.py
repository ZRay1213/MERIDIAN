"""Planar per-net wire bounds for this flow's Nangate LEF/DEF subset. All coordinates in integer DBU."""
from pathlib import Path
import re,sys,json,hashlib
from collections import Counter
def box(points):
    xs,ys=zip(*points)
    return min(xs),min(ys),max(xs),max(ys)
def gaps(intervals):
    sides=sorted(intervals);total=0;end=sides[0][1]
    for lo,hi in sides[1:]:total+=max(0,lo-end);end=max(hi,end)
    return total
def bound(boxes):
    return sum(gaps((b[j],b[j+2]) for b in boxes) for j in (0,1))
def pinlib(path):
    masters={}
    def unit(n):return round(2000*float(n))
    for record in path.read_text().split('\nMACRO ')[1:]:
        master=record.split()[0];dims=re.search(r'SIZE (\S+) BY (\S+)',record)
        sx,sy=map(unit,dims.groups());pins={}
        for pin in record.split('\n  PIN ')[1:]:
            name=pin.split()[0];item=pin.split('END '+name)[0]
            if name in ('VDD','VSS'):continue
            assert 'POLYGON' not in item and 'LAYER metal1 ' in item
            xy=[tuple(map(unit,t)) for t in re.findall(r'RECT (\S+) (\S+) (\S+) (\S+) ;',item)]
            pins[name]=box([p for r in xy for p in (r[:2],r[2:])])
        masters[master]=sx,sy,pins
    return masters
def placed(lib,raw):
    cells={};terms={}
    for row in raw.split('\nCOMPONENTS ')[1].split('END COMPONENTS')[0].split('\n    - ')[1:]:
        inst,master=row.split()[:2]
        if master.startswith('FILLCELL'):continue
        x,y,orient=re.search(r'\+ (?:PLACED|FIXED) \( (\d+) (\d+) \) (\w+)',row).groups()
        x,y=int(x),int(y)
        sx,sy,pins=lib[master]
        assert orient in ('N','S','FS','FN')
        for pin,(a,b,c,d) in pins.items():
            if orient in ('FN','S'):a,c=sx-c,sx-a
            if orient in ('FS','S'):b,d=sy-d,sy-b
            cells[inst,pin]=(x+a,y+b,x+c,y+d)
    for row in raw.split('\nPINS ')[1].split('END PINS')[0].split('\n    - ')[1:]:
        name=row.split()[0]
        if name in ('VDD','VSS'):continue
        x,y=map(int,re.search(r'\+ FIXED \( (\d+) (\d+) \) N',row).groups())
        a,b,c,d=map(int,re.search(r'LAYER metal\d+ \( (-?\d+) (-?\d+) \) \( (-?\d+) (-?\d+) \)',row).groups())
        cells['PIN',name]=(x+a,y+b,x+c,y+d);terms[name]=(x,y)
    return cells,terms
segment=re.compile(r'(?:ROUTED|NEW) metal(\d+)(?: TAPER)? \( (\d+) (\d+)(?: \d+)? \) (?:\( (\*|\d+) (\*|\d+)(?: \d+)? \)|via\d+_\w+)')
def analyze(d,p):
    raw=(d/'final.def').read_text()
    assert 'UNITS DISTANCE MICRONS 2000 ;' in raw
    cells,terms=placed(pinlib(p/'macro.mod.lef'),raw)
    count=Counter();top=[]
    for item in raw.split('\nNETS ')[1].split('\nEND NETS')[0].split('\n    - ')[1:]:
        name=item.split()[0];pins=re.findall(r'\( (\S+) (\S+) \)',item.split('+')[0])
        if len(pins)<2:
            assert 'ROUTED' not in item
            continue
        boxes=[cells[key] for key in pins]
        taps=[[] for b in boxes]
        length=0;via1=[]
        segs=segment.findall(item)
        assert len(segs)==item.count('NEW metal')+1,(name,len(segs))
        for layer,x,y,a,b in segs:
            x,y=int(x),int(y)
            if a:
                x1=x if a=='*' else int(a);y1=y if b=='*' else int(b)
                assert x==x1 or y==y1
                length+=abs(x1-x)+abs(y1-y)
            elif layer=='1':via1.append((x,y))
        for j,key in enumerate(pins):
            if key[0]=='PIN':taps[j].append(terms[key[1]])
        for x,y in via1:
            matches=[j for j,(a,b,c,e) in enumerate(boxes) if a<=x<=c and b<=y<=e]
            if len(matches)==1:taps[matches[0]].append((x,y))
            else:count['ambiguous_vias']+=1
        flex=bound(boxes)
        assert flex<=length,(name,flex,length)
        # A terminal with multiple vias gets free planar connectivity across its via bounding box.
        if all(taps) and len(via1)==sum(len(t) for t in taps)-sum(k[0]=='PIN' for k in pins):
            fixed=bound([box(t)for t in taps])
            if fixed>length:
                count['fallback_exceptions']+=1;fixed=flex
            else:count['resolved']+=1
        else:fixed=flex
        assert flex<=fixed<=length
        count['connected_nets']+=1;count['def_dbu']+=length;count['flex_dbu']+=flex;count['fixed_dbu']+=fixed
        top.append((length-fixed,name,len(boxes),length,fixed,flex))
    result={k.replace('_dbu','_um'):v/2000 if k.endswith('_dbu') else v for k,v in count.items()}
    result['def_sha256']=hashlib.sha256(raw.encode()).hexdigest()
    result['top_gaps']=[dict(net=n,pins=num,length_um=l/2000,fixed_lb_um=f/2000,flex_lb_um=u/2000) for _,n,num,l,f,u in sorted(top,reverse=True)[:12]]
    return result
if __name__=='__main__':
    for f in sys.argv[2:]:
        d=Path(f);r=analyze(d,Path(sys.argv[1]))
        print(d.parent.name,d.name,{k:v for k,v in r.items() if not k.startswith(('def_sha','top_'))},json.loads((d/'metrics.json').read_text())['wire'])
