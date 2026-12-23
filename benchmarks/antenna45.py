"""Locate KLayout antenna markers on independently routed DEF nets, without modifying GDS."""
from collections import Counter, defaultdict
from pathlib import Path
import argparse
import re
import xml.etree.ElementTree as ET

from compare45 import DEFAULT, CORES, js, active_route, read, require, sha, save

def diagnose(r):
    base=active_route(r/'native45')
    d,=[x for x in base.glob('result*') if x.is_dir() and (x/'final.lyrdb').exists()]
    drc=js(d/'final.drc.json')
    text=read(d/'final.def')
    scale=int(re.search(r'UNITS DISTANCE MICRONS (\d+)',text)[1])
    markers=[]
    from klayout import db
    spatial=defaultdict(list)
    for item in ET.parse(d/'final.lyrdb').iter('item'):
        cat=item.findtext('category')
        layer=re.fullmatch(r'METAL(\d+)_ANTENNA',cat)
        if not layer: continue
        tags={}
        values=[v.text for v in item.iter('value')]
        for v in values:
            if m:=re.match(r'\[#(\w+)\] float: (\S+)',v):tags[m[1]]=float(m[2])
        coords=next(x for x in values if x.startswith('polygon: ('))[10:-1]
        points=[db.Point(*(round(float(n)*scale) for n in p.split(','))) for p in coords.split(';')]
        poly=db.Polygon(points)
        info=dict(category=cat,box_um=[v/scale for v in (poly.bbox().left,poly.bbox().bottom,
                poly.bbox().right,poly.bbox().top)],**tags)
        i=len(markers)
        markers.append(info)
        spatial[int(layer[1])].append((i,poly))
    require(len(markers)==sum(n for k,n in drc['errors'].items() if k.endswith('_ANTENNA')),
            'missing markers')
    # Match a track point or a via center in the interior of each report
    # polygon. Only a single consistent signal name is considered resolved.
    hits=defaultdict(set)
    defs=text.split('\nNETS ',1)[1].split('END NETS')[0]
    names={}
    pattern=re.compile(r'(?:NEW|\+ ROUTED) metal(\d+) (?:TAPER )?\( (\d+) (\d+)(?: \d+)? \) '
                       r'(?:\( ([\d*]+) ([\d*]+)(?: \d+)? \)|via(\d+)_\d+)')
    for net in defs.split('\n    - ')[1:]:
        label=net.split(None,1)[0]
        for m in pattern.finditer(net):
            layer,x,y=map(int,m.groups()[:3])
            a,b,via=m.groups()[3:]
            if via:
                locations=[(layer,x,y),(layer+1,x,y)]
            else:
                u=x if a=='*' else int(a)
                v=y if b=='*' else int(b)
                locations=[(layer,x,y),(layer,u,v),(layer,(x+u)//2,(y+v)//2)]
            for l,c,e in locations:
                for i,poly in spatial.get(l,()):
                    if poly.inside(db.Point(c,e)):
                        hits[i].add(label)
                        names[label]=net.split('+',1)[0].strip()
    by_net=Counter()
    for i,info in enumerate(markers):
        info['candidates']=sorted(hits[i])
        if len(hits[i])==1:
            label=next(iter(hits[i]))
            info['net']=label
            info['endpoints']=names[label]
            by_net[label]+=1
    report=dict(core=r.name,def_sha256=sha(d/'final.def'),lyrdb_sha256=sha(d/'final.lyrdb'),
        drc_total=drc['total'],antenna_markers=len(markers),resolved=sum(by_net.values()),
        markers_by_net=by_net,markers=markers)
    save(r/'native45/antenna-markers.json',report)
    print(r.name,len(markers),by_net,flush=True)

if __name__=='__main__':
    import os
    if os.name=='nt' and 'MERIDIAN_VC' in os.environ: handle=os.add_dll_directory(os.environ['MERIDIAN_VC'])
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out',type=Path,default=DEFAULT)
    p.add_argument('core',choices=CORES)
    args=p.parse_args()
    diagnose(args.out.resolve()/args.core)
