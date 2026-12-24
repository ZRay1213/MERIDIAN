"""Boundary, negative-control and measured-delay tests for the closure flow."""
from arch45 import predict
from closure45 import feedback
from compare45 import CORES,ROOT,require
from package_closure45 import ARCHIVE
from zipfile import ZipFile
from pathlib import Path
import re, unittest, subprocess as sp,tempfile

def dot(b):
    return dict(tasks=[dict(op='dot',a=[1]*len(b),b=b)])

class Tests(unittest.TestCase):
    def test_cache_boundary(self):
        def cycles(n):return predict('picorv32',dot([1]*n))[0]['cycles']
        self.assertEqual(cycles(17)-cycles(16),54)
        self.assertEqual(cycles(16)-cycles(15),32)

    def test_sign_and_range(self):
        pos,neg=[predict('ibex',dot([x]*8))[0] for x in (1,-1)]
        self.assertEqual(neg['cycles']-pos['cycles'],72)
        self.assertEqual(neg['reads']-pos['reads'],-8)
        for core,limit in [('ibex',128),('picorv32',192)]:
            with self.assertRaises(ValueError):predict(core,dot([1]*(limit+1)))
            with self.assertRaises(ValueError):predict(core,dot([128]))

    def test_feedback_guard(self):
        original=dict(core='ibex',stimulus='original',period_ns=5)
        with self.assertRaises(ValueError):feedback(original,dict(original,stimulus='changed'))
        with self.assertRaises(ValueError):feedback(original,dict(original,period_ns=8))

    def test_root_path(self):
        with ZipFile(ARCHIVE) as z, tempfile.TemporaryDirectory() as name:
            d=Path(name)
            for core in CORES:
                sdf=z.read(core+'/grid/result/routed.sdf').decode()
                ic=re.search(r'\(INTERCONNECT clk clkbuf_0_clk/A \(([^)]+)\) \(([^)]+)\)',sdf)
                cell=sdf.split('(INSTANCE clkbuf_0_clk)',1)[1].split('(CELL\n',1)[0]
                arc=re.search(r'\(IOPATH A Z \(([^)]+)\) \(([^)]+)\)',cell)
                def pair(m):return [round(float(x.split(':')[-1])*1e6) for x in m.groups()]
                wires,gates=pair(ic),pair(arc)
                compact=z.read(core+'/gls/cell.sdf').decode()
                block=next(x for x in compact.split('(CELL (CELLTYPE ') if '(INSTANCE clkbuf_0_clk)' in x)
                (d/'one.sdf').write_bytes((compact.split('\n')[0]+'\n(CELL (CELLTYPE '+block+')\n').encode())
                sv="""\x60timescale 1fs/1fs
module CLKBUF_X3(input A,output Z);
 assign Z=A;
 specify (A=>Z)=(0,0); endspecify
endmodule
module meridian_soc(input clk,output y);
 wire path;
 assign #(RISE,FALL) path=clk;
 CLKBUF_X3 clkbuf_0_clk(.A(path),.Z(y));
endmodule
module tb;
 reg clk=0; wire control,test;
 meridian_soc baseline(clk,control),dut(clk,test);
 initial begin
   $sdf_annotate("one.sdf",dut);
   #2500000 clk=1;
   #2500000 clk=0;
   #2500000 $finish;
 end
 always @(control) if($time>=2500000) $display("WIRE %0d",$time%2500000);
 always @(test) if($time>=2500000) $display("PATH %0d",$time%2500000);
endmodule
""".replace('RISE',str(wires[0])).replace('FALL',str(wires[1]))
                (d/'check.sv').write_bytes(sv.encode())
                sp.run(['iverilog','-g2012','-Tmax','-gspecify','-s','tb','-o','a.vvp','check.sv'],cwd=d,check=True)
                log=sp.check_output(['vvp','a.vvp'],cwd=d,stderr=sp.STDOUT,text=True)
                self.assertEqual(list(map(int,re.findall(r'WIRE (\d+)',log))),wires)
                self.assertEqual(list(map(int,re.findall(r'PATH (\d+)',log))),[a+b for a,b in zip(wires,gates)])
                print(core,log.strip(),flush=True)

if __name__=='__main__':unittest.main()
