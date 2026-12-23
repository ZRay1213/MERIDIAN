"""Bounded read, masked write and reread of the actual assembled memory subsystem."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import shutil
import sys

ROOT = Path(__file__).resolve().parents[1]
HARNESS = """
module check(input clk);
 (* anyconst *) reg [6:0] index;
 (* anyconst *) reg [31:0] word, wd;
 (* anyconst *) reg [3:0] mask_code;
 wire [3:0] mask = mask_code == 0 ? 4'hf : mask_code;
 reg [5:0] age=0;
 reg [1:0] phase=0;
 wire rstn=age>=2;
 wire load=!rstn;
 wire valid=rstn && phase!=3;
 wire [31:0] addr={23'b0,index,2'b00};
 wire [3:0] wm=phase==1 ? mask : 0;
 wire [31:0] data;
 wire ready,fault;
 wire [31:0] enables={{8{mask[3]}},{8{mask[2]}},{8{mask[1]}},{8{mask[0]}}};
 wire [31:0] expected = (word & ~enables) | (wd & enables);
 @INSTANCE@
 always @(posedge clk) begin
   age<=age+1;
   if(valid && ready) phase<=phase+1;
   if(rstn) begin
     assert(!fault);
     if(valid && ready && phase==0) assert(data==word);
     if(valid && ready && phase==2) assert(data==expected);
     if(age==39) assert(phase==3);
     cover(phase==3 && mask==4'b0101 && word!=expected);
   end
 end
endmodule
"""

BANK_HARNESS = """
module check(input clk);
 (* anyconst *) reg [6:0] target;
 (* anyconst *) reg [1:0] other_bank;
 (* anyconst *) reg [31:0] initial_value, sentinel, wd;
 (* anyconst *) reg [3:0] mask;
 wire [6:0] other={other_bank,target[4:0]};
 reg [5:0] age=0;
 reg [2:0] phase=0;
 wire rstn=age>=3;
 wire load=!rstn;
 wire [6:0] index=age==2 ? other : target;
 wire [31:0] word=age==2 ? sentinel : initial_value;
 // The first read of the sentinel follows the write, so no earlier fill
 // can hide a physical alias in the RAM behind a valid cache line.
 wire valid=rstn && phase!=3;
 wire [6:0] request_index=phase==1 ? other : target;
 wire [31:0] addr={23'b0,request_index,2'b00};
 wire [3:0] wm=phase==0 ? mask : 0;
 wire [31:0] data;
 wire ready,fault;
 wire [31:0] enables={{8{mask[3]}},{8{mask[2]}},{8{mask[1]}},{8{mask[0]}}};
 wire [31:0] expected=(initial_value & ~enables) | (wd & enables);
 @INSTANCE@
 always @(posedge clk) begin
   assume(target[6:5]!=other_bank);
   assume(mask!=0);
   age<=age+1;
   if(valid && ready) phase<=phase+1;
   if(rstn) begin
     assert(!fault);
     if(valid && ready && phase==1) assert(data==sentinel);
     if(valid && ready && phase==2) assert(data==expected);
     if(age==46) assert(phase==3);
     cover(phase==3 && mask==4'b0101 && initial_value!=expected && sentinel!=expected);
   end
 end
endmodule
"""

def prove(r,banks=False):
    source=(r/'flow/results/Abin/soc.sv').read_bytes()
    s=source.decode()
    fabric=s[s.index('module meridian_fifo('):s.index('module meridian_soc(')]
    top=s[s.index('module meridian_soc('):]
    connections=top[top.index('wire [14:0] araddr'):top.index('assign trap=')]
    line=int(re.search(r'joint_link #\(\.LINE\((\d+)\)',connections)[1])
    h=fabric+'\n'+(BANK_HARNESS if banks else HARNESS).replace('@INSTANCE@',connections)
    d=r/'proof'/('bank_isolation' if banks else 'read_write_read')
    d.mkdir(exist_ok=True,parents=True)
    report=dict(source_sha256=hashlib.sha256(source).hexdigest(),line=line,depth=42,
                scope="joint_link and meridian_memory including guard, FIFO, RAM and channel registers",
                property="two reset loads at any one word, read, masked write, reread by age 39",
                passed=False)
    if banks:
        report.update(depth=48,property='different banks with identical low address, masked target write, cold sentinel read and target read by age 46')
    def save():
        (d/'result.json').write_text(json.dumps(report,indent=2)+'\n')
    save()
    def run(name,args,expected=0):
        z=subprocess.run(args,cwd=d,capture_output=True,timeout=2400 if banks else 600)
        log=(z.stdout+z.stderr).decode(errors='replace')
        (d/(name+'.log')).write_text(log, encoding='utf8')
        if z.returncode!=expected: raise RuntimeError(f'{name} exited {z.returncode} '+log[-800:])
        return log
    for mode in ('design','alias' if banks else 'inverted_bit'):
        broken=mode!='design'
        rtl=h
        if broken and banks:
            needle="write_addr_valid[6:5]==2'd1"
            if h.count(needle)!=1: raise ValueError('expected four-bank implementation')
            rtl=h.replace(needle,"write_addr_valid[6:5]<=2'd1")
        elif broken:
            if h.count('assign wdata=wd;')!=1: raise ValueError('unexpected link')
            rtl=h.replace('assign wdata=wd;', "assign wdata=wd ^ 32'd1;")
        (d/(mode+'.sv')).write_text(rtl)
        run(mode+'-compile',['yosys','-p',f'read_verilog -formal -sv {mode}.sv; prep -top check -flatten; async2sync; dffunmap; write_smt2 -wires {mode}.smt2'])
        script=Path(shutil.which('yosys-smtbmc')).with_name('yosys-smtbmc-script.py')
        cmd=([sys.executable,script] if script.is_file() else ['yosys-smtbmc'])+['-s','bitwuzla','-t',str(report['depth']),'--noprogress']
        if not broken:
            cover=run('cover',cmd+['-c','--dump-vcd','cover.vcd',mode+'.smt2'])
            report['cover_step']=int(re.search(r'Reached cover statement in step (\d+)',cover)[1])
            save()
        log=run(mode,cmd+['--dump-vcd',mode+'.vcd',mode+'.smt2'],int(broken))
        if broken:
            if 'Status: FAILED' not in log or 'Assert failed' not in log or not (d/(mode+'.vcd')).is_file():
                raise ValueError('missing negative control')
            report['aliased_bank_write_detected' if banks else 'flipped_write_bit_detected']=True
        elif 'Status: PASSED' in log:
            report['bmc']='PASS'
        else: raise ValueError('unexpected solver output')
        save()
    report['passed']=True
    save()
    print(r.name,report,flush=True)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',type=Path,default=ROOT/'results/ibex_compare')
    parser.add_argument('--banks',action='store_true')
    parser.add_argument('cores',nargs='*',default=['picorv32','ibex'])
    args=parser.parse_args()
    for core in args.cores: prove(args.out.resolve()/core,args.banks)
