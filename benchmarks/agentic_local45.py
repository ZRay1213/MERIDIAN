"""Apply localized drive corrections on the retained v5 placement and reroute.

Nothing here changes RAM decoding, the fixed outline, ports, clock or workload.
The approximate v5 screen selects candidates only. OpenRCX/STA judge them.
"""
import argparse,os,sys,re,types,shutil,csv,subprocess as sp,time
from pathlib import Path
from collections import defaultdict,Counter
from compare45 import ROOT,CORES,save,sha,require,js

def screen(db,p):
    from interconnect import write_model
    from post import extract
    from load_patch import measure
    from contextlib import chdir
    with chdir(p):
        write_model(db,'rcmodel')
        def call(cmd,**kw):
            if os.name=='nt' and cmd[0].startswith('./'):cmd[0]+='.exe'
            sp.run(cmd,check=True,**kw)
        extract(db.root,'best.layout','final.def','before',call)
        bad=measure('best.layout','before.time')
        save(p/'screen.json',dict(cap=sum(x[4]>1 for x in bad),slew=sum(x[5]>1 for x in bad),
                                 drivers=len(bad),worst=bad[:8],def_sha=sha(p/'final.def')))
        return list(csv.DictReader(Path('before.time').open(),delimiter='\t'))

def antenna_inputs(src,units):
    """Associate raw KLayout markers with routed segments of input nets."""
    path=src/'final.lyrdb'
    require(path.exists(),'run the raw GDS deck before using antenna feedback')
    boxes=defaultdict(list)
    for layer,shape in re.findall(r'(?s)<category>METAL(\d+)_ANTENNA</category>.*?<value>polygon: (.*?)</value>',path.read_text()):
        xy=[tuple(round(float(t)*units) for t in pt.split(','))for pt in shape.strip('()').split(';')]
        boxes[layer].append((min(x for x,y in xy),max(x for x,y in xy),min(y for x,y in xy),max(y for x,y in xy)))
    hits=set()
    for net in (src/'final.def').read_text().split('END SPECIALNETS')[1].split(';'):
        if ' PIN ' not in net:continue
        for z,x,y,a,b in re.findall(r'metal(\d+) \( (\d+) (\d+) \) \( (\d+) (\d+) \)',net):
            if any(l<=(int(x)+int(a))/2<=r and u<=(int(y)+int(b))/2<=v for l,r,u,v in boxes[z]):
                hits.add(net.split()[1])
    return hits

def change(db,src,out,measured,guard,feedback=None,antenna=False,failed=None,move_buffers=0):
    from liberty import read_models
    models=read_models(db)
    cfg=db.cfg
    sx,sy=cfg.site_width_dbu,cfg.row_height_dbu
    x0,y0,x1,y1=cfg.core_dbu
    w,h=(x1-x0)//sx,(y1-y0)//sy
    def width(m):
        assert db.cells[m].w%sx==0
        return db.cells[m].w//sx
    rows=[bytearray(w) for _ in range(h)]
    body=[];nets={};cells={};tail=[]
    for line in (src/'best.layout').read_text().splitlines():
        k,*t=line.split()
        if k=='C':
            i,m,x,y,o=t
            cells[i]=(m,(int(x)-x0)//sx,(int(y)-y0)//sy,o)
        elif k=='N':nets[t[0]]=t
        elif k=='T':
            x,y=map(int,t)
            rows[y][x:x+width(db.tech.tap)]=b'\1'*width(db.tech.tap)
            body.append(line)
        elif k=='R':body.append(line)
        else:tail.append(line)
    def place(x,y,size,val):
        assert 0<=x<=w-size and 0<=y<h and sum(rows[y][x:x+size])==(1-val)*size
        rows[y][x:x+size]=bytes([val])*size
    for m,x,y,o in cells.values():place(x,y,width(m),1)
    limits={(m,p):(float(c),float(s))for m,p,c,s in map(str.split,(src/'limits').read_text().splitlines())}
    variants=defaultdict(list)
    from emit import match_access
    excluded=set()
    if failed:
        from xml.etree import ElementTree
        require(js(failed/'edits.json')['parent']==sha(src/'final.def'),'DRC feedback parent mismatch')
        d=failed/'audit/result'
        require(sha(d/'final.gds')==js(d/'gds-audit.json')['drc_gds'],'DRC layout identity')
        markers=d/'final.lyrdb'
        records=ElementTree.parse(markers).findall('items/item')
        require(len(records)==js(d/'final.drc.json')['total'],'DRC marker count mismatch')
        for item in records:
            master=item.findtext('cell')
            if master in db.cells and 'ANTENNA' not in item.findtext('category'):
                excluded.add(master)
        require(excluded,'no cell-local DRC markers')
    for (m,p),(limit,_) in limits.items():
        if m not in db.cells or limit<=0 or m in excluded:continue
        try:match_access(db,db.cells[m])
        except ValueError:continue
        variants[m.split('_X')[0],p].append((width(m),limit,m))
    loads={r['net']:(float(r['cap_ff']),float(r['slew'])) for r in measured or ()}
    actual={}
    if feedback:
        from activity45 import electrical
        a=feedback.parent.parent
        require(js(a/'inputs.json')['design.def']==sha(src/'final.def'),'feedback layout mismatch')
        actual=electrical(feedback)
    used=set();floor={}
    fanin={}; checks=[]
    for net,t in nets.items():
        for i,p in zip(t[4::2],t[5::2]):fanin[i,p]=net
        i,p=t[2:4]
        if i=='PIN' or (measured is not None and net not in loads):continue
        m=cells[i][0]
        if (m,p) not in limits:continue
        c,s=limits[m,p]
        if c<=0:continue
        load,slew=loads.get(net,(0,0))
        floor[net]=0
        for category in ('max capacitance','max slew'):
            key=(category,i+'/'+p)
            if key not in actual:continue
            used.add(key)
            v=actual[key]
            floor[net]=max(floor[net],1.06*c*v['actual']/v['limit'])
        checks.append((max(load,slew*c/s if s>0 else 0),net,i,p))
    if measured is None:
        require(guard==0 and feedback and used==set(actual),'incomplete direct feedback')
    upgraded={};splits={}
    for it in range(12):
        extra=Counter()
        for i,new in upgraded.items():
            old=cells[i][0]
            for pin,model in models[new].items():
                if (i,pin) in fanin:
                    extra[fanin[i,pin]]+=max(0,model['cap']-models[old][pin]['cap'])
        changed=0
        for load,net,i,p in checks:
            old=cells[i][0]
            m=upgraded.get(i,old)
            need=max(guard*load,floor[net])+guard*extra[net]
            if net in splits or limits[m,p][0]>=need:continue
            options=[(a-width(old),0,z) for a,c,z in variants[old.split('_X')[0],p] if c>=need]
            # Isolate the old driver if a same-function cell cannot carry
            # this net or if a small repeater costs fewer sites.
            options.extend((a+1,1,z)for a,c,z in variants['BUF','Z'] if c>need+2.5 and
                           models[z]['A']['cap']+3<limits[old,p][0]/(guard or 1.0))
            if not options:continue
            _,split,z=min(options)
            if split:splits[net]=(i,z)
            else:upgraded[i]=z
            changed+=1
        if not changed:break
    def closest(size,x,y):
        # Search legal empty sites, keeping unrelated cells stationary.
        best=(float('inf'),)
        blank=b'\0'*size
        for delta in range(h):
            if delta*sy>best[0]:break
            for j in ([y] if not delta else [y-delta,y+delta]):
                if j<0 or j>=h:continue
                for a in (rows[j].rfind(blank,0,min(w,x+size)),rows[j].find(blank,max(0,x))):
                    if a!=-1:best=min(best,(abs(a-x)*sx+delta*sy,a,j))
        return best
    changes=[]
    for i,new in sorted(upgraded.items(),key=lambda kv:-width(kv[1])):
        old,x,y,o=cells[i]
        place(x,y,width(old),0)
        dist,a,b=closest(width(new),x-(width(new)-width(old))//2,y)
        place(a,b,width(new),1)
        cells[i]=new,a,b,o
        changes.append((i,old,new,abs(a-x)*sx+abs(b-y)*sy))
    series='local_' if 'local_buf_0' not in cells else 'refine_'
    for j,(net,(i,new)) in enumerate(splits.items()):
        old,x,y,o=cells[i]
        dist,a,b=closest(width(new),x,y)
        place(a,b,width(new),1)
        buf=series+'buf_'+str(j); n=series+'net_'+str(j)
        assert buf not in cells and n not in nets
        cells[buf]=(new,a,b,'0')
        t=nets[net]
        nets[n]=[n,t[1],i,t[3],buf,'A']
        t[2:4]=[buf,'Z']
        changes.append((buf,None,new,dist))
    hits=antenna_inputs(src,cfg.dbu_per_micron) if antenna else set()
    affected={i.split('[')[0] for i in hits}
    # Routing can move markers between adjacent bits. Isolate just the
    # affected input buses at the boundary. Never alter the clock network.
    isolated=[]
    for net,port in sorted(db.ports.items()):
        if port.direction!='INPUT' or net in db.clocks or net.split('[')[0] not in affected:continue
        t=nets[net]
        require(t[2:4]==['PIN',net] and t[1]=='0','non-data pin')
        new='BUF_X2'
        _,a,b=closest(width(new),round((port.x-x0)/sx),round((port.y-y0)/sy))
        place(a,b,width(new),1)
        buf='isolate_buf_'+str(len(isolated));n='isolate_net_'+str(len(isolated))
        require(buf not in cells and n not in nets,'IO name clash')
        cells[buf]=(new,a,b,'0')
        nets[n]=[n,'0',buf,'Z',*t[4:]]
        t[4:]=[buf,'A']
        changes.append((buf,None,new,0))
        isolated.append(net)
    if move_buffers:
        from lean_route45.placement import proposals
        plan=proposals(src,cells,nets,rows,width,sx,move_buffers,changes,place)
        save(out/'moves.json',plan)
    body.extend(f'C {i} {m} {x0+x*sx} {y0+y*sy} {o}' for i,(m,x,y,o) in cells.items())
    body.extend('N '+' '.join(t) for t in nets.values())
    (out/'layout').write_text('\n'.join(body+tail)+'\n')
    meta=dict(parent=sha(src/'final.def'),guard=guard,upgrades=len(upgraded),buffers=len(splits),
              max_displacement_um=max([v[3] for v in changes]+[0])/cfg.dbu_per_micron,
              added_sites=sum(width(new)-(width(old) if old else 0)for i,old,new,d in changes))
    if feedback:
        meta.update(feedback_sha=sha(feedback),matched=len(used),unmatched=sorted(set(actual)-used))
    if failed:
        require(not (excluded & {v[0] for v in cells.values()}),'excluded master retained')
        meta.update(excluded=sorted(excluded),drc_source=failed.name,drc_sha=sha(markers))
    if antenna:
        meta.update(antenna_parents=sorted(hits),isolated_inputs=isolated,markers_sha=sha(src/'final.lyrdb'))
    save(out/'edits.json',meta|dict(changes=changes))
    print(meta,flush=True)

def repair(root,solver,base,tag,guard,feedback,antenna,failed,lean=None,move_buffers=0):
    if lean:
        from lean_route45.engine import bind,select,finish
        bind(lean[0],root)
        require(not (root/tag).exists(),'use a fresh Lean candidate directory')
    from design import Design
    from emit import emit
    from flow import route
    # Pin the v5 module before activity45 can prepend MERIDIAN/native,
    # which also supplies a module named post.
    from post import extract as _v5_extract
    db=Design(root/'data')
    src=root/base
    # With zero guard the approximate load and fan-in correction both vanish.
    # Use measured OpenSTA violations directly, checking coverage below.
    measured=None if lean and feedback and guard==0 else screen(db,src)
    if not tag:return
    start=time.monotonic()
    out=root/tag
    retry=(out/'route.eco.log').exists() and not (out/'final.def').exists()
    if retry:
        original={n:sha(out/n) for n in ['layout','terms','route.db']}
        require(js(out/'edits.json')['guard']==guard,'guard changed')
    else:out.mkdir()
    os.chdir(out)
    for name in ['limits','logic','controls','truth','timing','multi','profile','router','screen','extractor']:
        suffix='.exe' if name in ['router','screen','extractor'] and os.name=='nt' else ''
        f=src/(name+suffix)
        if f.exists():shutil.copy(f,out/f.name)
    if os.name=='nt':(out/'extractor').touch()
    change(db,src,out,measured,guard,src/'audit/result/pinpoint.rpt' if feedback else None,antenna,
           root/failed if failed else None,move_buffers)
    emit(db,out)
    if move_buffers:
        from lean_route45.placement import validate
        validate(src,out,js(out/'moves.json'))
    flags=js(src/'route_flags.json')
    require(not flags,'unexpected routing settings')
    with (out/'flow.log').open('w') as log:
        from contextlib import redirect_stderr
        with redirect_stderr(log):
            if lean:
                selection=select(out,*lean,route)
                conflicts=0
            elif retry:
                require(all(sha(out/n)==v for n,v in original.items()),'retry inputs changed')
                conflicts=1
            else:conflicts=route('eco',{},1100)
            if conflicts:conflicts=route('retry',dict(PARALLEL=0,VIA=2600,ASTAR=1.9),1100)
            if conflicts:conflicts=route('long',dict(PARALLEL=0,VIA=2100,ASTAR=1.45),1100)
    require(conflicts==0,'residual conflicts')
    with (out/'final.def').open('wb') as f:
        for n in ('prefix','routes'):f.write((out/n).read_bytes())
    shutil.copyfile('netlist.v','final.v')
    shutil.copyfile('layout','best.layout')
    sp.run([sys.executable,solver/'tools/names.py','final.v'],check=True)
    if lean:finish(out,lean[0],selection)
    save(out/'completed.json',dict(seconds=time.monotonic()-start,def_sha=sha(out/'final.def'),
                                   netlist=sha(out/'final.v'),inputs=sha(root/'provenance.json')))
    screen(db,out)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('core',choices=CORES)
    p.add_argument('--banks',type=int,choices=(1,4),default=1)
    p.add_argument('--work',type=Path,required=True)
    p.add_argument('--solver',type=Path,default=ROOT.parent/'Agentic-EDA/solver/v5')
    p.add_argument('--base',default='pnr')
    p.add_argument('--tag',default='local')
    p.add_argument('--guard',type=float,default=1.16)
    p.add_argument('--feedback',action='store_true',help='Include actual post-route OpenSTA violations from the specified base.')
    p.add_argument('--antenna',action='store_true',help='Use raw KLayout markers to selectively isolate affected input buses.')
    p.add_argument('--drc-from',help='Sibling run with library-cell markers in its filled GDS report.')
    p.add_argument('--lean-front',type=Path,help='Ibex direct-A evidence from lean_route45/front.py')
    p.add_argument('--pair-router',type=Path,help='v5 snapshot build from lean_route45/build.py')
    p.add_argument('--reuse-pair',type=Path,help='Previous immutable candidate directory, not a final DEF')
    p.add_argument('--pair-sha',help='Expected SHA-256 of its candidates.json from a trusted run')
    p.add_argument('--seed',type=Path,help='Parent v5 checkpoint for a changed ECO')
    p.add_argument('--seed-sha',help='Trusted seed.json SHA-256')
    p.add_argument('--move-buffers',type=int,default=0)
    p.add_argument('--local-repair',action='store_true')
    a=p.parse_args()
    if a.local_repair and not a.seed:p.error('local repair needs a seed')
    if a.move_buffers and not (1<=a.move_buffers<=15 and a.core=='ibex' and a.banks==1 and
            a.base=='leaneco' and a.guard==0 and a.feedback and not a.antenna and not a.drc_from):
        p.error('buffer moves require Ibex bank1 leaneco, guard 0 and feedback')
    if bool(a.seed)!=bool(a.seed_sha) or (a.seed and a.reuse_pair):
        p.error('provide both --seed and --seed-sha, without --reuse-pair')
    lean=None
    if any((a.lean_front,a.pair_router,a.reuse_pair,a.pair_sha,a.seed)):
        if not (a.lean_front and a.pair_router and a.core=='ibex' and a.banks==1 and a.tag):
            p.error('Lean mode needs --lean-front and --pair-router on bank1 Ibex')
        if bool(a.reuse_pair)!=bool(a.pair_sha):p.error('provide both --reuse-pair and --pair-sha')
        lean=(a.lean_front.resolve(),a.pair_router.resolve(),a.reuse_pair.resolve() if a.reuse_pair else None,a.pair_sha,
              a.seed.resolve() if a.seed else None,a.seed_sha,a.local_repair)
    if a.guard<0 or (a.guard==0 and not a.feedback):
        p.error('zero guard requires measured feedback, negative guards are invalid')
    solver=a.solver.resolve()
    sys.path[:0]=[str(solver/'src'),str(solver/'tools')]
    if os.name=='nt':sys.modules['resource']=types.SimpleNamespace()
    repair(a.work.resolve()/a.core/('bank'+str(a.banks)),solver,a.base,a.tag,a.guard,a.feedback,a.antenna,a.drc_from,lean,a.move_buffers)
