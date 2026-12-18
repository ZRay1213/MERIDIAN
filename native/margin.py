"""Optional guardband experiment. Do not relax the 620 ps stress constraint."""
from timing import *
from gate import mul
from post import after
import timing
def apply():
    prev=json.loads(P('serial-eco/result/metrics.json').read_text())
    assert prev['physical_pass'] and prev['setup_ns']<.03 and prev['hold_ns']>=.03
    unit=P('serial.v').read_text()
    unit=unit.replace('reg signed [8:0] a;', 'reg signed [8:0] a,negative,addend;')
    unit=unit.replace('wire signed [8:0] delta=product[0] ? a : 9\'sd0;', '')
    unit=unit.replace('high+((left==1)?-delta:delta)','high+addend')
    unit=unit.replace('a<=0;end','a<=0;addend<=0;negative<=0;end')
    unit=unit.replace('left<=left-1;',"""left<=left-1;
            negative<=-a;
            addend<=product[1] ? ((left==2) ? negative : a) : 9'd0;""")
    unit=unit.replace('a<={x[7],x[7:0]};',"""addend<=y[0] ? {x[7],x[7:0]} : 9'd0;
            a<={x[7],x[7:0]};""")
    d=P('balanced');d.mkdir(exist_ok=True)
    (d/'probe.sv').write_text(unit+'\nmodule meridian_soc'+P('parallel/probe.sv').read_text().split('module meridian_soc')[1])
    P('balanced.v').write_text(unit)
    mul('balanced')
    orig=timing.setup
    def fill(key,*args):
        orig(key,*args)
        t=P(key)/'input/run.tcl';t.write_text(t.read_text().replace(' FILLCELL_X2 ',' '))
    timing.setup=fill
    build('balanced')
    after('balanced',False)
if __name__=='__main__':apply()
