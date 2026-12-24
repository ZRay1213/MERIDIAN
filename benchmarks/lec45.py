"""Two-state sequential equivalence by cutting all storage in the two complete netlists.
Compare outputs and every flop's D, clock, async control for arbitrary equal states.
The clock pins are compared as Boolean functions, not analog waveforms.
"""
from compare45 import ROOT, CORES, js, sha, save, require
import re, argparse, subprocess as sp, shutil
from pathlib import Path
from collections import Counter

def cut(net,top):
    v=net.read_text()
    require(v.count('endmodule')==1,'flat netlist required')
    v=re.sub(r'(?m)^\s*FILLCELL_\w+\s+\S+\s*\(\s*\);','',v)
    ff={}
    def handle(m):
        kind,name,raw=m.groups()
        pins=dict(re.findall(r'\.(\w+)\s*\(\s*([^\s()]*)\s*\)',raw))
        k=kind.split('_')[0]
        require(k in ('DFF','DFFR','DFFS') and name not in ff,'unsupported storage')
        require(set(pins)-{'Q','QN'}=={'D','CK'}|({'RN'} if k=='DFFR' else {'SN'} if k=='DFFS' else set()),'pin mismatch')
        ff[name]=(k,pins)
        return ''
    v=re.sub(r'(?m)^\s*(DFF\w+)\s+(\S+)\s*\(([^;]*)\);',handle,v)
    require(len(ff)>6000 and not re.search(r'\b(?:DFF|SDFF|DLH|DLL|TLAT|LATCH|CLKGATE)\w*_\w+\b',v),'check cut coverage')
    stmts=[]; keys=[]
    for i,(name,(kind,pins)) in enumerate(sorted(ff.items())):
        for port,inv in [('Q',''),('QN','~')]:
            if pins.get(port):stmts.append(f'assign {pins[port]} = {inv}state_in[{i}];')
        for pin in sorted(set(pins)-{'Q','QN'}):
            stmts.append(f'assign observed[{len(keys)}]={pins[pin]};')
            keys.append((name,kind,pin))
    v=v.replace('module meridian_soc',f'module {top}',1)
    n=len(ff);m=len(keys)
    if 'input wire clk' in v.split(';')[0]:
        v=v.replace(');',f',input [{n-1}:0] state_in, output [{m-1}:0] observed);',1)
    else:
        v=v.replace(');',f',state_in,observed);\ninput [{n-1}:0] state_in; output [{m-1}:0] observed;',1)
    return v.replace('endmodule','\n'.join(stmts)+'\nendmodule'),keys,n

def prove(d,pre,post,lib):
    d.mkdir(parents=True,exist_ok=True)
    g,keys,n=cut(pre,'gold')
    t,k2,n2=cut(post,'gate')
    require(keys==k2 and n==n2,'flop identities, kinds or controls differ')
    m=len(keys)
    wrapper=f"""
module miter(input clk,rstn,load, input [6:0] index,input [31:0] word,
             input [{n-1}:0] state_in, output equal, output mutant_equal);
wire [{m-1}:0] a,b;
wire [31:0] sa,sb;
wire t0,t1,d0,d1;
gold g(.result(sa),.done(d0),.trap(t0),.observed(a),.*);
gate h(.result(sb),.done(d1),.trap(t1),.observed(b),.*);
assign equal = ({{a,sa,t0,d0}} == {{b,sb,t1,d1}});
assign mutant_equal = ({{a,sa,t0,d0}} == {{b,sb,t1,t1}});
endmodule
"""
    (d/'miter.sv').write_bytes((g+t+wrapper).encode())
    shutil.copyfile(lib,d/'cells.lib')
    # Liberty is read as logic; no black boxes are hidden. No state or undefined values are constrained.
    script="""read_liberty -ignore_miss_func -ignore_miss_dir cells.lib
read_verilog -sv miter.sv
hierarchy -check -top miter
proc
flatten
opt -full
check -assert
select -assert-none t:$*dff* t:$*latch* t:$mem*
stat
sat -verify -prove equal 1 -show equal
sat -falsify -prove mutant_equal 1 -show t1,d1,mutant_equal -dump_json witness.json
"""
    (d/'prove.ys').write_bytes(script.encode())
    log=d/'proof.log'
    with log.open('wb')as f:
        rc=sp.run(['yosys','-s','prove.ys'],cwd=d,stdout=f,stderr=sp.STDOUT).returncode
    s=log.read_text(errors='replace')
    ok=rc==0 and 'no model found: SUCCESS' in s and 'model found: FAIL' in s and (d/'witness.json').exists()
    print(d,n,m,'ok',ok,s[-290:],flush=True)
    require(ok,'check proof log')
    save(d/'result.json',dict(gold=sha(pre),gate=sha(post),library=sha(lib),miter=sha(d/'miter.sv'),
          flop_count=n,pin_counts=dict(Counter(row[2] for row in keys)),outputs=34,proved=ok,
          negative_control='done connected to trap: counterexample',scope='mapped to routed, two-state same flop state, all data, clocks, async pins and outputs'))
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('core',choices=CORES)
    p.add_argument('--experiment',default='ibex_compare')
    p.add_argument('--work',type=Path,required=True)
    a=p.parse_args()
    d=ROOT/'results'/a.experiment/a.core/'native45'
    ck=js(d/'checks.json')
    pre=d/'input/top.v';post=d/ck['directory']/'final.v'
    require(sha(post)==ck['exported_sha256']['final.v'] and sha(pre)==sha(d/'preflight/final.v'),'provenance')
    prove(a.work.resolve(),pre,post,d/'input/cells.lib')
