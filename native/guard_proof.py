"""Check pre- and post-route controller transitions against the project RTL."""
from pathlib import Path as P
import re,json,sys,hashlib,subprocess as sp,shutil
def prove(out,gate):
    out.mkdir(parents=True,exist_ok=True)
    rtl=P('../phys/ip/system.sv.in').read_text(encoding='utf8')
    ref=re.search(r'(?s)module meridian_guard\(.*?endmodule',rtl)[0]
    ref=ref.replace('output ram_valid,wready,permit_ar);','output ram_valid,wready,permit_ar,output reg active,pending);').replace('reg active,pending;','')
    impl=gate.read_text()
    assert all(re.search(r'DFF_X1\s+'+inst+r'\s*\([^;]*\.Q\('+q+r'\)[^;]*\.QN\('+qn+r'\)',impl) for inst,q,qn in [('g27','n36','n32'),('g28','n12','n37')])
    impl=re.sub(r'(?m)^\s*FILLCELL_\w+\s+\w+\s*\(\s*\);\s*$','',impl)
    impl=impl.replace(');',',qa,qp,qna,qnp);\noutput qa,qp,qna,qnp;',1).replace('endmodule','assign qa=n12;assign qp=n36;assign qna=n37;assign qnp=n32;\nendmodule')
    top=r"""
module compare(input clk,rst,ar_take,aw_take,final_take,wvalid,ram_ready,
  output same_state,ok,rv_spec,rv_gate,wr_spec,wr_gate,ar_spec,ar_gate,active,pending);
wire qa,qp,qna,qnp;
meridian_guard ref0(.ram_take(1'b0),.araddr(15'b0),.awaddr(15'b0),.arlen(8'b0),
 .ram_valid(rv_spec),.wready(wr_spec),.permit_ar(ar_spec),.*);
meridian_soc dut(.ram_valid(rv_gate),.wready(wr_gate),.permit_ar(ar_gate),.*);
assign same_state={active,pending,~active,~pending}=={qa,qp,qna,qnp};
assign ok=same_state && {rv_spec,wr_spec,ar_spec}=={rv_gate,wr_gate,ar_gate};
endmodule
"""
    flow="""read_liberty -ignore_miss_func -ignore_miss_dir cells.lib
read_verilog -sv compare.sv
hierarchy -check -top compare
proc
flatten
opt_clean
check -assert
"""
    shutil.copyfile('../phys/flow/lab/Nangate45.lib',out/'cells.lib')
    tests={'reset':'-seq 2 -set-at 1 rst 1 -prove-skip 1 -verify',
           'induction':'-seq 2 -set-at 1 same_state 1 -verify',
           'miswire':'-seq 3 -set rst 0 -set-at 1 rst 1 -set aw_take 0 -set-at 2 aw_take 1 -set ar_take 0 -set final_take 0 -set wvalid 0 -set ram_ready 0 -set-at 3 ram_ready 1 -prove-skip 1 -falsify -dump_vcd trace.vcd'}
    results={'source_sha256':hashlib.sha256(gate.read_bytes()).hexdigest()}
    for tag,mode in tests.items():
        folder=out/tag;folder.mkdir(exist_ok=True)
        net=impl
        if tag=='miswire':
            net=impl.replace('g18 (.A1(wvalid)','g18 (.A1(ram_ready)')
            if net==impl:raise ValueError('negative control not applied')
        (folder/'compare.sv').write_bytes((ref+'\n'+net+top).encode())
        script=flow.replace('cells.lib','../cells.lib')+'sat -prove ok 1 -show-ports '+mode+'\n'
        (folder/'check.ys').write_bytes(script.encode())
        with open(folder/'proof.log','wb')as output:
            sp.run(['yosys','-s','check.ys'],cwd=folder,stdout=output,stderr=sp.STDOUT,check=True)
        log=(folder/'proof.log').read_text()
        expected='model found: FAIL!' if tag=='miswire' else 'no model found: SUCCESS!'
        assert expected in log
        if tag=='miswire':
            trace=[{} for _ in range(3)]
            for t,n,v in re.findall(r'(?m)^\s+([123])\s+\\(\w+)\s+([01])\s+',log):
                trace[int(t)-1][n]=int(v)
            assert [trace[2][i]for i in ['pending','wvalid','ram_ready','rv_spec','rv_gate']]==[1,0,1,0,1]
            (folder/'witness.json').write_text(json.dumps(trace,indent=2))
        results[tag]='counterexample' if tag=='miswire' else 'proved'
    (out/'proof.json').write_text(json.dumps(results,indent=2))
    print(gate,results)
if __name__=='__main__':
    for lane in sys.argv[1:]:
        d=P('round2/ctrl')/lane
        prove(d/'proof',d/('input/top.v' if lane=='place' else 'result/final.v'))
