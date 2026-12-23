"""Nangate45 initial placement by iterative connectivity relaxation and capacity-balanced rows."""
from common import *
from collections import defaultdict
def initial(r,k,util=.48):
    d=r/'asic';d.mkdir(exist_ok=True)
    s=(r/'flow/out'/('meridian_soc-'+k+'.sized.v')).read_text()
    macro=(BASE/'pd/NangateOpenCellLibrary.macro.lef').read_text()
    widths={m:round(float(w)/.19) for m,w in re.findall(r'^MACRO (\S+)\s+.*?SIZE ([\d.]+) BY 1.4 ',macro,re.S|re.M)}
    devices={};signals=defaultdict(list);io={};terminal={}
    declared=set()
    for kind,hi,lo,port in re.findall(r'\b(input|output)\s+(?:wire\s+)?(?:\[(\d+):(\d+)\]\s+)?(\w+)',s.split(';',1)[0]):
        pins=[f'{port}[{i}]' for i in range(min(int(hi),int(lo)),max(int(hi),int(lo))+1)] if hi else [port]
        declared.update((pin,kind.upper()) for pin in pins)
    for line in s.splitlines():
        if line.startswith('assign '):
            a,b=line[7:-1].split(' = ')
            sig,pin,mode=(a,b,'INPUT') if a.startswith('n[') else (b,a,'OUTPUT')
            if not re.fullmatch(r'n\[\d+\]',sig) or sig in io or (pin,mode) not in declared:
                raise ValueError(f'constant, aliased or undeclared top-level connection: {line}')
            io[sig]=(pin,mode);signals[sig].append(('PIN',pin))
        elif m:=re.match(r'^(\w+) (g\d+) \((.*)\);',line):
            typ,inst,b=m.groups()
            devices[inst]=typ
            for p,v in re.findall(r'\.(\w+)\(([^)]+)\)',b):
                if not re.fullmatch(r'n\[\d+\]',v):
                    raise ValueError(f'{inst}.{p}={v} needs a routable net or explicit tie cell')
                signals[v].append((inst,p))
    if not declared or len(io)!=len(declared) or set(io.values())!=declared:
        raise ValueError(f'top-level connections do not match the declared {len(declared)} pin bits')
    expected_cells=len(re.findall(r'^\w+ g\d+ ',s,re.M))
    if len(devices)!=expected_cells:
        raise ValueError(f'cell parser mismatch: parsed {len(devices)} of {expected_cells}')
    name=lambda v:io[v][0] if v in io else v.replace('[','').replace(']','')
    sizes={n:widths[t] for n,t in devices.items()}
    total=sum(sizes.values());ny=int((total*.19/(util*1.4))**.5)+1;nx=int(total/ny/util)+2
    if len(io)==10:ny=2;nx=max(60,int(total/ny/util)+2)
    # 2000 DBU per micron. One site is 380 DBU by 2800 DBU.
    ox=380*18;oy=2800*2
    X=nx*380+2*ox;Y=ny*2800+2*oy
    text=['VERSION 5.8 ;','DIVIDERCHAR "/" ;','BUSBITCHARS "[]" ;','DESIGN meridian_soc ;','UNITS DISTANCE MICRONS 2000 ;',f'DIEAREA ( 0 0 ) ( {X} {Y} ) ;']
    for j in range(ny):
        text.append(f'ROW R{j} FreePDK45_38x28_10R_NP_162NW_34O {ox} {oy+2800*j} '+('FS' if j%2 else 'N')+f' DO {nx} BY 1 STEP 380 0 ;')
    for i in range(1,7):
        for axis,offset,step,size in [('X',190,380 if i<=3 else 560,X),('Y',140,280 if i<=3 else 560,Y)]:
            text.append(f'TRACKS {axis} {offset} DO {(size-offset)//step} STEP {step} LAYER metal{i} ;')
    pins=[]
    for mode in ['INPUT','OUTPUT']:
        ns=[n for n,(p,m) in io.items() if m==mode]
        for j,n in enumerate(ns):
            x=190 if mode=='INPUT' else X-190;y=140+280*round((Y-280)*(j+1)/(len(ns)+1)/280)
            pin=io[n][0];terminal[n]=(x/X,y/Y)
            pins.append(f'- {pin} + NET {pin} + DIRECTION {mode} + USE SIGNAL\n  + LAYER metal3 ( -90 -70 ) ( 90 70 )\n  + FIXED ( {x} {y} ) N ;')
    # Ignore single-pin unused complementary outputs and global high fanout nets in the attraction cost.
    nets=[[n for n,p in ends if n!='PIN']+(['#'+s] if s in io else []) for s,ends in signals.items() if 2<=len(ends)<32]
    import math
    def spread(axis):
        rng=random.Random(91+axis)
        vals={n:rng.random() for n in devices}
        vals.update({'#'+n:p[axis] for n,p in terminal.items()})
        deg=defaultdict(int)
        for net in nets:
            for n in net:deg[n]+=1
        for it in range(20):
            force=defaultdict(float)
            for net in nets:
                center=sum(vals[n] for n in net)/len(net)
                for n in net:force[n]+=center
            order=sorted(devices,key=lambda n:force[n]/deg[n] if deg[n] else vals[n])
            cursor=0
            for n in order:
                vals[n]=(cursor+sizes[n]*.5)/total
                cursor+=sizes[n]
        return vals
    x=spread(0);y=spread(1)
    groups=[[] for _ in range(ny)];curr=0
    for n in sorted(devices,key=y.get):
        groups[min(ny-1,int((curr+sizes[n]/2)*ny/total))].append(n);curr+=sizes[n]
    text.append(f'COMPONENTS {len(devices)} ;')
    for j,ns in enumerate(groups):
        scale=nx/sum(sizes[n] for n in ns)
        assert scale>1
        cursor=0
        for n in sorted(ns,key=x.get):
            left=ox+380*round(scale*cursor+(scale-1)*sizes[n]/2)
            text.append(f'- {n} {devices[n]} + PLACED ( {left} {oy+2800*j} ) '+('FS' if j%2 else 'N')+' ;')
            cursor+=sizes[n]
    text+=['END COMPONENTS',f'PINS {len(pins)} ;',*pins,'END PINS']
    used={v:p for v,p in signals.items() if len(p)>1}
    if not all(v in used for v in io):
        raise ValueError('unconnected top-level signal')
    text.append(f'NETS {len(used)} ;')
    for net,ends in used.items():
        text.append('- '+name(net)+' '+' '.join(f'( {n} {p} )' for n,p in ends)+' ;')
    text+=['END NETS','END DESIGN']
    put(d/'initial.def','\n'.join(text)+'\n')
    dump(d/'outline.json',dict(soc=sha(r/'flow/results'/k/'soc.sv'),netlist=sha(r/'flow/out'/('meridian_soc-'+k+'.sized.v')),cells=len(devices),width=X/2000,height=Y/2000,util=total/(nx*ny),nets=len(used)))
    print(js(d/'outline.json'),flush=True)
def physical(r,k):
    initial(r,k)
    d=r/'asic'
    cmd(d,'place',['node',BASE/'physical.mjs','place'],limit=900)
    cmd(d,'route',['node',BASE/'physical.mjs','route'],limit=1400)
if __name__=='__main__':initial(P(sys.argv[1]).resolve(),sys.argv[2])
