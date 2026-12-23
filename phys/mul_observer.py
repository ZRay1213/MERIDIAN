"""Read architectural Ibex writeback, or the PicoRV32 PCPI reply, in simulation only."""
import re

def monitor(tb,arch):
    if arch=='ibex':
        # WritebackStage=0. Capture the operands at decode, then sample the
        # actual RF write while that instruction is still in the ID stage.
        core='dut.core.core_cpu.'
        hit=(f'{core}instr_valid_id && dut.core.rf_we_wb && '
             f'({core}instr_rdata_id & 32\'hfe00707f)==32\'h02000033')
        ports=['observed_a','observed_b','dut.core.rf_wdata_wb']
        tb=tb.replace('integer j,i,t,reads,mults;', '''integer j,i,t,reads,mults;
 reg [31:0] observed_a,observed_b;
 always @(posedge clk) begin
   if(!rstn) begin observed_a<='x; observed_b<='x; end
   else if(dut.core.core_cpu.instr_new_id) begin
     observed_a<=dut.core.rf_rdata_a;
     observed_b<=dut.core.rf_rdata_b;
   end
 end''')
        tb=tb.replace('dut.core.mul && dut.core.done',hit)
        for k,v in zip(('rs1','rs2','result'),ports):
            tb=tb.replace('dut.core.'+k,v)
    else:
        ports=['dut.core.'+x for x in ('rs1','rs2','result')]
    if tb.count('mults<=mults+1;')!=1:
        raise ValueError('expected one multiply counter')
    return tb.replace('mults<=mults+1;', '$display("MUL_EVENT %0d %08h %08h %08h",j,'+
                      ','.join(ports)+');\n    mults<=mults+1;')

def validate(log,batch):
    got=[(int(i),int(a,16),int(b,16),int(p,16)) for i,a,b,p in
         re.findall(r'MUL_EVENT (\d+) (\S+) (\S+) (\S+)',log)]
    expected=[(t['id'],a&0xffffffff,b&0xffffffff,(a*b)&0xffffffff) for t in batch
              for a,b in zip(t['a'],t['b'],strict=True)]
    if not expected or got!=expected:
        raise ValueError(f'multiply sequence mismatch {len(got)}/{len(expected)} {got[:3]} vs {expected[:3]}')
    return len(got)
