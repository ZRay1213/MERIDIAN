"""Back-annotate routed OpenSTA delays for the frozen 55-commit regression.
Icarus specify paths use SDF IOPATH, per-sink wire delays use explicit assigns.
Timing-check records are counted, not simulated. Setup and hold remain STA checks.
"""
from compare45 import ROOT, CORES, js, sha, save, require
from collections import Counter,defaultdict
from pathlib import Path
import re, argparse, shutil, subprocess as sp

def bench(d,probe,delay):
    tb=(d/'gate.sv').read_text()
    require(tb.count('@(negedge clk);')==2 and tb.count('always #5 ')==1,'stimulus shape')
    # The first load after a commit is driven 800 ps after the commit edge.
    tb=tb.replace('@(negedge clk);','if(i!=0 || j==0) @(posedge clk); #800000;',1)
    tb=tb.replace('@(negedge clk);','@(posedge clk); #800000;')
    tb=tb.replace('always #5 ','always #2500000 ')
    return '\x60timescale 1fs/1fs\n'+tb.replace('initial begin',f"""
 initial begin
    @(posedge dut.{probe});
    $display("ROOT_FS %0d",$time-2500000);
    if ($time != {2500000+delay}) $fatal(1,"clock path delay mismatch");
 end
 initial begin
    $sdf_annotate("cell.sdf",dut);""",1)

def scalarize(v):
    header=re.search(r'wire\s+\[(\d+):0\]\s+n\s*;',v)
    if not header:return v
    require('meridian_bit_' not in v and not re.search(r'\bn\b(?!\s*\[\d+\])',v.replace(header[0],'')),'non-scalar net')
    decl='\n'.join(f'wire meridian_bit_{i};' for i in range(int(header[1])+1))
    flat=re.sub(r'\bn\s*\[(\d+)\]',r'meridian_bit_\1',v.replace(header[0],decl))
    require(re.sub(r'meridian_bit_(\d+)',r'n[\1]',flat.replace(decl,header[0]))==v.replace('n [','n['),'flatten check')
    return flat

def annotate_wires(v,wire,cells):
    # The destination pins of a flat OpenSTA design are unique. Check each
    # source net too, including port aliases, before introducing the delays.
    instances={}
    def scan(m):
        typ,key,raw=m.groups()
        require(key not in instances,key)
        instances[key]=(typ,dict(re.findall(r'\.(\w+)\s*\(\s*([^\s()]*)\s*\)',raw)))
    pattern=r'(?m)^ +(\w+_X\d+)\s+(\S+)\s*\(([^;]*)\);'
    v=re.sub(r'(?m)^\s*FILLCELL_\w+\s+\S+\s*\(\s*\);','',v)
    for m in re.finditer(pattern,v):scan(m)
    aliases=dict(re.findall(r'assign\s+(\S+)\s*=\s*(\S+);',v))
    def net(pin):
        if '/' not in pin:return aliases.get(pin,pin)
        key,port=pin.split('/')
        x=instances[key][1][port]
        return aliases.get(x,x)
    require(len(instances)>30000 and all(instances[k][0]==typ for k,typ in cells.items()),'cell match')
    for target,(src,rise,fall) in wire.items():
        require(net(src)==net(target),f'wrong driver {src} {target}')
    other=Counter(typ for k,(typ,_) in instances.items() if k not in cells)
    decl=[];used=set()
    def delay(pin):
        used.add(pin)
        src,r,f=wire[pin]
        return f'#({r},{f}) ' if r or f else ''
    direct={pin:f'md_pad_{i}' for i,pin in enumerate(sorted(wire)) if '/' not in pin and pin not in aliases}
    for pin,driver in direct.items():
        decl.append(f'wire {driver}; assign {delay(pin)}{pin} = {driver};')
    def annotate(m):
        typ,key,raw=m.groups()
        def insert(p):
            port,value=p.groups()
            pin=key+'/'+port
            value=direct.get(value,value)
            if pin not in wire:return f'.{port}({value})'
            prefix=delay(pin)
            if not prefix:return f'.{port}({value})'
            new='md_wire_'+str(len(decl))
            decl.append(f'wire {new}; assign {prefix}{new} = {value};')
            return f'.{port}({new})'
        return ' '+typ+' '+key+' ('+re.sub(r'\.(\w+)\s*\(\s*([^\s()]*)\s*\)',insert,raw)+');'
    def primary(m):
        y,x=m.groups()
        return f'assign {delay(y)}{y} = {x};' if y in wire else m[0]
    v=re.sub(pattern,annotate,re.sub(r'assign\s+(\S+)\s*=\s*(\S+);',primary,v))
    require(used==wire.keys(),f'missing IC {list(wire.keys()-used)[:5]}')
    return v[:re.search(pattern,v).start()]+'\n'.join(decl)+'\n'+v[re.search(pattern,v).start():],other,instances

def elaborate(d,sdf,out,lib):
    s=sdf.read_text()
    require('(TIMESCALE 1ns)' in s and '(DIVIDER /)' in s and '(INCREMENT' not in s,'unsupported SDF')
    def delay(token):
        return round(float(token.split(':')[-1])*1000000)
    pattern=r'(\S+) (\S+) \(([.\d:-]+)\) \(([.\d:-]+)\)\)'
    wire={}
    for a,b,u,v in re.findall(r'\(INTERCONNECT '+pattern,s):
        require(b not in wire and min(delay(u),delay(v))>=0,'IC pin '+b)
        wire[b]=(a,delay(u),delay(v))
    require(len(wire)==s.count('(INTERCONNECT ')>70000,'wire record missing')
    annot=['(DELAYFILE (SDFVERSION "3.0") (DESIGN "meridian_soc") (DIVIDER /) (TIMESCALE 1fs)']
    paths=defaultdict(set);cells={}; num=arcs=clipped=0
    for z in s.split('(CELL\n')[2:]:
        typ,key=re.search(r'\(CELLTYPE "(\w+)"\)\s+\(INSTANCE (\w+)\)',z).groups()
        require(key not in cells,'duplicate '+key)
        pairs=defaultdict(lambda:(0,0))
        for a,b,x,y in re.findall(r'\(IOPATH (\S+) (\S+) \(([.\d:-]*)\)(?: \(([.\d:-]+)\))?\)',z):
            num+=1
            old=pairs[a,b]
            require((x and y) or (a in ('RN','SN') and (x or y)),'missing transition')
            # An asynchronous clear or set can only drive one output transition.
            u,v=delay(x or '0'),delay(y or '0')
            clipped+=int(u<0)+int(v<0)
            pairs[a,b]=max(u,old[0]),max(v,old[1])
        if not pairs:continue
        cells[key]=typ
        arcs+=len(pairs)
        paths[typ].update(pairs)
        annot.append(f'(CELL (CELLTYPE "{typ}") (INSTANCE {key}) (DELAY (ABSOLUTE')
        for (a,b),(u,v) in pairs.items():
            annot.append(f'(IOPATH {a} {b} ({u}:{u}:{u}) ({v}:{v}:{v}))')
            if wire.get(key+'/'+a,('',))[0]=='clk' and 'BUF' in typ:
                probe=key+'.'+b
                clock=wire[key+'/'+a][1]+u
        annot.append(')))')
    annot.append(')')
    require(num==s.count('(IOPATH ')>70000,'unparsed paths')
    (out/'cell.sdf').write_bytes(('\n'.join(annot)+'\n').encode())
    stamp='\x60timescale 1fs/1fs\n'
    def specify(m):
        head,kind=m.groups()
        if kind not in paths:return m[0]
        arcs='\n'.join(f'({a} => {b}) = (0,0);' for a,b in sorted(paths.pop(kind)))
        return head+'specify\n'+arcs+'\nendspecify\nendmodule'
    models=re.sub(r'(module (\w+)\(.*?)(?:endmodule)',specify,lib.read_text(),flags=re.S)
    require(not paths,'missing models')
    (out/'cells.v').write_bytes((stamp+models).encode())
    v,other,instances=annotate_wires((d/'final.v').read_text(),wire,cells)
    require(all(k.startswith(('LOGIC0','LOGIC1')) for k in other),str(other))
    (out/'routed.v').write_bytes((stamp+scalarize(v)).encode())
    (out/'tb.sv').write_bytes(bench(d,probe,clock).encode())
    return dict(instances=len(instances),annotated=len(cells),constants=other,wire_records=len(wire),
                iopath_records=num,pin_pairs=arcs,clamped_negative_delays=clipped,precision_fs=1,
                clock_probe=probe,clock_probe_fs=clock,timingcheck_blocks=s.count('(TIMINGCHECK'),
                policy='max rise/fall per pin pair across COND, negative clamped to 0')

def run(r,grid,out):
    out.mkdir(parents=True,exist_ok=True)
    ck=js(r/'native45/checks.json')
    d=r/'native45'/ck['directory']
    src=r/'flow/results/Abin'
    sdf=grid/'result/routed.sdf'
    g=js(grid/'source.json')
    require(sha(d/'final.v')==g['netlist']==ck['exported_sha256']['final.v'] and
            sha(d/'final.spef')==g['inputs']['final.spef'] and sha(d/'images.hex')==sha(src/'images.hex')
            and g['period_ns']==5,'unexpected design')
    shutil.copyfile(src/'images.hex',out/'images.hex')
    lib=out/'models.v'
    shutil.copyfile(r/'native45/input/cells.lib',out/'cells.lib')
    sp.run(['yosys','-q','-p','read_liberty -ignore_miss_func -ignore_miss_dir cells.lib; write_verilog -noattr models.v'],cwd=out,check=True)
    summary=elaborate(d,sdf,out,lib)
    save(out/'annotation.json',summary)
    print(r.name,summary,flush=True)
    commands=[['iverilog','-g2012','-Tmax','-gspecify','-s','tb','-o','run.vvp','cells.v','routed.v','tb.sv'],
              ['vvp','run.vvp']]
    for log,cmd in zip(['build.log','sim.log'],commands):
        with (out/log).open('wb') as f:
            rc=sp.run(cmd,cwd=out,stdout=f,stderr=sp.STDOUT).returncode
        msg=(out/log).read_text(errors='replace')
        print(r.name,log,rc,len(msg),msg[:220],msg[-155:],flush=True)
        require(rc==0 and not re.search('warning|error|fatal|unable to match',msg,re.I),log)
    got=[(int(i),int(t),int(v,16)) for i,t,v in re.findall(r'COMMIT (\d+) (\d+) (\S+)',msg)]
    gold=[(i,x['cycles'],x['gold']&0xffffffff) for i,x in enumerate(js(src/'batch.json'))]
    require(got==gold and len(got)==55 and msg.count('COMMIT')==55 and
            re.findall(r'ROOT_FS (\d+)',msg)==[str(summary['clock_probe_fs'])],'timed commit or path mismatch')
    save(out/'result.json',dict(**summary,netlist=g['netlist'],spef=g['inputs']['final.spef'],sdf=sha(sdf),
         stimulus=sha(out/'images.hex'),transcript=sha(out/'sim.log'),commits=len(got),cycles=sum(t for i,t,v in got),
         commands=commands,period_ns=5,input_delay_ps=800,clock_probe_measured_fs=summary['clock_probe_fs'],
         timing_checks_simulated=False,matched=True))

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('core',choices=CORES)
    p.add_argument('--experiment',default='ibex_compare')
    p.add_argument('--work',type=Path,required=True,help='per-core workspace with grid/result/routed.sdf')
    a=p.parse_args()
    run(ROOT/'results'/a.experiment/a.core,a.work.resolve()/'grid',a.work.resolve()/'gls')
