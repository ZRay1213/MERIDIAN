"""Build an unplaced Agentic-EDA v5 case from a matched Meridian archive.

Only the die, rows, track grid and primary pin positions come from the DEF.
Reconstruct signal connectivity exclusively from pre-layout structural Verilog.
"""
import os,sys,shutil,re,json,subprocess as sp,time,argparse,types
from pathlib import Path
from collections import defaultdict
from compare45 import ROOT,CORES,require,js,sha,save

def source(core,banks):
    return ROOT/'results'/('ibex_compare' if banks==1 else 'ibex_repair')/core

def netlist(r,banks):
    top=r/'native45/input/top.v'
    s=top.read_text()
    if banks==4:
        # The ongoing combined repair adds 42 input isolators. Remove exactly
        # these for the RAM ablation. All clock and IO constraints stay fixed.
        s,n=re.subn(r'(?m)^(?:CLKBUF_X3|BUF_X4) portbuf\d+ \(\.A\(([^)]+)\), \.Z\(([^)]+)\)\);',r'assign \2 = \1;',s)
        require(n==42 and 'portbuf' not in s,'unexpected isolation cells')
    return s

def prepare(core,banks,data):
    r=source(core,banks)
    orig=source(core,1)
    root=orig/'native45'
    ck=js(root/'checks.json')
    floor=root/ck['directory']/'final.def'
    require(sha(floor)==ck['exported_sha256']['final.def'],'floorplan changed')
    require(sha(r/'flow/results/Abin/images.hex')==sha(orig/'flow/results/Abin/images.hex'),'image mismatch')
    s=floor.read_text()
    raw=netlist(r,banks)
    data.mkdir(parents=True,exist_ok=True)
    for dst,name in [('lib/cells.lib','cells.lib'),('lef/tech.lef','tech.lef'),('lef/macro.lef','macro.mod.lef'),
                     ('pdn.tcl','pdn.tcl'),('setRC.tcl','rc.tcl'),('rcx_patterns.rules','rcx_patterns.rules')]:
        a=root/'input'/name
        require(sha(a)==sha(r/'native45/input'/name),name)
        (data/dst).parent.mkdir(exist_ok=True)
        shutil.copyfile(a,data/dst)
    (data/'tapcell.tcl').write_text('# No explicit tap spacing constraint in the reference flow.\n')
    header=s[:s.index('ROW ')]
    rows=re.findall(r'(?m)^ROW .*?;',s)
    tracks=re.findall(r'(?m)^TRACKS .*?;',s)
    x,y,m,sw=map(int,re.search(r'\S+ (\d+) (\d+) \w+ DO (\d+) BY 1 STEP (\d+) 0',rows[0]).groups())
    h=int(rows[1].split()[4])-y
    u=int(re.search(r'UNITS DISTANCE MICRONS (\d+)',header)[1])
    die=[int(i)/u for i in re.findall(r'\d+',header.split('DIEAREA')[1])]
    require(len(die)==4 and sw>0 and h>0 and len(tracks)==20,'floor grid')
    ports={}
    for l in s.split('\nPINS ',1)[1].split('END PINS')[0].split(';')[1:]:
        if not l.strip() or ' + SPECIAL' in l:continue
        pin=l.split()[1]
        entry=re.sub(r'\+ NET \S+',f'+ NET {pin}',l.strip()).replace('+ PLACED','+ FIXED')
        ports[pin]=entry+' ;'
    dirs={k:re.search(r'DIRECTION (\w+)',z)[1] for k,z in ports.items()}
    mapping={}
    for lhs,rhs in re.findall(r'^assign (\S+) = (\S+);',raw,re.M):
        a,b=(lhs,rhs) if rhs in ports else (rhs,lhs)
        require(b in ports and a not in mapping and a.startswith('n['),'IO alias')
        mapping[a]=b
    require(set(mapping.values())==set(ports) and len(mapping)==76,'primary interface')
    inputs=[k for k in ports if dirs[k]=='INPUT' and k!='clk']
    outputs=[k for k in ports if dirs[k]=='OUTPUT']
    require(len(inputs)==41 and len(outputs)==34,'port count')
    clock=root/'input/clock.sdc'
    require(clock.read_text()==(r/'native45/input/clock.sdc').read_text(),'constraints differ')
    t=clock.read_text()
    t=t.replace('[all_inputs -no_clock]','[get_ports {'+' '.join(inputs)+'}]').replace('[all_outputs]','[get_ports {'+' '.join(outputs)+'}]')
    (data/'timing.sdc').write_bytes(t.encode())
    signals=defaultdict(list)
    for pin in ports:signals[pin].append(('PIN',pin))
    instances={}
    verilog=[]
    for cell,key,block in re.findall(r'(?m)^(\w+_X\d+) (\w+) \(([^;]*)\);',raw):
        require(key not in instances,key)
        instances[key]=cell
        fields=[]
        for p,net in re.findall(r'\.(\w+)\(([^)]*)\)',block):
            if not net:continue
            n=mapping.get(net,net)
            n=re.sub(r'^n\[(\d+)\]$',r'wire_\1',n)
            signals[n].append((key,p))
            fields.append(f'.{p}({n})')
        require(len(fields)==block.count('.'),'unparsed pin')
        verilog.append(f'{cell} {key} ('+', '.join(fields)+');')
    require(len(instances)>29000 and len(instances)==len(re.findall(r'(?m)^\S+_X\d+ ',raw)),'unparsed instances')
    v=[raw.split(';')[0]+';']+['wire '+n+';' for n in signals if n not in ports]+verilog+['endmodule']
    (data/'top.v').write_bytes(('\n'.join(v)+'\n').encode())
    defs=[header.rstrip(),*rows,*tracks,f'COMPONENTS {len(instances)} ;']
    defs.extend(f'- {k} {cell} + UNPLACED ;' for k,cell in instances.items())
    defs+=['END COMPONENTS',f'PINS {len(ports)} ;',*ports.values(),'END PINS',f'NETS {len(signals)} ;']
    defs.extend(f'- {n} '+' '.join(f'( {i} {p} )' for i,p in group)+' + USE SIGNAL ;' for n,group in signals.items())
    defs+=['END NETS','END DESIGN']
    (data/'input.def').write_bytes(('\n'.join(defs)+'\n').encode())
    cfg=dict(design_name='meridian_soc',dbu_per_micron=u,die_um=die,site_width_dbu=sw,row_height_dbu=h,
             site_origin_x_dbu=x,row_origin_y_dbu=y,core_dbu=[x,y,x+sw*m,y+h*len(rows)],macro_halo_dbu=0,
             instance_count=len(instances),port_count=len(ports))
    save(data/'case.json',cfg)
    (data.parent/'gold.v').write_bytes(raw.encode())
    save(data.parent/'provenance.json',dict(core=core,banks=banks,source=sha(r/'native45/input/top.v'),
        gold=sha(data.parent/'gold.v'),floorplan_source=sha(floor),clock=sha(clock),cells=len(instances),
        nets=len(signals),inputs={p.relative_to(data).as_posix():sha(p) for p in data.rglob('*') if p.is_file()}))
    print('unplaced',core,banks,cfg,len(signals),flush=True)

def solve(data,solver,tools,out,seconds):
    out.mkdir(exist_ok=False,parents=True)
    os.chdir(out)
    t=time.monotonic()
    sys.path.insert(0,str(solver/'src'))
    if os.name=='nt':
        # Native Windows edition uses the same v5 C++ sources and parameters.
        # Only path, shell and peak-memory accounting differ.
        sys.modules['resource']=types.SimpleNamespace(RUSAGE_CHILDREN=-1,getrusage=lambda _:types.SimpleNamespace(ru_maxrss=0))
        os.environ.setdefault('PLACE_JOBS','1')
    from design import Design
    from emit import profile
    import flow,post
    suffix='.exe' if os.name=='nt' else ''
    for key in ['router','place','screen','extractor']:
        shutil.copyfile(tools/(key+suffix),out/(key+suffix))
        (out/(key+suffix)).chmod(0o755)
    def cached(name):
        require((out/(name+suffix)).is_file(),'missing helper')
    post.build_tool=cached
    if os.name=='nt':
        def settings(dense,large=False):
            paths=(['large.sh'] if large else [])+(['dense.sh'] if dense else [])+['defaults.sh']
            cmd='set -eu\n'+'\n'.join((solver/'src'/n).read_text() for n in paths)+'\nenv -0\n'
            values=sp.check_output(['bash.exe','-c',cmd],env=dict(os.environ,DENSE=str(int(dense)),LARGE=str(int(large))))
            return {k:v for k,v in (x.split('=',1) for x in values.decode().split('\0') if '=' in x)
                    if re.fullmatch('[A-Z][A-Z0-9_]*',k) and k not in os.environ and k not in ('PWD','SHLVL','MSYSTEM')}
        flow.settings=settings
        (out/'extractor').write_text('Native extractor.exe present')
    db=Design(data)
    require(db.period==5 and db.clocks==['clk'] and len(db.io_min)==75 and len(db.io_delay)==75,'SDC coverage')
    for pin,z in db.ports.items():
        if pin=='clk':continue
        require((db.io_min[pin],db.io_delay[pin])==((.35,1.25) if z.direction=='INPUT' else (-.05,1.0)),pin)
    db.logic(out)
    (out/'profile').write_text(str(profile(db))+'\n')
    print('database ready',db.period,len(db.io_min),profile(db),flush=True)
    flow.solve(str(data),seconds-(time.monotonic()-t),db)
    sp.run([sys.executable,solver/'tools/names.py','candidate.v'],check=True)
    for ext,end in [('def','END DESIGN'),('v','endmodule')]:
        p=out/('candidate.'+ext)
        require(p.read_text().rstrip().endswith(end),ext)
        shutil.copyfile(p,out/('final.'+ext))
    save(out/'completed.json',dict(seconds=time.monotonic()-t,def_sha=sha(out/'final.def'),netlist=sha(out/'final.v'),
                                   inputs=sha(data.parent/'provenance.json'),budget=seconds))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('core',choices=CORES)
    p.add_argument('--banks',type=int,choices=(1,4),default=1)
    p.add_argument('--work',type=Path,required=True)
    p.add_argument('--solver',type=Path,default=ROOT.parent/'Agentic-EDA/solver/v5')
    p.add_argument('--bin',type=Path)
    p.add_argument('--tag',default='pnr')
    p.add_argument('--prepare',action='store_true')
    p.add_argument('--seconds',type=int,default=1710)
    a=p.parse_args()
    root=a.work.resolve()
    w=root/a.core/('bank'+str(a.banks))
    prepare(a.core,a.banks,w/'data')
    if not a.prepare:solve(w/'data',a.solver.resolve(),(a.bin or root/'bin').resolve(),w/a.tag,a.seconds)
