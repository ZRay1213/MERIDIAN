"""A proposal combines an arithmetic graph, schedule, placement density and routing capacity."""
import json,random,statistics
from pathlib import Path
P=json.loads(Path(__file__).with_name('protocol.json').read_text())
def domain(op):return P['mm_domain' if op=='matmul' else 'fir_domain']+[list(range(4))]*2
def valid(op,g):return len(g)==6 and all(v in d for v,d in zip(g,domain(op)))
def cost(m,b,test=False):
    if not m.get('feasible'):return None
    key='test_energy' if test else 'energy'
    return (m['area']/b['area']*m[key]/b[key]*m['period']/b['period'])**(1/3)
def choose(history):
    ok=[h for h in history if h['metrics'].get('feasible')]
    return min(ok,key=lambda h:cost(h['metrics'],history[0]['metrics'])) if ok else history[0]
def filtered(m):
    return {k:v for k,v in m.items() if k in 'feasible area energy period start max_fanout logic_depth mux_cells wire switching_frac clk_frac wire_excess checks'.split()}
def plan(op,arm,history):
    step=len(history);seen=[h['genes']for h in history[1:]]
    if arm.startswith('rand'):
        rng=random.Random(int(arm[4:])*1009+step)
        while True:
            g=[rng.choice(d) for d in domain(op)]
            if g not in seen:return g,'uniform without replacement'
    assert arm=='guided'
    top=choose(history);m=top['metrics'];b=history[0]['metrics'];last=history[-1]['metrics']
    late=m['start'].startswith('pixel')
    deep=m['logic_depth']>=24
    toggle=m['switching_frac']>.33
    spread=m['max_fanout']>=24
    # Score the most expensive relative dimension and check for physical failure.
    ratios={k:m[k]/b[k] for k in ['area','energy','period']}
    pressure=max(ratios,key=ratios.get)
    if m==b:pressure='period' if late or deep else ('energy' if toggle else 'area')
    if not last['feasible']:pressure='repair'
    if step>=3 and history[-1]['name']!=top['name'] and last.get('feasible'):
        pressure=max(ratios,key=lambda k:last[k]/b[k])
    reason=[f"{top['name']} pressure={pressure} start={m['start']} depth={m['logic_depth']} fanout={m['max_fanout']} switching={m['switching_frac']:.3f}"]
    # Choose actual OpenROAD knobs from measured wire detours and critical fanout.
    detour=m['wire_excess']
    density=(3 if m['wire']/m['area']>=5.1 else 2)
    reserve=3 if detour>.18 else 1
    if step>1:
        prev=top['genes'][4:] if top['genes'] else [2,2]
        if pressure=='repair' or detour>.235:density,reserve=0,3
        elif pressure=='period':density,reserve=(1 if spread else 3),(2 if detour>.16 else 0)
        elif pressure=='energy':density,reserve=3,1
        else:density,reserve=prev
        if [density,reserve]==history[-1]['genes'][4:]:density=(density+step)%4
    reason.append(f"detour={detour:.4f} density_index={density} reserve_index={reserve}")
    if op=='fir':
        # Recode high-switching trees; exploit overlap of shifted sample pairs.
        winner=top['genes'] or [255,255,176,0]
        if step==1:g=[255,255,255 if late else 96,0]
        elif step==2:
            g=[255,0 if late or pressure=='period' else 168,255 if late or deep else 0,131]
        elif step==3:
            g=[255 if toggle or pressure!='area' else 192,255 if pressure!='repair' else 80,0 if winner[2]>=176 else 255,47]
        else:
            g=list(winner[:4])
            if pressure=='period':g[2]=255 if late else 96
            elif pressure=='energy':g[0]=255;g[1]=255
            else:g[1]=168 if pressure!='repair' else 0
            g[3]=223 if winner[3]!=223 else 47
        reason.append('signed digit expansion, pair extraction and arrival-aware tree')
    else:
        # Rotating just one operand removes read muxes. Move the register cut when needed.
        winner=top['genes'] or [1,3,0,0]
        if step==1:g=[1 if spread or m['mux_cells'] else 2,3 if deep or spread else 1,1,0]
        elif step==2:g=[2 if history[-1]['genes'][0]==1 else 1,1 if pressure=='period' else 0,2,1]
        elif step==3:g=[3 if pressure=='period' or spread else 0,3 if winner[1]!=3 else 2,3,2]
        else:
            g=list(winner[:4]);g[2]=4;g[3]=3
            if pressure=='period':g[1]=3 if winner[1]!=3 else 1
            elif pressure=='energy':g[0]=0;g[1]=2 if spread else 3
            else:g[0]=2 if winner[0]!=2 else 1;g[1]=0
        reason.append('operand motion, register cut and product reassociation')
    g += [density,reserve]
    if g in seen:
        g[5]=(g[5]+1)%4
        while g in seen:g[4]=(g[4]+1)%4
    assert valid(op,g)
    return g,' | '.join(reason)
