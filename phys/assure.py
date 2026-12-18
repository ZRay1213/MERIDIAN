from stages import *
def lean_one(r,k):
    # Invoke a separately compiled Lean file with the selected post-hoc target rule.
    name=k[0];h=js(r/name/'learn/spec.json')
    rule={'A':'direct','B':'persistent','C':'consume'}[name]
    p=r/'proof';p.mkdir(exist_ok=True)
    n=len(h['out']);qs=[f'Q.s{i}'for i in range(n)]
    theory=(BASE/'ip/Logic.lean').read_text(encoding='utf8')
    theory+='\n-- '+sha(r/name/'learn/spec.json')+'\ninductive Q where '+' '.join('| s'+str(i) for i in range(n))+'\n'
    theory+='def move : Q → Act → Q\n'
    for i,q in enumerate(qs):
        for a in ALPH:theory+=f'  | {q}, {a} => {qs[h[a][i]]}\n'
    theory+='def useOld : Q → Bool\n'+''.join(f"  | {q} => {str(bool(h['out'][i])).lower()}\n"for i,q in enumerate(qs))
    theory+='def decode : Q → Phase\n'+''.join(f"  | {q} => {v}\n" for q,v in zip(qs,['cold','observed','pending']))
    theory+=f"""theorem all_events (events : List Act) :
    trace move useOld Q.s0 events =
    trace (specStep {rule}) (specView {rule}) cold events := by
  exact lift_trace move useOld {rule} decode
    (by intro q a; cases q <;> cases a <;> rfl)
    (by intro q; cases q <;> rfl) Q.s0 events
#print axioms all_events
"""
    put(p/'Audit.lean',theory)
    ans=cmd(p,'lean',['lean','Audit.lean'])
    check('all_events' in ans and 'sorryAx' not in ans,'Lean')
def socproof(r,k,t,fault=False):
    # One symbolic final weight byte, fixed other operands and firmware. Deadline includes 128 load cycles.
    d=r/'proof'/(t['op']+('-negative' if fault else ''));d.mkdir(parents=True,exist_ok=True)
    n=t['n'];addr=80+(n-1)//4;bit=8*((n-1)%4)
    base=t['gold']-t['a'][-1]*t['b'][-1]
    depth=128+t['cycles']+(48 if js(r/'spec.json')['backend']=='ibex' else 1)
    lines=[]
    for i,v in enumerate(t['words']):
        w="32'h%08x"%v
        if i==addr:w="32'h%08x | ({24'd0,y} << %d)"%(v&~(255<<bit),bit)
        lines.append(f"  {i}: word = {w};")
    harness=f"""module retire(input clk,input [7:0] vector,output bad);
reg [31:0] age=0; reg seen=0;reg signed [7:0] y;
wire live=age>=128;wire [6:0] index=age[6:0];reg [31:0] word;
wire trap,done;wire [31:0] result;
wire signed [31:0] gold=$signed(y)*({t['a'][-1]})+({base});
always @* case(index)
{chr(10).join(lines)}
default:word=0;
endcase
meridian_soc dut(clk,live,!live,index,live?0:word,trap,done,result);
always @(posedge clk) begin age<=age+1;if(age==0)y<=vector;if(done)seen<=1;end
assign bad=live && !seen && (trap || (done && (result!={'(gold ^ 1)' if fault else 'gold'})) || (!done && age>={depth}));
endmodule
"""
    put(d/'top.sv',harness)
    src=r/'flow/results'/k/'soc.sv'
    put(d/'check.ys',f'read_verilog -sv ../../flow/results/{k}/soc.sv top.sv\nsynth -top retire -flatten -noabc\nasync2sync\ndffunmap\nsetundef -zero -init\nopt_clean\naigmap\nwrite_aiger -zinit -symbols check.aig\n')
    cmd(d,'synthesis',['yosys','check.ys'])
    bound=depth+2
    c=f'read_aiger check.aig; print_stats; bmc3 -F {bound} -T 230'
    put(d/'run.abc',c+'\n')
    log=cmd(d,'abc',['yosys-abc','-c',c],limit=330)
    if fault:check('asserted in frame' in log,'negative control did not fire')
    else:check('No output asserted in '+str(bound)+' frames' in log,'soc BMC failed or timed out')
    result=dict(op=t['op'],sample=t['id'],symbolic_byte=(320+n-1),n=n,cycles=t['cycles'],frames=bound,mode='CEX' if fault else 'BOUNDED',rtl=sha(src))
    dump(d/'result.json',result);print('SoC',result,flush=True);return result
def tests(r,k):
    batch=js(r/'flow/results'/k/'batch.json')
    proof=[]
    for op in dict.fromkeys(t['op'] for t in batch):
        sample=min((t for t in batch if t['op']==op),key=lambda t:t['cycles'])
        proof.append(socproof(r,k,sample))
    proof.append(socproof(r,k,min(batch,key=lambda t:t['cycles']),True))
    rows(r/'proof/system.csv',proof);return proof
def localproof(r,k):
    lean_one(r,k)
    combinational(r)
    return bmc(r,k,k)
if __name__=='__main__':
    r=P(sys.argv[1]).resolve()
    k=js(r/'flow/keys.json')[0]
    localproof(r,k);tests(r,k)
