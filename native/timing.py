from launch import *
import re
from stages import product_unit
def build(key):
    origin=product_unit() if key=='parallel' else P(key+'.v').read_text()
    rtl=origin+"""
module meridian_soc(input wire clk,resetn,issue,input [7:0] x,y,output [15:0] z,output done);
 wire [31:0] w;
 chip u(clk,resetn,issue,{24'd0,x},{24'd0,y},w,done);
 assign z=w[15:0];
endmodule
"""
    d=P(key);d.mkdir(exist_ok=True)
    (d/'probe.sv').write_text(rtl)
    lib='../../phys/flow/lab/Nangate45.lib'
    ys=f'''read_verilog -sv probe.sv
synth -top meridian_soc -flatten -noabc
dfflibmap -liberty {lib}
abc -liberty {lib}
clean -purge
stat -liberty {lib}

write_verilog -noattr -noexpr -nodec mapped.v
'''
    if (d/'before-hilomap.log').exists() and 'DRT-0305' in (d/'before-hilomap.log').read_text():ys=ys.replace('clean -purge','hilomap -hicell LOGIC1_X1 Z -locell LOGIC0_X1 Z\nclean -purge')
    (d/'map.ys').write_text(ys)
    sp.check_call(['yosys','-q','-l','map.log','map.ys'],cwd=d)
    m=d/'mapped.v';m.write_text(m.read_text().replace('wire signed ','wire '))
    setup(key,d/'mapped.v','0.62',33)
    s=d/'input/clock.sdc'
    s.write_text(s.read_text().replace('0.35','0.10').replace('1.25','0.25').replace('-max 1 ','-max 0.1 ').replace('-0.05','-0.02'))
    pdn=d/'input/pdn.tcl';pdn.write_text(pdn.read_text().replace('56.0','24.0').replace('30.0','20.0'))
    run(key)
def read(key):
    r=P(key)/'result'
    log=(r/'run.log').read_text().split('MERIDIAN STA')[-1]
    assert 'MERIDIAN DONE' in log and not (r/'route.drc').stat().st_size
    return {tag:float(re.search('worst slack '+kind+r' (\S+)',log)[1])for kind,tag in [('max','setup_ns'),('min','hold_ns')]}
if __name__=='__main__':
    if not (P('parallel/result/final.spef')).exists():build('parallel')
    m=read('parallel')
    action='serialize_signed_mul' if m['setup_ns']<0 and m['hold_ns']>=0 else 'no_arch_edit'
    print(action,m,flush=True)
    P('speed_decision.json').write_text(json.dumps(dict(stress_period_ns=.62,initial=m,action=action),indent=2))
    if action=='serialize_signed_mul':
        build('serial')
        print(read('serial'))




