"""Local ECO for OpenROAD's routed Nangate45 archive. Keep the clock tree and
unaffected routes. Reconnect only moved pin contacts with a bounded maze search.
All distances are DEF units (2000 per micron). OpenROAD re-fills and extracts.
"""
import argparse, re, time, shutil, heapq, sys, itertools
from pathlib import Path
from collections import Counter,defaultdict
from functools import lru_cache
from compare45 import ROOT,CORES,sha,js,save,require
from agentic45 import source
sys.path.insert(0,str(ROOT/'native'))
from post_eco import limits

# The two fine-pitch routing layers. The third coordinate is the GDS layer.
layers={'via1_4':[(12,70,70),(13,70,140)],'via1_7':[(12,70,70),(13,70,140)],
        'via2_5':[(13,70,140),(14,70,70),(15,140,70)],
        'via2_4':[(13,70,140),(14,70,70),(15,70,140)],
        'via3_2':[(15,140,70)],'via3_1':[(15,70,140)]}
route=re.compile(r'metal([123]) (?:TAPER )?\( (\d+) (\d+)(?: \d+)? \) (?:\( ([*\d]+) ([*\d]+)(?: \d+)? \)|(via\S+))')
def pieces(line):
    m=route.match(line)
    if not m:
        require(line[5] not in '123' or line[6].isdigit(),line)
        return []
    l,x,y,u,v,via=m.groups()
    x,y=int(x),int(y)
    if via:return [(z,x-w,y-h,x+w,y+h) for z,w,h in layers[via]]
    u=x if u=='*' else int(u)
    v=y if v=='*' else int(v)
    return [(int(l)*2+9,min(x,u)-70,min(y,v)-70,max(x,u)+70,max(y,v)+70)]

def grid(x,y):
    return (x//380*380+190,y//280*280+140)

def dist(u,v):
    return abs(u[0]-v[0])+abs(u[1]-v[1])

def rects(s):
    return [tuple(round(float(q)*2000) for q in row.split()) for row in re.findall('RECT (.*?) ;',s)]

def library(macro):
    widths,access,boxes={},{},{}
    for part in macro.split('\nMACRO ')[1:]:
        name=part.split()[0]
        width=round(float(re.search(r'SIZE (\S+)',part)[1])*2000)
        widths[name]=width
        if '  PIN ' not in part:continue
        pins={b.split()[0]:rects(b) for b in part.split('\n  OBS')[0].split('\n  PIN ')[1:]}
        if '\n  OBS' in part:pins['OBS']=rects(part.split('\n  OBS')[1])
        boxes[name]=pins
        for p,rs in pins.items():
            if p in ('OBS','VDD','VSS'):continue
            opts=[]
            other=[r for k,o in pins.items() if k!=p for r in o]
            for x in range(190,width,380):
                for y in range(420,2661,280):
                    if not any(a<=x<=c and b<=y<=d for a,b,c,d in rs):continue
                    for via,w,h in [('via1_4',70,140),('via1_7',140,70)]:
                        if min(x,width-x)<w+50:continue
                        if any(max(a-x-w,x-c-w,0)**2+max(b-y-h,y-d-h,0)**2<130**2 for a,b,c,d in other):continue
                        opts.append((x,y,via))
                        break
            access[name,p]=opts
    return widths,access,boxes

def sites(x,y,orient,w,pts):
    return [(x+(w-a if orient in ('FN','S') else a),y+(2800-b if orient in ('FS','S') else b),v) for a,b,v in pts]

def wire(p,q):
    x,y,z=p;u,v,t=q
    if z!=t:return f'metal2 ( {x} {y} ) via2_5'
    require(x==u or y==v,'non-Manhattan')
    return f'metal{(z-9)//2} ( {x} {y} ) ( '+('*' if x==u else str(u))+' '+('*' if y==v else str(v))+' )'

def compress(path):
    last=None;out=[]
    for a,b in zip(path,path[1:]):
        direction=tuple(i==j for i,j in zip(a,b))
        if direction!=last:out.append(a)
        last=direction
    out.append(path[-1])
    return [wire(a,b) for a,b in zip(out,out[1:])]

class Board:
    """Spatial buckets for exact wire, enclosure and cut spacing on M2/M3."""
    def __init__(self):
        self.rows=defaultdict(list)
        self.pending=[]
        self.crossings=set()
        self.targets={}
    def put(self,k,boxes):
        for z,a,b,c,d in boxes:
            if z==14:self.crossings.add((k,(a+c)//2,(b+d)//2))
            shape=(a,b,c,d,k)
            for i in range((a-240)//1520,(c+240)//1520+1):
                for j in range((b-240)//1400,(d+240)//1400+1):
                    self.rows[z,i,j].append(shape)
    @lru_cache(60000)
    def clear(self,net,z,a,b,c,d):
        space=150 if z==12 else 160 if z==14 else 140
        for i in range(a//1520,c//1520+1):
            for j in range(b//1400,d//1400+1):
                for x,y,u,v,n in self.rows.get((z,i,j),()):
                    if net==n and z in (13,15):continue
                    if x>=c+space or y>=d+space or u<=a-space or v<=b-space:continue
                    if max(x-c,a-u,0)**2+max(y-d,b-v,0)**2<space**2:return False
        return True
    def ok(self,net,z,a,b,c,d):
        if not self.clear(net,z,a,b,c,d):return False
        space=150 if z==12 else 160 if z==14 else 140
        for l,x,y,u,v,n in self.pending:
            if z==l and net!=n and max(x-c,a-u,0)**2+max(y-d,b-v,0)**2<space**2:return False
        return True
    def stack(self,k,x,y,via):
        if not via:return True
        return all(self.ok(k,z,x-w,y-h,x+w,y+h)for z,w,h in layers[via])
    def join(self,k,old,options,budget=450):
        starts=[(x,y,v) for x,y,v in options if self.stack(k,x,y,v)]
        if not starts:return
        tx,ty,tz=old
        goals=self.targets.get((k,old),{})
        queue=[]; seen={};prev={};v1={}
        for x,y,v in starts:
            p=(x,y,13)
            v1[p]=v
            heapq.heappush(queue,(dist(p,old),0,p))
            seen[p]=0
        while queue and budget>0:
            _,cost,p=heapq.heappop(queue)
            if cost>seen[p]:continue
            if p==old or (p in goals and all(self.ok(k,*r) for line in goals[p]for r in pieces(line))):
                tail=goals.get(p,[])
                path=[p]
                while p in prev:
                    p=prev[p];path.append(p)
                ls=[l for l in compress(path) if 'via2_' not in l or (k,int(l.split()[2]),int(l.split()[3])) not in self.crossings]
                if v1[p]:ls.append(f'metal1 ( {p[0]} {p[1]} ) {v1[p]}')
                ls.extend(tail)
                self.pending.extend((*b,k)for s in ls for b in pieces(s))
                return ls
            budget-=1
            x,y,z=p
            for u,v,l in ((x+380,y,z),(x-380,y,z),(x,y+280,z),(x,y-280,z),(x,y,28-z)):
                q=(u,v,l)
                if not (150<=u<=self.die-150 and 150<=v<=self.die-150):continue
                price=cost+(850 if z!=l else 380 if u!=x else 280)
                if l==z and ((x==u)==(z==15)):price+=150
                if price>=seen.get(q,1<<30):continue
                if l!=z:
                    if (k,x,y) not in self.crossings and not self.stack(k,x,y,'via2_5'):continue
                elif not self.ok(k,z,min(x,u)-70,min(y,v)-70,max(x,u)+70,max(y,v)+70):continue
                seen[q]=price;prev[q]=p
                heapq.heappush(queue,(price+dist(old,q)//(3 if goals else 1)+(650 if l!=tz else 0),price,q))
    def commit(self):
        self.clear.cache_clear()
        for *b,k in self.pending:self.put(k,[b])
        self.pending.clear()

class Eco:
    def __init__(self,core,prior=None,pending=None,report=None):
        self.core=core
        root=source(core,1)/'native45'
        ck=js(root/'checks.json')
        src=root/ck['directory']
        if prior:src=prior
        self.src=src
        self.w,self.access,self.boxes=library((root/'input/macro.mod.lef').read_text())
        self.report=prior/'audit/result/pinpoint.rpt' if prior else root/'retry10/pin_power/result/pinpoint.rpt'
        if report:self.report=report
        self.bad=limits(self.report)
        if pending:
            previous=js(pending/'edits.json')
            require(previous['source']==sha(src/'final.def'),'changed baseline')
            self.bad={s:v for s,v in self.bad.items()if s in previous['failed']}
            src=pending
        self.ant={} if prior else js(root/'antenna-markers.json')['markers_by_net']
        self.data=src/'final.def'
        if not prior and not pending:require(sha(self.data)==ck['exported_sha256']['final.def'],'DEF mismatch')
        if pending:self.ant={}
        d=self.data.read_text()
        self.v=(src/'final.v').read_text()
        self.v=re.sub(r'(?m)^\s*FILLCELL_\w+\s+\S+\s*\(\s*\);','',self.v)
        aliases={n:p for p,n in re.findall(r'(?m)^ assign (\S+) = (n\[\d+\]);',self.v)}
        self.v=re.sub(r'(?m)^ assign \S+ = n\[\d+\];','',self.v)
        alias=lambda a:aliases.get(a[0],a[0])
        d=re.sub(r'\bn\[\d+\]',alias,d)
        self.v=re.sub(r'\bn\[\d+\]',alias,self.v)
        self.head,other=d.split('\nCOMPONENTS ')
        body,mid=other.split('END COMPONENTS')
        self.cells={}
        self.placed={}
        self.free=set()
        ox,oy,n=map(int,re.search(r'ROW ROW_0 \S+ (\d+) (\d+) \w+ DO (\d+)',self.head).groups())
        self.rows={int(y):orient for y,orient in re.findall(r'ROW ROW_\d+ \S+ \d+ (\d+) (\w+) DO',self.head)}
        for y in self.rows:self.free.update((a,y)for a in range(ox,ox+n*380,380))
        for line in body.split(';')[1:]:
            if not line.strip():continue
            inst,m=line.split()[1:3]
            if m.startswith('FILLCELL_'):continue
            x,y,o=re.search(r'(?:FIXED|PLACED) \( (\d+) (\d+) \) (\w+)',line).groups()
            self.place(inst,m,int(x),int(y),o,line.strip())
        self.mid,nets=mid.split('\nNETS ')
        self.nets={};self.links={};self.routes={}
        self.board=Board()
        self.board.die=int(re.search(r'DIEAREA .*?\) \( (\d+)',self.head)[1])
        for x,y in re.findall(r'metal1 0 \+ SHAPE STRIPE \( (\d+) (\d+) \) via1_',self.mid):
            x,y=int(x),int(y)
            self.board.put('pg',[(z,x-590,y-245,x+590,y+245)for z in (13,15)])
        for raw in nets.split('END NETS')[0].split(';')[1:]:
            if not raw.strip():continue
            name=raw.split()[1]
            first,*rest=re.split(r'\s+(?:\+ ROUTED|NEW) ',raw.strip())
            self.nets[name]=first
            self.routes[name]=rest
            for inst,pin in re.findall(r'\( (\S+) (\S+) \)',first):
                if inst!='PIN':self.links[inst,pin]=name
            for ln in rest:
                if ln.startswith(('metal1 ','metal2 ','metal3 ')) and name not in self.ant:
                    self.board.put(name,pieces(ln))
                    if 'via3_' in ln:
                        u,v=map(int,route.match(ln).groups()[1:3])
                        self.board.put(name,[(16,u-70,v-70,u+70,v+70)])
        self.edits=[]
        self.fail={}
        self.changes={}
        self.add=[]
        self.interposed={}
        self.input_remap={}
        self.lib={}
        for block in (root/'input/cells.lib').read_text().split('\n  cell (')[1:]:
            cap=re.search(r'\bmax_capacitance\s*:\s*([\d.]+)',block)
            if cap:self.lib[block.split(')')[0]]=float(cap[1])
    def place(self,inst,m,x,y,o,line=None):
        self.placed[inst]=(m,x,y,o)
        self.cells[inst]=line or f'- {inst} {m} + PLACED ( {x} {y} ) {o}'
        for a in range(x,x+self.w[m],380):
            self.free.discard((a,y))
    def options(self,m,cx,cy,old=None,radius=8):
        avail=self.free
        if old:
            om,ox,oy,_=self.placed[old]
            for a in range(ox,ox+self.w[om],380):avail.add((a,oy))
        w=self.w[m]
        candidates=[]
        for y in range(cy//2800*2800-radius*2800,cy+radius*2800+1,2800):
            if y not in self.rows:continue
            ix=(cx-w//2)//380*380
            for x in range(ix-radius*5*380,ix+radius*5*380,380):
                if (x,y) in avail and all((a,y)in avail for a in range(x+380,x+w,380)):
                    candidates.append((abs(x+w//2-cx)+abs(y+1400-cy),x,y))
        if old:
            for a in range(ox,ox+self.w[om],380):avail.discard((a,oy))
        for _,x,y in sorted(candidates):
            o=self.rows[y]
            for orient in [o,'FN' if o=='N' else 'S']:yield x,y,orient
    def contacts(self,inst):
        m,x,y,o=self.placed[inst]
        pins={}
        for pin,rs in self.boxes[m].items():
            if (inst,pin)not in self.links:continue
            k=self.links[inst,pin]
            cand=[]
            for line in self.routes[k]:
                if not line.startswith('metal1 '):continue
                _,a,b,*_=route.match(line).groups()
                u,v=int(a)-x,int(b)-y
                if o in ('FN','S'):u=self.w[m]-u
                if o in ('FS','S'):v=2800-v
                if any(l-20<=u<=r+20 and b-20<=v<=t+20 for l,b,r,t in rs):
                    cand.append((k,line,(int(a),int(b),13)))
            if not cand:raise ValueError((inst,m,pin,k,cand))
            pins[pin]=cand[0]
            for i,pt in enumerate(cand[1:]):pins[pin+'.'+str(i)]=pt
        return pins
    def connect(self,m,cx,cy,terms,old=None,effort=1):
        b=self.board
        b.clear.cache_clear()
        pins=sorted((p for p in terms if '.' not in p),key=lambda p:len(self.access[m,p]))
        if any(not self.access[m,p]for p in pins):return
        for count,(x,y,o) in enumerate(self.options(m,cx,cy,old,effort*5)):
            if count>=effort*30:break
            locs={p:sites(x,y,o,self.w[m],self.access[m,p]) for p in pins}
            b.pending.clear()
            if not all(any(b.stack(terms[p][0],*pt) for pt in locs[p])for p in pins):continue
            for order in (pins,pins[::-1]):
                lengths=[]
                b.pending.clear()
                for p in order:
                    k,target=terms[p]
                    lines=b.join(k,target,locs[p],180*effort)
                    if lines is None:break
                    lengths.append((k,lines))
                    ok=True
                    for alt,(net,t) in terms.items():
                        if alt.startswith(p+'.'):
                            bridge=b.join(k,t,[(target[0],target[1],'')],400*effort)
                            if bridge is None:ok=False;break
                            lengths.append((k,bridge))
                    if not ok:break
                else:
                    return x,y,o,lengths
        b.pending.clear()
    def apply(self,inst,m,sol):
        x,y,o,links=sol
        self.place(inst,m,x,y,o)
        self.board.commit()
        for k,ls in links:self.routes[k].extend(ls)
    def resize(self,inst,pin,cap,effort=1):
        m,x,y,o=self.placed[inst]
        stem=m.split('_X')[0]+'_X'
        sizes=[q for q in self.lib if q.startswith(stem) and self.lib[q]>=cap*1.07 and self.lib[q]>self.lib[m] and q!='OAI221_X4']
        if not sizes:return 'no stronger cell'
        q=min(sizes,key=lambda q:self.w[q])
        pins=self.contacts(inst)
        b=self.board
        # Remove old cut occupancy only during the search. M2 metal is retained conservatively.
        saved={}
        for k,ln,(u,v,z) in pins.values():
            key=(12,u//1520,v//1400)
            saved.setdefault(key,b.rows[key])
            b.rows[key]=[a for a in b.rows[key] if a[:2]!=(u-70,v-70)]
        sol=self.connect(q,x+self.w[m]//2,y+1400,{p:(k,t)for p,(k,_,t)in pins.items()},inst,effort)
        for key,rows in saved.items():b.rows[key]=rows
        if not sol:return 'blocked '+q
        for k,line,t in pins.values():self.routes[k].remove(line)
        for a in range(x,x+self.w[m],380):self.free.add((a,y))
        self.apply(inst,q,sol)
        self.changes[inst]=q
        self.edits.append(dict(inst=inst,old=m,new=q,cap_fF=cap,from_xy=[x,y],to_xy=sol[:2]))
    def isolate_port(self,k):
        raw=self.routes[k]
        xp,yp=map(int,re.search(r'- '+re.escape(k)+r' \+ NET .*?\+ (?:PLACED|FIXED) \( (\d+) (\d+)',self.mid,re.S).groups())
        segment=next(s for s in raw if s.startswith('metal3 ') and f'{xp} * 0' in s)
        x0=int(segment.split()[2])
        n='meridian_port_'+re.sub(r'\W','',k)
        inst='portiso_'+re.sub(r'\W','',k)
        cp='CLKBUF_X3' if k=='clk' else 'BUF_X4'
        raw.remove(segment)
        # At a short pin escape move the via along the existing track to
        # separate the new input and output. Do not widen the outline.
        if xp-x0<350:
            side=f'metal3 ( {x0} {yp} ) via3_2'
            for line in raw[:]:
                vertical=re.fullmatch(r'metal4 \( '+str(x0)+' '+str(yp)+r' \) \( \* (\d+) \)',line)
                horizontal=re.fullmatch(r'metal5 \( (\d+) '+str(yp)+r' \) \( '+str(x0)+r' \* \)',line)
                if vertical and int(vertical[1])-yp==2240:
                    y2=yp+840
                    raw[raw.index(line)]=line.replace(str(yp),str(y2))
                    raw[raw.index(side)]=side.replace(str(yp),str(y2))
                    yp0=yp
                    yp=y2
                    break
                if horizontal and x0-int(horizontal[1])==1120:
                    raw.remove(line)
                    via4=f'metal4 ( {x0} {yp} ) via4_0'
                    for v in [side,via4]:raw[raw.index(v)]=v.replace(str(x0),horizontal[1])
                    x0=int(horizontal[1])
                    break
        for i,s in enumerate(raw):
            if s==f'metal3 ( {x0} {yp} ) via3_2' and xp-x0<350:raw[i]=s.replace('via3_2','via3_1')
            self.board.put(n,pieces(raw[i]))
        xg=grid(x0-190,yp)[0]
        b=self.board
        if x0!=xg:
            ext=wire((x0,yp,15),(xg,yp,15))
            raw.append(ext);b.put(n,pieces(ext))
        target=(xg,yp,15)
        if 'yp0' in locals():yp=yp0
        b.clear.cache_clear()
        for delta in [1,0,-280,280,560,-560,840,-840,1120,-1120,1400,-1400,1680,-1680]:
            a=grid(xp-1200,yp)[0]
            turn=[(xp,yp,15),(xp,yp+delta,15),(a,yp+delta,15)]
            if delta==1:
                turn=[(xp,yp,15),(grid(xp-300,yp)[0],yp,15)]
                ls=compress(turn)
            elif not delta:
                turn=[(xp,yp,13),(a,yp,13)]
                ls=compress(turn)+[f'metal2 ( {xp} {yp} ) via2_4']
            else:ls=compress(turn)
            if not all(b.ok(k,*box)for line in ls for box in pieces(line)):
                if not delta:print('M2 blocked',k,[box for line in ls for box in pieces(line)if not b.ok(k,*box)],flush=True)
                continue
            # Occupy the port stub before searching for its buffer.
            b.put(k,[box for line in ls for box in pieces(line)])
            sol=self.connect(cp,xp-8400,yp,{'A':(k,turn[-1]),'Z':(n,target)},effort=5)
            if sol:break
            print('port congestion',k,delta,flush=True)
        else:
            print('port blocked',k,xp,yp,x0,xg,flush=True)
            self.fail[k]='port'
            raw.append(segment)
            return
        self.routes[n]=raw;self.routes[k]=ls
        head=self.nets[k]
        self.nets[n]=head.replace('- '+k+' ','- '+n+' ').replace(f'( PIN {k} )',f'( {inst} Z )')
        self.nets[k]=f'- {k} ( PIN {k} ) ( {inst} A ) + USE '+('CLOCK' if k=='clk' else 'SIGNAL')
        for link,v in list(self.links.items()):
            if v==k:self.links[link]=n
        self.apply(inst,cp,sol)
        self.input_remap[k]=n
        self.add.append((cp,inst,k,n))
        self.edits.append(dict(inst=inst,old=None,new=cp,antenna=k,to_xy=sol[:2]))
    def booster(self,inst,pin,cap):
        # Keep the original driver. Reuse a second, legal M1 access on its
        # output for a short net into the new buffer, leaving the trunk intact.
        m,x,y,o=self.placed[inst]
        old=self.contacts(inst)
        k,wire0,pt=old[pin]
        n='meridian_stub_'+inst
        buf='boost_'+inst
        while n in self.nets or buf in self.cells:
            n+='_r'
            buf+='_r'
        cp='BUF_X2' if cap>52 else 'BUF_X1'
        if cap>113:cp='BUF_X4'
        board=self.board
        board.clear.cache_clear()
        terms={'Z':(k,pt)}
        for p,(signal,line,t) in old.items():
            if p.startswith(pin+'.'):terms['Z.'+p]=(k,t)
        for a,b,via in sites(x,y,o,self.w[m],self.access[m,pin]):
            if not board.stack(n,a,b,via):continue
            contact=f'metal1 ( {a} {b} ) {via}'
            terms['A']=(n,(a,b,13))
            sol=self.connect(cp,a,b,terms,effort=2)
            if not sol:continue
            if not all(board.ok(n,*box) for box in pieces(contact)):
                board.pending.clear()
                continue
            self.nets[k]=self.nets[k].replace(f'( {inst} {pin} )',f'( {buf} Z )')
            self.nets[n]=f'- {n} ( {inst} {pin} ) ( {buf} A ) + USE SIGNAL'
            self.routes[n]=[contact]
            board.put(n,pieces(contact))
            for p,(_,ln,_) in old.items():
                if p.split('.')[0]==pin:self.routes[k].remove(ln)
            self.interposed[inst]=(pin,k,n)
            self.add.append((cp,buf,n,k))
            self.apply(buf,cp,sol)
            self.edits.append(dict(inst=buf,old=None,new=cp,driver=inst,cap_fF=cap,to_xy=sol[:2]))
            return True
        return False
    @staticmethod
    def edges(lines):
        # Walk the unbranched prefix, and only split a graph bridge.
        conn=defaultdict(list)
        for s in lines:
            m=re.fullmatch(r'metal(\d+) (?:TAPER )?\( (\d+) (\d+) \) (?:\( ([*\d]+) ([*\d]+) \)|(via\S+))',s)
            if not m:continue
            z,x,y,u,v,via=m.groups()
            z,x,y=int(z)*2+9,int(x),int(y)
            a=x,y,z
            t=(x,y,z+2) if via else (x if u=='*' else int(u),y if v=='*'else int(v),z)
            conn[a].append((s,t));conn[t].append((s,a))
        return conn
    def splice(self,inst,pin,cap):
        k,root,point=self.contacts(inst)[pin]
        net=self.routes[k]
        conn=self.edges(net)
        board=self.board
        cp='BUF_X2' if cap>52 else 'BUF_X1'
        if cap>113:cp='BUF_X4'
        n='meridian_stub_'+inst
        buf='boost_'+inst
        upstream=[root]
        candidates=[]
        pos=point
        if pin+'.0' in self.contacts(inst):return False
        for i in range(8):
            outgoing=[(s,t)for s,t in conn[pos] if s not in upstream]
            if len(outgoing)!=1:break
            line,end=outgoing[0]
            x,y,z=pos
            u,v,l=end
            if l<13 or l>15:break
            if l!=z:
                candidates.append((list(upstream),[line],[],pos,end))
            else:
                length=dist(pos,end)
                if length>=380:
                    step=380 if y==v else 280
                    dx,dy=(u-x)*step//length,(v-y)*step//length
                    pts=[(x+dx*j,y+dy*j,z) for j in range(length//step+1)]
                    pts=[a for a in pts if a[:2]==grid(*a[:2])]
                    for j in sorted(range(0,len(pts)-1),key=lambda r:abs(r-len(pts)//2))[:3]:
                        a,b=pts[j],pts[min(j+3,len(pts)-1)]
                        if dist(a,b)<380:continue
                        candidates.append((list(upstream),[line],
                            [wire(pos,a)if pos!=a else '',wire(end,b)if end!=b else ''],a,b))
            upstream.append(line)
            pos=end
            if dist(point,end)>30000:break
        saved={}
        for ix,(up,remove,split,a,b) in enumerate(candidates):
            if a[:2]!=grid(*a[:2]) or b[:2]!=grid(*b[:2]):continue
            dn=[s for s in net if s not in up+remove]
            if split:
                if split[0]:up.append(split[0])
                if split[1]:dn.append(split[1])
            if not dn:continue
            # Save and restore exactly the buckets touched by this transaction.
            touched=[shape for line in net for shape in pieces(line)]
            buckets={(z,i,j) for z,x,y,u,v in touched for i in range((x-240)//1520,(u+240)//1520+1)
                     for j in range((y-240)//1400,(v+240)//1400+1)}
            for key in buckets:
                saved[key]=board.rows[key]
                board.rows[key]=[row for row in saved[key] if row[-1]!=k]
            oldcuts={(k,(x+u)//2,(y+v)//2)for z,x,y,u,v in touched if z==14}
            board.crossings.difference_update(oldcuts)
            board.put(k,[s for line in dn for s in pieces(line)])
            board.put(n,[s for line in up for s in pieces(line)])
            sol=self.connect(cp,*a[:2],{'A':(n,a),'Z':(k,b)},effort=2)
            if sol:
                self.nets[k]=self.nets[k].replace(f'( {inst} {pin} )',f'( {buf} Z )')
                self.nets[n]=f'- {n} ( {inst} {pin} ) ( {buf} A ) + USE SIGNAL'
                self.routes[n]=up
                self.routes[k]=dn
                self.interposed[inst]=(pin,k,n)
                self.add.append((cp,buf,n,k))
                self.apply(buf,cp,sol)
                self.edits.append(dict(inst=buf,old=None,new=cp,driver=inst,cap_fF=cap,to_xy=sol[:2],cut=remove))
                return True
            board.rows.update(saved)
            board.crossings.difference_update((n,x,y)for _,x,y in oldcuts)
            board.crossings.update(oldcuts)
        return False
    def taps(self,inst,pin):
        """Generate alternative contacts only on the same electrical net.
        Interior M4 taps use a via3_2 and a short M3 escape on a free track.
        """
        board=self.board
        board.targets={}
        for p,(k,line,pt) in self.contacts(inst).items():
            if '.' in p or any(i.startswith(p+'.') for i in self.contacts(inst)):continue
            ts={pt:[]}
            for ln in self.routes[k]:
                m=re.match(r'metal([234]) \( (\d+) (\d+) \) \( ([\d*]+) ([\d*]+) \)',ln)
                if not m:continue
                z,x,y,u,v=m.groups()
                x,y=int(x),int(y)
                u=x if u=='*' else int(u);v=y if v=='*' else int(v)
                z=2*int(z)+9
                if x==u:
                    pts=[(x,j)for j in range(min(y,v)//280*280+140,max(y,v)+1,280) if j>=min(y,v)]
                else:
                    pts=[(i,y)for i in range(min(x,u)//380*380+190,max(x,u)+1,380) if i>=min(x,u)]
                for a,b in pts:
                    if dist((a,b),pt)>40000:continue
                    if z!=17:
                        if grid(a,b)==(a,b):ts[a,b,z]=[]
                        continue
                    if x!=u:continue
                    if min(abs(b-y),abs(b-v))<560:continue
                    if not board.ok(k,16,a-70,b-70,a+70,b+70):continue
                    for g in [grid(a,b)[0]+offset for offset in (0,-380,380)]:
                        extra=[f'metal3 ( {a} {b} ) via3_2']
                        if g!=a:extra.append(wire((g,b,15),(a,b,15)))
                        if all(board.ok(k,*box) for s in extra for box in pieces(s)):
                            ts.setdefault((g,b,15),extra)
            board.targets[k,pt]=ts
    def alternate(self,inst,pin,cap):
        # A lower-layer island can be surrounded on all sides. Follow the
        # existing tree across upper metal and attach on the same branch.
        m,x,y,o=self.placed[inst]
        sizes=[q for q in self.lib if q.startswith(m.split('_X')[0]+'_X') and
               self.lib[q]>=cap*1.07 and self.lib[q]>self.lib[m] and q!='OAI221_X4']
        if not sizes:return False
        q=min(sizes,key=lambda q:self.w[q])
        pins=self.contacts(inst)
        board=self.board
        choices={}
        for p,(k,line,pt)in pins.items():
            edges=self.edges(self.routes[k])
            seen={pt}
            todo=[pt]
            while todo:
                a=todo.pop()
                for name,t in edges[a]:
                    if t[2]==11 or t in seen:continue
                    todo.append(t);seen.add(t)
                    if a[2]==t[2] and a[2]in (13,15):
                        if a[1]==t[1]:
                            for b in range(min(a[1],t[1])//280*280+140,max(a[1],t[1]),280):
                                if min(a[1],t[1])<b:seen.add((a[0],b,a[2]))
                        else:
                            for b in range(min(a[0],t[0])//380*380+190,max(a[0],t[0]),380):
                                if min(a[0],t[0])<b:seen.add((b,a[1],a[2]))
            options=sorted([v for v in seen if v[2] in (13,15)and v[:2]==grid(*v[:2])],key=lambda r:(dist(r,pt),r))
            chosen=[];covered=set()
            for a in options:
                if a in covered:continue
                visited={a};queue=[a]
                while queue and len(visited)<200:
                    u,v,z=queue.pop()
                    for w,h,l in [(u+380,v,z),(u-380,v,z),(u,v+280,z),(u,v-280,z),(u,v,28-z)]:
                        if (w,h,l) in visited:continue
                        if z!=l:
                            if (k,u,v) not in board.crossings and not board.stack(k,u,v,'via2_5'):continue
                        elif not board.ok(k,z,min(u,w)-70,min(v,h)-70,max(u,w)+70,max(v,h)+70):continue
                        visited.add((w,h,l));queue.append((w,h,l))
                covered.update(visited)
                if len(visited)>=200:
                    chosen.append(a)
                    if len(chosen)==3:break
            choices[p]=chosen or [pt]
        print('branch',inst,[(p,dist(v[0],pins[p][2]))for p,v in choices.items()],flush=True)
        for rank in (0,1,2):
            terms={p:(pins[p][0],v[min(rank,len(v)-1)])for p,v in choices.items()}
            if rank and all(rank>=len(v)for v in choices.values()):break
            sol=self.connect(q,x+self.w[m]//2,y+1400,terms,inst,effort=5)
            if not sol:continue
            for k,line,t in pins.values():self.routes[k].remove(line)
            for a in range(x,x+self.w[m],380):self.free.add((a,y))
            self.apply(inst,q,sol)
            self.changes[inst]=q
            self.edits.append(dict(inst=inst,old=m,new=q,cap_fF=cap,from_xy=[x,y],to_xy=sol[:2],branch=terms))
            return True
        return False
    def branch_buffer(self,inst,pin,cap,min_sinks=1):
        from eco_tree45 import graph,seg
        k=self.links[inst,pin]
        cp='BUF_X2' if cap>54 else 'BUF_X1'
        name='eco_branch_'+inst
        oi='isolate_'+inst
        while name in self.nets or oi in self.cells:
            oi+='_r'
            name+='_r'
        board=self.board
        board.targets={}
        net=self.routes[k]
        edges=graph(net)
        links=[v for v,n in self.links.items() if n==k]
        labels={};groups=defaultdict(set)
        for i,p in links:
            try:pts=self.contacts(i)
            except ValueError:return False
            for token,(signal,_,pt) in pts.items():
                if token.split('.')[0]!=p:continue
                a=(*pt[:2],1)
                labels[a]=i,p
                groups[i,p].add(a)
        neighbors=defaultdict(set)
        for u,v in edges:
            neighbors[u].add(v);neighbors[v].add(u)
        for group in groups.values():
            for u in group:neighbors[u].update(group-{u})
        root=next(iter(groups[inst,pin]))
        def split(e):
            reached={root};q=[root]
            while q:
                cur=q.pop()
                for t in neighbors[cur]:
                    if t in reached or tuple(sorted((cur,t)))==e:continue
                    q.append(t);reached.add(t)
            return reached
        def candidates():
            for a,b in edges:
                if a[2]!=b[2] or not 2<=a[2]<=4:continue
                if dist(a,b)<950:continue
                up=split((a,b))
                if (a in up)==(b in up):continue
                sinks={v for p,v in labels.items()if p not in up}
                if len(sinks)<min_sinks or (inst,pin) in sinks:continue
                layer=a[2]
                if a[0]==b[0]:pts=[(a[0],y,layer) for y in range(a[1]//280*280+140,b[1],280) if a[1]+(560 if layer==4 else 0)<=y<=b[1]-(560 if layer==4 else 0)]
                elif layer!=4:pts=[(x,a[1],layer)for x in range(a[0]//380*380+190,b[0],380) if x>=a[0]]
                else:continue
                for j in range(0,len(pts)-2,3):
                    d,e=pts[j],pts[min(j+(7 if layer==4 and min_sinks==1 else 2),len(pts)-1)]
                    if layer<4 and (grid(*d[:2])!=d[:2] or grid(*e[:2])!=e[:2]):continue
                    if layer==4 and (dist(d,e)<560 or any(not board.ok(k,16,x-70,y-70,x+70,y+70)for x,y,_ in (d,e))):continue
                    score=dist(d,root)-2500*len(sinks)
                    yield score,(a,b),d,e,up,sinks
        proposals=sorted(candidates(),key=lambda s:s[0])
        orig=[box for ln in net for box in pieces(ln)]
        keys={(z,i,j)for z,x,y,u,v in orig for i in range((x-240)//1520,(u+240)//1520+1) for j in range((y-240)//1400,(v+240)//1400+1)}
        saved={key:board.rows[key]for key in keys}
        cuts={(k,(x+u)//2,(y+v)//2)for z,x,y,u,v in orig if z==14}
        trials=proposals[:60] if min_sinks>1 else proposals[:24]+proposals[24::max(1,len(proposals)//90)]
        for cost,(a,b),d,e,up,sinks in trials:
            side={True:[],False:[]}
            for (u,v),ln in edges.items():
                if (u,v)!=(a,b):side[u in up].append(ln)
            if a!=d:side[a in up].append(seg(a,d))
            if e!=b:side[b in up].append(seg(e,b))
            terminal={}
            for t,isup in [(d,a in up),(e,b in up)]:
                x,y,z=t
                if z==4:
                    g=grid(x,y)[0]
                    extra=[f'metal3 ( {x} {y} ) via3_2']
                    if g!=x:extra.append(seg((x,y,3),(g,y,3)))
                    if not all(board.ok(k,*box)for ln in extra for box in pieces(ln)):break
                    side[isup].extend(extra)
                    x,z=g,3
                terminal['A' if isup else 'Z']=(k if isup else name,(x,y,z*2+9))
            if len(terminal)!=2:continue
            for key in saved:board.rows[key]=[r for r in saved[key]if r[-1]!=k]
            board.crossings.difference_update(cuts)
            additions=[s for z in side for l in side[z] for s in pieces(l)]
            extras={(z,i,j)for z,x,y,u,v in additions for i in range((x-240)//1520,(u+240)//1520+1)for j in range((y-240)//1400,(v+240)//1400+1)}-keys
            for key in extras:saved.setdefault(key,board.rows[key][:])
            for key in extras:board.rows[key]=[r for r in saved[key]if r[-1]!=k]
            board.put(k,[s for l in side[True]for s in pieces(l)])
            board.put(name,[s for l in side[False]for s in pieces(l)])
            sol=self.connect(cp,d[0],d[1],terminal,effort=1)
            if sol:
                self.routes[k]=side[True]
                self.routes[name]=side[False]
                self.nets[name]=f'- {name} ( {oi} Z )'
                for i,p in sorted(sinks):
                    term=f'( {i} {p} )'
                    require(term in self.nets[k],term)
                    self.nets[k]=self.nets[k].replace(term,'')
                    self.nets[name]+=' '+term
                    self.interposed[i,p]=(p,k,name)
                    self.links[i,p]=name
                self.nets[name]+=' + USE SIGNAL'
                self.nets[k]=self.nets[k].replace('+ USE',f'( {oi} A ) + USE')
                self.add.append((cp,oi,k,name))
                self.apply(oi,cp,sol)
                self.edits.append(dict(inst=oi,new=cp,old=None,driver=inst,to_xy=sol[:2],branch_sinks=len(sinks),cut_xy=[d,e]))
                return True
            board.rows.update(saved)
            board.crossings.difference_update((name,x,y)for _,x,y in cuts)
            board.crossings.update(cuts)
            board.clear.cache_clear()
        return False
    def heal(self,stage):
        """Join endpoint groups using every interior branch point. When a
        segment of an old tree ran through another via, those receivers stay
        on the buffer input. Check connectivity before moving any terminal."""
        from eco_tree45 import graph
        data=(stage/'final.def').read_text().split('\nNETS ')[1].split('END NETS')[0]
        source_lines={s.split()[1]:s for s in data.split(';')[1:]if s.strip()}
        def components(lines):
            edges=graph(lines)
            nbr=defaultdict(set)
            for a,b in edges:
                nbr[a].add(b);nbr[b].add(a)
            out=[]
            while nbr:
                q=[next(iter(nbr))];seen=set()
                while q:
                    a=q.pop()
                    if a in nbr:
                        seen.add(a)
                        q.extend(nbr.pop(a))
                out.append(seen)
            return edges,out
        for item in js(stage.parent/'r4/edits.json')['edits']:
            if 'cut' not in item:continue
            buf=item['inst']
            before=self.links[buf,'A']
            after=self.links[buf,'Z']
            edges,parts=components(self.routes[after])
            if len(parts)==1:continue
            pins={}
            for i,p in re.findall(r'\( (\w+) (\w+) \)',self.nets[after]):
                for token,(_,_,t)in self.contacts(i).items():
                    if token.split('.')[0]==p:pins[(*t[:2],1)]=(i,p)
            if any(list(pins.values()).count(v)>1 for v in pins.values()):continue
            z=next(a for a,v in pins.items()if v==(buf,'Z'))
            old=next(s for s in parts if z in s)
            front=re.split(r'\s+(?:\+ ROUTED|NEW) ',source_lines[after].strip())[1:]
            left,groups=components(front)
            keep=next(s for s in groups if z in s)
            take=[s for (a,b),s in left.items()if a not in keep]
            merged=self.routes[before]+take
            require(len(components(merged)[1])==1,'ambiguous wire split '+buf)
            self.routes[before]=merged
            self.routes[after]=[s for (a,b),s in left.items()if a in keep]
            moves=[]
            for t,(i,p) in pins.items():
                if t in old:continue
                term=f'( {i} {p} )'
                self.nets[before]=self.nets[before].replace('+ USE',term+' + USE')
                self.nets[after]=self.nets[after].replace(term,'')
                self.links[i,p]=before
                self.v,count=re.subn(r'(\s'+i+r' \([^;]*?\.'+p+r'\()'+re.escape(after)+r'\)',lambda a:a[1]+before+')',self.v)
                require(count==1,'pin edit '+term)
                moves.append(i+'/'+p)
            self.edits.append(dict(branch_fix=buf,retained_on_input=moves))
            print(buf,'restored',len(moves),'taps',flush=True)
    def normalize(self):
        from eco_tree45 import tree
        src=source(self.core,1)/'native45'
        old=(src/js(src/'checks.json')['directory']/'final.def').read_text().split('\nNETS ')[1].split('END NETS')[0]
        ref={s.split()[1]:s for s in old.split(';')[1:]if s.strip()}
        count=0
        for k,rs in self.routes.items():
            if '( PIN 'in self.nets[k] or not rs:continue
            if k in ref and rs==re.split(r'\s+(?:\+ ROUTED|NEW) ',ref[k].strip())[1:]:continue
            self.routes[k]=tree(rs)
            count+=1
        print('canonicalized',count,flush=True)
    def write(self,p,secs):
        p.mkdir(parents=True,exist_ok=True)
        require(not (p/'audit').exists(),'use a new output')
        lines=[self.head,f'COMPONENTS {len(self.cells)} ;']
        lines.extend('    '+s+' ;' for s in self.cells.values())
        lines.extend(['END COMPONENTS'+self.mid,f'NETS {len(self.nets)} ;'])
        for name,s in self.nets.items():
            r=self.routes[name]
            lines.append('    '+s+('\n      + ROUTED '+'\n      NEW '.join(r)if r else '')+' ;')
        lines+=['END NETS','END DESIGN','']
        (p/'final.def').write_bytes('\n'.join(lines).encode())
        v=re.sub(r'(?m)^ (\w+) (\w+) \(',lambda a:' '+self.changes.get(a[2],a[1])+' '+a[2]+' (',self.v)
        for old,new in self.input_remap.items():
            v=re.sub(r'(\.\w+\()'+re.escape(old)+r'\)',lambda a:a[1]+new+')',v)
        for inst,(pin,k,n)in self.interposed.items():
            if isinstance(inst,tuple):inst=inst[0]
            v,count=re.subn(r'(\s'+inst+r' \([^;]*?\.'+pin+r'\()'+re.escape(k)+r'\)',lambda a:a[1]+n+')',v)
            require(count==1,inst)
        if self.add:
            wires=''.join(' wire '+n+';\n' for n in dict.fromkeys(list(self.input_remap.values())+[v[2]for v in self.interposed.values()]))
            v=v.replace(' wire ',wires+' wire ',1)
            v=v.replace('endmodule',''.join(f' {m} {inst} (.A({a}), .Z({z}));\n'for m,inst,a,z in self.add)+'endmodule')
        (p/'final.v').write_bytes(v.encode())
        save(p/'edits.json',dict(source=sha(self.data),report=sha(self.report),edits=self.edits,failed=self.fail,seconds=secs))
        print(self.core,len(self.edits),'changes',len(self.fail),'unresolved',Counter(self.fail.values()).most_common(10),round(secs,2),'s',flush=True)
    def run(self):
        for k in sorted(self.ant):self.isolate_port(k)
        print('port edits',len(self.edits),flush=True)
        for j,(s,record)in enumerate(self.bad.items()):
            inst,pin=s.split('/')
            try:err=self.resize(inst,pin,record['cap'],2)
            except ValueError as exc:err=str(exc)
            if err:self.fail[s]=err
            if (j+1)%100==0:print('checked',j+1,'blocked',len(self.fail),flush=True)
        for s in list(self.fail):
            if '/' not in s:continue
            inst,pin=s.split('/')
            if self.booster(inst,pin,self.bad[s]['cap']):
                del self.fail[s];continue
            if self.splice(inst,pin,self.bad[s]['cap']):
                del self.fail[s];continue
            err=self.resize(inst,pin,self.bad[s]['cap'],5)
            if not err:del self.fail[s]
        if self.src.name.startswith('result-pos'):return
        for s in list(self.fail):
            if '/' not in s:continue
            if self.alternate(*s.split('/'),self.bad[s]['cap']):del self.fail[s]

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('core',choices=CORES)
    parser.add_argument('--work',type=Path,required=True)
    parser.add_argument('--tag',default='r1')
    parser.add_argument('--prior')
    parser.add_argument('--pending')
    parser.add_argument('--finish')
    parser.add_argument('--feedback')
    args=parser.parse_args()
    start=time.perf_counter()
    root=args.work.resolve()/args.core
    root.mkdir(exist_ok=True,parents=True)
    src=source(args.core,1)/'native45'
    shutil.copyfile(src/'input/top.v',root/'gold.v')
    if args.finish:
        from eco_tree45 import tree
        entry=root/args.finish
        seed=js(entry/'edits.json')
        require(sha(root/'r4/final.def')==seed['source'],'mismatched parent')
        initial=src/'retry10/pin_power/result/pinpoint.rpt'
        job=Eco(args.core,entry,report=initial)
        residual={s:v for s,v in job.bad.items()if s in seed['failed']}
        if args.feedback:
            path=root/args.feedback/'audit/result/pinpoint.rpt'
            for key,v in limits(path).items():
                if key not in job.bad:residual[key]=v
        for s,v in residual.items():
            inst,pin=s.split('/')
            job.board.targets={}
            if s not in seed['failed'] and not job.resize(inst,pin,v['cap'],2):continue
            if job.branch_buffer(inst,pin,v['cap']):continue
            if job.booster(inst,pin,v['cap']):continue
            job.fail[s]='branch isolation failed'
        job.normalize()
        job.write(root/args.tag,time.perf_counter()-start)
        return
    job=Eco(args.core,root/args.prior if args.prior else None,root/args.pending if args.pending else None)
    print(args.core,'loaded',time.perf_counter()-start,flush=True)
    if args.pending:
        for s,v in job.bad.items():
            inst,pin=s.split('/')
            job.taps(inst,pin)
            if not job.resize(inst,pin,v['cap'],4):continue
            if job.booster(inst,pin,v['cap']):continue
            if not job.alternate(inst,pin,v['cap']):job.fail[s]='no branch'
    else:
        job.run()
        if args.prior:job.normalize()
    job.write(root/args.tag,time.perf_counter()-start)
if __name__=='__main__':main()
