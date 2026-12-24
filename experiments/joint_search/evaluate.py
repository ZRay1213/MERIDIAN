"""Replay the routed gates and combine OpenRCX/OpenSTA and functional evidence."""
from physical import *
def power(f):
    line=next(x for x in f.read_text().splitlines() if x.startswith('Total '))
    return [round(1e3*float(x),9) for x in line.split()[1:5]]
def replay(d,v,case,L,Y):
    cmd=['vvp','gate.vvp',f'+VECTORS={v}/{case}.txt']
    if case!='regression':cmd += [f'+START={L+1}',f'+VCD={case}.vcd']
    execute(d,case+'.log',cmd)
    text=(d/(case+'.log')).read_text()
    spec=read(v/'vectors.json')[case]
    if f"PASS ticks={spec['ticks']} valid={spec['valid']} " not in text:raise ValueError(case+' gate coverage')
    if case!='regression':
        frames=8 if case=='train' else 16
        if f'after_warmup={frames*Y}\n' not in text:raise ValueError('wrong number of commits')
        path=d/(case+'.vcd')
        data=path.read_text()
        ticks=list(map(int,re.findall(r'^#(\d+)$',data,re.M)))
        if ticks[-1]-ticks[0]!=L*frames*5000 or len(ticks)!=L*frames*2+1:raise ValueError('wrong VCD measurement window')
        path.write_text(re.sub(r'^#(\d+)$',lambda m:'#'+str(int(m[1])-ticks[0]),data,flags=re.M))
def gate(q,d):
    if (d/'gate.vvp').exists():(d/'gate.vvp').unlink()
    execute(d,'gate_build.log',['iverilog','-g2012','-s','tb','-o','gate.vvp',V/'tb.sv','final.v',V/'cells.v'])
    f=frame(q,d.name=='early')
    l,y=len(f),sum(x[3] for x in f)
    v=vec_dir(d,d.name)
    for series in ['regression','train','test']:replay(d,v,series,l,y)
    return l,y
def statimeline(d,p,freq):
    hdr='read_liberty $::env(PLATFORM)/cells.lib\nread_db final.odb\n'
    body='set_propagated_clock [all_clocks]\nread_spef final.spef\nreport_worst_slack -max -digits 8\nreport_worst_slack -min -digits 8\n'
    sdc=(d/'clock.sdc').read_text()
    script=hdr+sdc.replace('period 5.000',f'period {1000/freq:.10f}')+body
    log=f'check_{freq}.log'
    (d/f'check_{freq}.tcl').write_text(script)
    execute(d,log,['openroad','-no_init','-threads','1','-exit',f'check_{freq}.tcl'],env={**os.environ,'PLATFORM':str(p)})
    vals=list(map(float,re.findall(r'worst slack m\w+ ([-.0-9]+)',(d/log).read_text())))
    if len(vals)!=2:raise ValueError(log)
    return vals
def measure(q,d,p):
    L,Y=gate(q,d)
    flow=(BASE/'post.tcl').read_text().replace('measured.vcd','train.vcd')
    (d/'post.tcl').write_text(flow)
    post2=flow.split('report_parasitic_annotation')[0]+'''read_vcd -scope tb/dut test.vcd
report_activity_annotation > test_activity.rpt
report_power -digits 8 > test_power.rpt
'''
    (d/'test.tcl').write_text(post2)
    for cmd in ('post','test'):
        execute(d,cmd+'_sta.log',['openroad','-no_init','-threads','1','-exit',cmd+'.tcl'],env={**os.environ,'PLATFORM':str(p)})
    def t(f):return (d/f).read_text()
    def get(expr,s):return re.search(expr,s,re.M)[1]
    sta=t('post_sta.log');route_log=t('route.log')
    slack,hold=[float(get('worst slack '+k+' ([-.0-9]+)',sta)) for k in ('max','min')]
    fmax=1000/(5-slack);f=math.floor(fmax)
    sweep={k:statimeline(d,p,k) for k in (f,f+1)}
    if sweep[f][0]<0 or sweep[f+1][0]>=0:raise ValueError('bad frequency bracket')
    save(d/'frequency.json',sweep)
    area=round(float(get('LOGIC_AREA (.*)',route_log)),3)
    celluse=read(d/'usage.rpt')['cell_usage_info']
    if abs(sum(x['area']*x['count'] for x in celluse)-area)>.002:raise ValueError('cell area mismatch')
    dff=sum(c['count'] for c in celluse if 'DFF' in c['name'])
    wire=int(re.findall(r'Total wire length = (\d+) um',route_log)[-1])
    vias=int(re.findall(r'Total number of vias = (\d+)',route_log)[-1])
    start=get('Startpoint: (\\S+)',t('max.rpt'))
    end=get('Endpoint: (\\S+)',t('max.rpt'))
    cp=t('max.rpt').split('data arrival time')[0]
    gates=re.findall(r'/Z[N]? \((\w+)\)',cp)
    fanout=max([0]+[int(s) for s in re.findall(r'^\s*(\d+)\s+\d+\.\d+\s+\d+\.\d+',cp,re.M)])
    pa=power(d/'power.rpt');pt=power(d/'test_power.rpt')
    def checkactivity(f):return bool(re.search(r'unannotated\s+0\b',t(f)))
    checks=dict(setup=slack>=0,hold=hold>=0,sta_complete='POST_OK' in sta,activity=all(checkactivity(k) for k in ('activity.rpt','test_activity.rpt')),
        parasitics='Found 0 partially unannotated drivers' in t('annotation.rpt'),electrical=not t('limits.rpt').strip(),
        drt=not t('route.drc').strip() and re.findall(r'Number of violations = (\d+)',route_log)[-1]=='0',
        pg=all('All shapes on net '+k+' are connected' in route_log for k in ('VDD','VSS')),
        antenna='Found 0 net violations.' in route_log and 'Found 0 pin violations.' in route_log,
        setup_constraints=not t('check_setup.rpt').strip())
    io=re.search(r'\nPINS .*?END PINS',t('final.def'),re.S)[0]
    m=dict(name=d.name,cycles=L,outputs=Y,area=area,power=pa[3],test_power=pt[3],energy=round(pa[3]*5*L/Y,7),test_energy=round(pt[3]*5*L/Y,7),
        period=round(5-slack,6),setup=slack,hold=hold,max_mhz=f,fail_mhz=f+1,wire=wire,vias=vias,dff=dff,start=start,end=end,
        max_fanout=fanout,logic_depth=len(gates),mux_cells=sum('MUX' in x for x in gates),switching_frac=round(pa[1]/pa[3],4),
        clk_frac=round(float(t('power.rpt').split('Clock ')[1].split()[3])*1000/pa[3],4),train_power_parts=pa[:3],
        side=read(d.parent/'geometry.json')['SIDE'],gate_valid=read(vec_dir(d,d.name)/'vectors.json')['regression']['valid'],
        pin_sha=hashlib.sha256(io.encode()).hexdigest(),route_sha=sha(d/'route.tcl'),sdc_sha=sha(d/'clock.sdc'),
        rtl_sha=sha(d/'dut.sv'),net_sha=sha(d/'final.v'),spef_sha=sha(d/'final.spef'),checks=checks,feasible=all(checks.values()))
    save(d/'metrics.json',m)
    return m
