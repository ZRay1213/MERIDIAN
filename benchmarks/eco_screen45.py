"""Fast local spacing screen on changed wires. The full layout deck is mandatory afterwards."""
from openroad_local45 import *
from eco_tree45 import graph

def screen(core,p):
    root=source(core,1)/'native45'
    old=(root/js(root/'checks.json')['directory']/'final.def').read_text().split('\nNETS ')[1].split('END NETS')[0]
    ref={s.split()[1]:s for s in old.split(';')[1:]if s.strip()}
    e=Eco(core,p,report=root/'retry10/pin_power/result/pinpoint.rpt')
    defects=defaultdict(list)
    for k,rs in e.routes.items():
        if not rs or k in ref and rs==re.split(r'\s+(?:\+ ROUTED|NEW) ',ref[k].strip())[1:]:continue
        edges=graph(rs)
        for line in rs:
            for z,a,b,c,d in pieces(line):
                if z not in (13,15):continue
                if e.board.ok(k,z,a,b,c,d):continue
                for i in range(a//1520,c//1520+1):
                    for j in range(b//1400,d//1400+1):
                        for x,y,u,v,n in e.board.rows.get((z,i,j),()):
                            if n==k:continue
                            if n=='pg':
                                # The routing search reserves extra margin. Exact max
                                # size on M2/M3 of the three-cut PDN array is 920x280.
                                x+=130;u-=130;y+=105;v-=105
                            gap=(max(x-c,a-u,0)**2+max(y-d,b-v,0)**2)**.5
                            if gap<140:
                                key=str((k,n))
                                issue=[z,line,[x,y,u,v],round(gap)]
                                if issue not in defects[key]:defects[key].append(issue)
    save(p/'local-spacing.json',defects)
    print(core,len(defects),'pairs',list(defects.items())[:3])
    return defects

def tune_vias(e):
    """Change only the enclosure orientation at colliding signal vias."""
    board=e.board
    board.pending.clear();board.clear.cache_clear()
    for k,lines in e.routes.items():
        for i,ln in enumerate(lines):
            if 'via3_' not in ln:continue
            original=ln.split()[-1]
            candidate=ln.replace(original,'via3_1' if original=='via3_2' else 'via3_2')
            def clear(line):
                for z,a,b,c,d in pieces(line):
                    for u in range(a//1520,c//1520+1):
                        for v in range(b//1400,d//1400+1):
                            for x,y,X,Y,n in board.rows.get((z,u,v),()):
                                if n==k:continue
                                if n=='pg':x+=130;X-=130;y+=105;Y-=105
                                if max(x-c,a-X,0)**2+max(y-d,b-Y,0)**2<140**2:return False
                return True
            if clear(ln) or not clear(candidate):continue
            lines[i]=candidate
            board.put(k,pieces(candidate))
            e.edits.append(dict(net=k,via_before=ln,via_after=candidate))
    for k,lines in e.routes.items():
        for i,ln in enumerate(lines[:]):
            if not ln.endswith(' via2_5') or clear(ln):continue
            _,x,y,*_=route.match(ln).groups()
            x,y=int(x),int(y)
            for delta in (20,-20,40,-40):
                # Retain the center of the lower pin and slide the upper
                # via along its own wire. A short M2 jog joins the two.
                edge=next((s for s in lines if s.startswith('metal3 ') and
                    (s.startswith(f'metal3 ( {x} {y} ) ( ') and delta>0 or
                     s.endswith(f' ) ( {x} * )') and f' {y} )' in s and delta<0)),None)
                if not edge or ' * )' not in edge:continue
                moved=ln.replace(f'( {x} ',f'( {x+delta} ')
                join=wire((x,y,13),(x+delta,y,13))
                if not clear(moved) or not clear(join):continue
                lines[i]=moved
                lines[lines.index(edge)]=edge.replace(f'( {x} ',f'( {x+delta} ')
                lines.append(join)
                board.put(k,pieces(moved)+pieces(join))
                e.edits.append(dict(net=k,via_before=ln,via_after=moved))
                break
if __name__=='__main__':
    screen(sys.argv[1],Path(sys.argv[2]))
