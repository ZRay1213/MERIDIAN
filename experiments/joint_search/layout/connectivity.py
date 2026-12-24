"""Part B, measure connectivity in the signal and supply stack and compare against the linked CDL.
DEF provides instance identities, orientations and I/O probe coordinates only. Never read its NETS.
"""
# Adapted from MERIDIAN 13ab4e7, native/lvs.py.
from collections import Counter, defaultdict
import re
import json
import klayout.db as db
from transistors import masters, access, lib
import time
def load_refs(d,l):
    header=(d/'final.def').read_text().split('END PINS')[0]
    factor=1/l.dbu/int(re.search(r'UNITS DISTANCE MICRONS (\d+)',header)[1])
    assert factor==int(factor)
    factor=int(factor)
    defcell=header.split('END COMPONENTS')[0].split('\nCOMPONENTS ')[1]
    cells={}
    for row in defcell.split(';'):
        if not row.strip().startswith('- '):continue
        k,n=row.split()[1:3]
        x,y,ori=re.search(r'\+ (?:PLACED|FIXED) \( (\d+) (\d+) \) (\w+)',row).groups()
        assert ori in ('N','FS','FN','S')
        flipx=ori in ('S','FN');flipy=ori in ('S','FS')
        size=l.cell(n).bbox(l.layer(235,0))
        tr=db.Trans(2 if flipx else 0,flipx!=flipy,int(x)*factor+size.width()*flipx,int(y)*factor+size.height()*flipy)
        cells[k]=n,tr
    assert len(cells)==int(defcell.split()[0])
    expected=Counter((n,str(tr))for n,tr in cells.values())
    got=Counter((i.cell.name,str(i.trans))for i in l.top_cell().each_inst()if not i.cell.name.startswith('VIA_'))
    assert expected==got,[(e,v) for e,v in (expected-got).items()][:4]
    port={}
    for row in header.split('\nPINS ')[1].split(';'):
        if not row.strip().startswith('- '):continue
        name=row.split()[1].replace('\\','')
        x,y=re.search(r'\+ (?:PLACED|FIXED) \( (-?\d+) (-?\d+) \)',row).groups()
        port[name]=[]
        for i,a,b,c,e in re.findall(r'\+ LAYER metal(\d+) \( (-?\d+) (-?\d+) \) \( (-?\d+) (-?\d+) \)',row):
            port[name].append((9+2*int(i),db.Point(factor*(int(x)+(int(a)+int(c))//2),factor*(int(y)+(int(b)+int(e))//2))))
        assert port[name]
    return cells,port
def lvs(d,platform,fault=None):
    t=time.time()
    l=db.Layout();l.read(str(d/'final.gds'))
    top=l.top_cell();assert top.name=='stencil'
    cells,port=load_refs(d,l)
    library=lib(platform);a=access(platform,1/l.dbu)
    used=Counter(n for n,tr in cells.values() if not n.startswith('FILLCELL_'))
    tests=masters(l,used,a,library)
    cdl=(d/'final.cdl').read_text().replace('\n+',' ').replace('\\','')
    ports=re.search(r'\.SUBCKT stencil (.+)',cdl)[1].split()
    assert set(ports)==set(port),(set(ports)^set(port))
    expected={}
    for row in cdl.splitlines():
        if not row.startswith('X'):continue
        k,*nets,n=row[1:].split()
        pins=library[n][0]
        assert k in cells and cells[k][0]==n and len(nets)==len(pins) and k not in expected,(k,n,nets,pins)
        expected[k]=dict(zip(pins,nets))
    for k,(n,tr) in cells.items():
        if n.startswith('FILLCELL_'):expected[k]={'VDD':'VDD','VSS':'VSS'}
        # OpenROAD may omit physical-only well taps from the logical CDL.
        # Both supply terminals are still probed on the actual metal.
        if n=='TAPCELL_X1' and k not in expected:
            assert library[n][0]==['VDD','VSS'] and not library[n][1]
            expected[k]={'VDD':'VDD','VSS':'VSS'}
    assert set(expected)==set(cells)
    print('Validated placement',len(cells),'masters',len(used),round(time.time()-t,1),flush=True)
    layers={i:db.Region(top.begin_shapes_rec(l.layer(i,0))) for i in range(11,30)}
    # Two real geometric controls on in-memory GDS copies, leave original stream unchanged.
    if fault=='open':
        i,p=port['clk'][0];layers[i]=layers[i]-db.Region(db.Box(p,p).enlarged(round(.095/l.dbu)))
    if fault=='short':
        i,p=port['VSS'][0];j,q=port['VDD'][0];assert i==j
        layers[i]=layers[i]+db.Region(db.Box(p,q).enlarged(round(.5/l.dbu)))
    engine=db.LayoutToNetlist(top.name,l.dbu)
    for i,r in layers.items():
        engine.register(r,'layer'+str(i));engine.connect(r)
        if i>11:engine.connect(layers[i-1],r)
    engine.extract_netlist()
    print('Metal extracted',round(time.time()-t,1),flush=True)
    ref=defaultdict(set);physical=defaultdict(set);missing=[];count=0
    def probe(n,k,i,p):
        nonlocal count
        count+=1
        net=engine.probe_net(layers[i],p)
        if net is None:missing.append([n,k]);return
        group=net.cluster_id
        ref[n].add(group);physical[group].add(n)
    for n,items in port.items():
        for i,p in items:probe(n,'PORT/'+n,i,p)
    for k,pins in expected.items():
        n,tr=cells[k]
        for pin,net in pins.items():
            probe(net,k+'/'+pin,11,tr*a[n][pin])
    opens={n:sorted(g) for n,g in ref.items()if len(g)>1}
    shorts=[sorted(g) for g in physical.values() if len(g)>1]
    bad=[n for n,v in tests.items()if not v['pass']]
    info=dict(passed=not (missing or opens or shorts or bad),def_gds_instances=len(cells),signal_instances=sum(used.values()),ports=len(port),terminals=count,
         probed_nets=len(ref),physical_groups=len(physical),mos=sum(v.get('mos',0)*used[n]for n,v in tests.items()),
         bad_masters=bad,missing=len(missing),opens=len(opens),shorts=len(shorts),
         sample=dict(missing=missing[:5],opens=list(opens.items())[:5],shorts=shorts[:5]))
    print(str(info)[:530],round(time.time()-t,1),flush=True)
    return dict(**info,library=tests)
