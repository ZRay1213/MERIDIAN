"""Regenerate the zero-delay functional cell models for Nangate45."""
import argparse,hashlib,re,shutil,subprocess,tempfile
from pathlib import Path
here=Path(__file__).resolve().parent
sha=lambda data:hashlib.sha256(data).hexdigest()
def generate(lib):
    assert sha(lib.read_bytes())=='8d540a4d4cf6d09d27c87ad067857a9c0c2eeb023ab7a56e058cd3113db4e9b1'
    with tempfile.TemporaryDirectory(dir=here) as td:
        d=Path(td)
        shutil.copyfile(lib,d/'cells.lib')
        subprocess.run(['yosys','-Q','-q','-p','read_liberty -ignore_miss_func cells.lib; write_verilog -noattr cells.v'],cwd=d,check=True)
        all_cells=set(re.findall(r'^\s*cell \((\w+)\)',lib.read_text(),re.M))
        code=(d/'cells.v').read_text()
        modeled=set(re.findall('^module (\\w+)\\(',code,re.M))
        missing=all_cells-modeled
        assert missing=={f'CLKGATE{test}_X{strength}' for test in ('','TST') for strength in (1,2,4,8)}
        assert len(modeled)==127
        tb="""`timescale 1ns/1ps
module check;
reg clk=0, d=0;
wire b,ck,q,qn,one,zero,s;
BUF_X1 buf0(.A(d),.Z(b));
CLKBUF_X3 cbuf(.A(clk),.Z(ck));
DFF_X1 ff(.D(b),.CK(ck),.Q(q),.QN(qn));
LOGIC0_X1 low(.Z(zero));
LOGIC1_X1 high(.Z(one));
XOR2_X1 exclusive(.A(q),.B(qn),.Z(s));
integer i;
initial begin
 for(i=0;i<8;i=i+1) begin
   d=i%2; #2; clk=1; #1;
   if ({b,ck,q,qn,one,zero,s} !== {d,1'b1,d,~d,1'b1,1'b0,1'b1}) $fatal(1,"wrong cell");
   #1;clk=0;#1;
 end
 $display("PASS combinational, sequential, constant and clock model smoke check");
 $finish;
end
endmodule
"""
        (d/'check.sv').write_text(tb)
        subprocess.run(['iverilog','-g2012','-s','check','-o','check','check.sv','cells.v'],cwd=d,check=True)
        subprocess.run(['vvp','check'],cwd=d,check=True)
        out=here/'cells.v'
        if not out.exists() or out.read_text()!=code:out.write_text(code)
        print(sha(out.read_bytes()),out)
        print('Not included:',','.join(sorted(missing)))
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('liberty',type=Path)
    generate(p.parse_args().liberty.resolve())
