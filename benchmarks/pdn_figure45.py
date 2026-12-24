"""Produce a scale-matched map of the measured terminal voltages from the public bundle."""
from package_closure45 import ARCHIVE
from zipfile import ZipFile
from pathlib import Path
import argparse,csv,json,io,math

# Dark violet to green to yellow, shared by the two designs.
ramp=['28194e','362967','39477d','30638c','237f90','1d9686','3bb47c','78ca65','bcdd55','fee768']
def color(v):
    f=min(v/3.2,1)*(len(ramp)-1)
    i=min(int(f),len(ramp)-2)
    a=bytes.fromhex(ramp[i]); b=bytes.fromhex(ramp[i+1])
    return '#'+bytes(round(x+(f-i)*(y-x)) for x,y in zip(a,b)).hex()

def read(z,c):
    def rail(k):
        data=io.StringIO(z.read(c+'/grid/result/'+k+'.volt').decode())
        rows=csv.reader(data);next(rows)
        return {inst:(float(x),float(y),float(v)) for inst,_,_,x,y,v in rows if not inst.startswith('FILLER_')}
    v,g=rail('VDD'),rail('VSS')
    if v.keys()!=g.keys():raise ValueError('unpaired cells')
    meta=json.loads(z.read(c+'/grid/metrics.json'))
    bins={}
    for name,(x,y,volts) in v.items():
        ij=int(x//5),int(y//5)
        loss=round((1.1-volts+g[name][2])*1000,6)
        bins[ij]=max(bins.get(ij,0),loss)
    if max(bins.values())!=meta['paired']['max_loss_mV'] or len(v)!=meta['paired']['cells']:raise ValueError(c)
    return bins,meta

def figure():
    svg=['<svg xmlns="http://www.w3.org/2000/svg" width="1120" height="807" viewBox="0 0 1120 807">']
    ink,muted,line='#142635','#445e71','#cbd6d9'
    def text(x,y,v,size=16,bold=False,anchor='start',fill=ink):
        svg.append(f'<text x="{x}" y="{y}" font-family="Arial" font-size="{size}" font-weight="{700 if bold else 400}" text-anchor="{anchor}" fill="{fill}">{v}</text>')
    def rect(x,y,w,h,fill):
        svg.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{fill}"/>')
    def mark(x,y,circle,back=False):
        for width,col in ([(6,'#fff'),(2.8,ink)] if back else [(2.5,ink)]):
            pen=f'fill="none" stroke="{col}" stroke-width="{width}"'
            if circle:svg.append(f'<circle cx="{x}" cy="{y}" r="7.2" {pen}/>')
            else:svg.append(f'<path d="M{x} {y-8}l8 8 -8 8 -8 -8Z" {pen}/>')
    rect(0,0,1120,807,'white')
    text(48,44,'Static supply loss across two routed systems',30,True)
    text(48,74,'Nangate45    /    1.10 V    /    25 °C    /    5 ns    /    OpenROAD PDNSim    /    ideal top-layer sources',17,False,fill=muted)
    rect(48,93,1024,1.3,line)
    with ZipFile(ARCHIVE) as z:
        for i,(c,title) in enumerate([('picorv32','PicoRV32'),('ibex','Ibex')]):
            bins,m=read(z,c)
            x=80+i*536
            y=149
            peak=m['paired']['top'][0]
            em=m['VSS']['peak_by_layer']['metal4-metal5']
            text(x-34,130,'ab'[i],24,True)
            text(x,130,title,23,True)
            label=f"{m['paired']['cells']:,} cells"
            text(x+448,130,label,17,False,'end',muted)
            rect(x,y,448,448,'#eff2f3')
            for (a,b),v in bins.items():
                rect(round(x+a*5.6,2),round(y+(79-b)*5.6,2),5.64,5.64,color(v))
            for tick in [0,100,200,300,400]:
                text(x+tick*1.12,620,tick,14,False,'middle',muted)
                text(x-10,y+448-tick*1.12+5,tick,14,False,'end',muted)
            text(x+222,643,'x (µm)',15,False,'middle',muted)
            svg.append(f'<g transform="translate({x-48},373) rotate(-90)">')
            text(0,0,'y (µm)',15,False,'middle',muted);svg.append('</g>')
            for circle,(a,b) in [(True,peak['vdd_xy_um']),(False,em['from_um'])]:
                mark(round(x+a*1.12,2),round(y+448-b*1.12,2),circle,True)
            mark(x+5,667,True)
            text(x+24,673,f"Peak loss   {peak['total_mV']:.3f} mV",17,True)
            text(x+448,673,peak['instance'],16,False,'end',muted)
            mark(x+5,696,False)
            text(x+24,702,f"Peak VSS branch   {em['max_uA']:.1f} µA",17,True)
            text(x+448,702,'M4 to M5',16,False,'end',muted)
    rect(48,721,1024,1,line)
    text(48,753,'Supply loss (mV)',17,True)
    for t in range(320):rect(220+t*1.52,738,1.55,16,color(t/100))
    for t in range(5):text(220+t*121.6,777,f'{t*0.8:.1f}',15,False,'middle',muted)
    rect(762,737,17,17,'#eff2f3')
    text(789,751,'No measured cell',16,False,fill=muted)
    text(762,777,'Maximum per 5 × 5 µm bin at VDD pins',16,False,fill=muted)
    return '\n'.join(svg+['</svg>'])

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('output',type=Path)
    p.parse_args().output.write_text(figure(),encoding='utf8')
