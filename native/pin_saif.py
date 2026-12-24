"""Expand per-net sampled activity into exact top port and instance pin names."""
from pathlib import Path as P
import json,re,sys,hashlib,shutil
def pin_trace(k):
    base=P('round2')/k
    src=base/'olresume/result'
    lane=base/'pin_power'
    expand_trace(src,lane,k=='full')
def map_pins(src,lane):
    work=lane/'input'
    work.mkdir(parents=True)
    s=(src/'post.saif').read_text()
    header,body=s.split('(INSTANCE dut\n(NET\n')
    assert body.endswith(')))\n') or body.endswith(')))')
    defs={}
    for row in body.splitlines():
        if row==')))':continue
        key,stat=row[1:].split(' ',1)
        n=key.replace('\\','')
        assert n not in defs
        defs[n]=stat
    netlist=(src/'final.v').read_text()
    if 'input wire clk' in netlist.split(';')[0]:
        header_ports=netlist.split('(',1)[1].split(');',1)[0]
        netlist='\n'.join(p.strip().replace(' wire ',' ')+';' for p in header_ports.split(','))+'\n'+netlist.split(');',1)[1]
    ports=[]
    for d,msb,name in re.findall(r'(?m)^\s*(input|output)\s+(?:\[(\d+):0\]\s+)?(\w+);',netlist):
        ports.extend([name+'['+str(i)+']'for i in range(int(msb)+1)]if msb else[name])
    assert len(ports)==len(set(ports))==76
    trace=[header.rstrip(),'(INSTANCE dut','(NET']
    for n in ports:
        escaped=n.replace('[',r'\[').replace(']',r'\]')
        trace.append('('+escaped+' '+defs[n])
    trace.append(')')
    used=set(ports);count=0;inst=set()
    for lib,name,body in re.findall(r'(?m)^\s*(\w+)\s+(\S+)\s*\(([^;]*)\)\s*;',netlist):
        if lib=='module' or lib.startswith('FILLCELL_'):continue
        assert name not in inst and re.fullmatch(r'\w+',name),name
        inst.add(name)
        trace.append('(INSTANCE '+name+'\n(NET')
        pins=re.findall(r'\.(\w+)\(([^)]+)\)',body)
        assert pins and len(pins)==body.count('.')
        for pin,net in pins:
            assert net in defs,net
            used.add(net);count+=1
            trace.append('('+pin+' '+defs[net])
        trace.append('))')
    trace.append('))')
    assert used==set(defs)
    (work/'post.saif').write_bytes(('\n'.join(trace)+'\n').encode())
    data=dict(ports=len(ports),cell_pins=count,cells=len(inst),nets=len(used))
    (lane/'mapped.json').write_bytes(json.dumps(data,indent=2).encode());print(data,flush=True)
    return data
def expand_trace(src,lane,precise=True):
    map_pins(src,lane)
    work=lane/'input'
    for n in ('final.spef','final.odb'):shutil.copyfile(src/n,work/n)
    for n in ('cells.lib','clock.sdc'):shutil.copyfile(src.parent/'input'/n,work/n)
    t=P('audit.tcl').read_text()
    if precise:
        t=t.replace('puts "REPLAY_OK"','report_check_types -max_slew -max_capacitance -max_fanout -violators -digits 6 > pinpoint.rpt\nputs "REPLAY_OK"')
    (work/'run.tcl').write_bytes(t.encode())
    def digest(f):return hashlib.sha256(f.read_bytes()).hexdigest()
    (lane/'input.json').write_bytes(json.dumps({**{f.name:digest(f)for f in work.iterdir()},'net_saif':digest(src/'post.saif'),'netlist':digest(src/'final.v')},indent=2).encode())
def verify(k):
    base=P('round2')/k
    src=base/'olresume/result'
    lane=base/'pin_power'
    meta=json.loads((lane/'mapped.json').read_bytes())
    a=json.loads((src/'activity.json').read_bytes())
    m=json.loads((src/'metrics.json').read_bytes())
    r=lane/'result'
    log=(r/'run.log').read_text()
    assert 'REPLAY_OK'in log and '[ERROR' not in log
    act=(r/'activity.rpt').read_text()
    def read_power(root):
        return 1000*float(re.search(r'(?m)^Total\s+\S+\s+\S+\s+\S+\s+(\S+)',(root/'workload.rpt').read_text())[1])
    n=int(re.search(r'(?m)^saif\s+(\d+)',act)[1])
    miss=int(re.search(r'(?m)^unannotated\s+(\d+)',act)[1]) if 'unannotated'in act else 0
    unconnected={line.strip() for line in act.split('Unannotated pins:')[-1].splitlines() if line.strip()}
    assert len(unconnected)==miss
    ver=(src/'final.v').read_text()
    unused=set()
    for lib,inst,body in re.findall(r'(?m)^\s*(\w+)\s+(\S+)\s*\(([^;]*)\)\s*;',ver):
        if lib.startswith(('INV_', 'BUF_', 'CLKBUF_', 'DFF')):
            for pin in (['QN','Q']if lib.startswith('DFF') else ['ZN']if lib.startswith('INV_')else['Z']):
                if '.'+pin+'(' not in body:unused.add(inst+'/'+pin)
    assert unconnected==unused,(len(unconnected),len(unused),sorted(unused-unconnected)[:2])
    post=read_power(r)
    times=[float(re.search('worst slack '+v+r' (\S+)',log)[1])for v in ('max','min')]
    previous=src.parent/'fresh/result'
    data=dict(**meta,mapped=n,unannotated=miss,original_mapped=int(re.search(r'(?m)^saif\s+(\d+)',(previous/'activity.rpt').read_text())[1]),
              original_mW=read_power(previous),pin_mW=post,cycles=a['cycles'],pin_nJ=post*5*a['cycles']/1000,slack_ns=times)
    print(data)
    assert meta['nets']==a['nets'] and n==meta['ports']+meta['cell_pins'] and miss==m['annotation']['absent_output']
    assert [m['setup_ns'],m['hold_ns']]==times
    (r/'pin_power.json').write_bytes(json.dumps(data,indent=2).encode())
if __name__=='__main__':
    from vm import run
    k=sys.argv[1];d=P('round2')/k/'pin_power'
    if not d.exists():pin_trace(k)
    if not (d/'result').exists():run(d)
    verify(k)
