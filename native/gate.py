from kdb import *
import subprocess as sp,shutil
from stages import cmd,BASE
def models():
    m=P('models.v')
    if not m.exists():
        sp.check_call(['yosys','-q','-p',f'read_liberty -ignore_miss_func -ignore_miss_dir {BASE}/flow/lab/Nangate45.lib; write_verilog -noattr models.v'])
    return m.resolve()
def simulate(d,source,bench,tag):
    (d/(tag+'.sv')).write_text(bench)
    cmd(d,tag+'-build',['iverilog','-g2012','-s','tb','-o',tag+'.vvp',str(models()),source,tag+'.sv'],limit=2400)
    return cmd(d,tag,['vvp',tag+'.vvp'],limit=3600)
def soc(d,r):
    batch=json.loads((r/'flow/results/Abin/batch.json').read_text())
    shutil.copyfile(r/'flow/results/Abin/images.hex',d/'images.hex')
    tb=(BASE/'ip/regression.sv').read_text().replace('t>500','t>50000').replace('meridian_soc dut(.*);','wire VDD,VSS; meridian_soc dut(.*);')
    tb=tb.replace('j<32','j<'+str(len(batch))).replace('0:4095','0:'+str(128*len(batch)-1))
    tb='\n'.join(row for row in tb.splitlines() if 'dut.valid' not in row)
    source='final.v'
    v=(d/source).read_text()
    # Split the internal bus into scalar wires only when every use is a constant bit-select.
    header=re.search(r'wire\s+\[(\d+):0\]\s+n\s*;',v)
    if header and not re.search(r'\bn\b(?!\s*\[\d+\])',v.replace(header[0],'')):
        decl='\n'.join('wire meridian_bit_'+str(i)+';' for i in range(int(header[1])+1))
        assert 'meridian_bit_' not in v
        ena=re.sub(r'\bn\s*\[(\d+)\]',r'meridian_bit_\1',v.replace(header[0],decl))
        rev=re.sub(r'meridian_bit_(\d+)',r'n[\1]',ena.replace(decl,header[0]))
        assert rev==v.replace('n [','n[')
        source='scalars.v'
        (d/source).write_text(ena)
    out=simulate(d,source,tb,'gate')
    got=[(int(i),int(t),int(v,16))for i,t,v in re.findall(r'COMMIT (\d+) (\d+) (\w+)',out)]
    assert got==[(i,x['cycles'],x['gold']&0xffffffff) for i,x in enumerate(batch)],str(got[:4])
    print('PASS gate',len(got),sum(z[1]for z in got),flush=True)
def mul(key,source='probe.sv',limit=65536):
    d=P(key) if source=='probe.sv' else P(key)/'result'
    bench="""module tb;
reg clk=0,issue=0,resetn=0;
reg signed [7:0] x,y;
wire signed [15:0] z;
wire VDD,VSS,done;
meridian_soc dut(.*);
integer i,t; reg signed [15:0] gold;
always #1 clk=~clk;
initial begin
  repeat(2)@(negedge clk);
  resetn=1;
  for(i=0;i<LIMIT;i=i+1) begin
    x=i[15:8];y=i[7:0];gold=x*y;issue=1;t=0;
    @(negedge clk);t=t+1;
    while(done!==1) begin
      if(t>12)$fatal(1,"timeout issue %d",i);
      @(negedge clk);t=t+1;
    end
    if(z!==gold || t!=LAT)$fatal(1,"product %d %d = %d vs %d after %d",x,y,z,gold,t);
    issue=0;@(negedge clk);if(done!==0)$fatal(1,"stuck done");
  end
  $display("PASS all %d pairs latency=%d",i,LAT);
  $finish;
end
endmodule""".replace('LIMIT',str(limit)).replace('LAT','1' if key.startswith('parallel')else '9')
    s=simulate(d,source,bench,'pairs')
    assert 'PASS all' in s
    print(s[:75],flush=True)
if __name__=='__main__':
    k=sys.argv[1]
    if k in ('full','cost'):soc(P(k)/'result',P('rebuild' if k=='cost' else '../unified-mixed'))
    else:mul(k,*sys.argv[2:])

