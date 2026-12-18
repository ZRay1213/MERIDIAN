from diagnose import *
def lean(root):
    p=root/'proof';p.mkdir(exist_ok=True)
    theory=(BASE/'ip/Logic.lean').read_text(encoding='utf8')
    for k,rule in zip('ABC',['direct','persistent','consume']):
        h=js(root/k/'learn/spec.json')
        n=len(h['out']);qs=[f'Q{k}.s{i}'for i in range(n)]
        theory+=f'\n-- Model {k}, extracted from {k}/learn/spec.json, sha256 {sha(root/k/"learn/spec.json")}\n'
        theory+=f'inductive Q{k} where '+' '.join('| s'+str(i) for i in range(n))+'\n'
        theory+=f'def move{k} : Q{k} → Act → Q{k}\n'
        for i,q in enumerate(qs):
            for a in ALPH:theory+=f'  | {q}, {a} => {qs[h[a][i]]}\n'
        theory+=f'def use{k} : Q{k} → Bool\n'+''.join(f"  | {q} => {str(bool(h['out'][i])).lower()}\n"for i,q in enumerate(qs))
        theory+=f'def decode{k} : Q{k} → Phase\n'+''.join(f"  | {q} => {v}\n"for q,v in zip(qs,['cold','observed','pending']))
        theory+=f"""theorem all_{k} (events : List Act) :
    trace move{k} use{k} Q{k}.s0 events =
    trace (specStep {rule}) (specView {rule}) cold events := by
  exact lift_trace move{k} use{k} {rule} decode{k}
    (by intro q a; cases q <;> cases a <;> rfl)
    (by intro q; cases q <;> rfl) Q{k}.s0 events
#print axioms all_{k}
"""
    theory+="""
theorem separating_trace :
    trace moveB useB QB.s0 [R,P,R,R] = [false,true,true] ∧
    trace moveC useC QC.s0 [R,P,R,R] = [false,true,false] := by
  exact ⟨rfl,rfl⟩
#print axioms separating_trace
#print axioms rtl_only
#print axioms monitor_only
#print axioms shared_error
"""
    put(p/'Audit.lean',theory)
    cmd(p,'version',['lean','--version'])
    log=cmd(p,'lean',['lean','Audit.lean'])
    assert 'sorryAx' not in log and 'error:' not in log and 'all_C' in log
    put(p/'Control.lean',theory+'\nexample : trace moveC useC QC.s0 [R,P,R,R] = [false,true,true] := by rfl\n')
    err=cmd(p,'rejected',['lean','Control.lean'],(1,))
    assert 'error:' in err and 'rfl' in err
    print('Lean PASS + false theorem rejected')
if __name__=='__main__':lean(P(sys.argv[1]).resolve())
def combinational(root):
    results=[]
    for key in js(root/'flow/keys.json'):
        d=root/'proof'/key;d.mkdir(parents=True,exist_ok=True)
        a=root/'flow/results'/key
        h=js(root/key[0]/'learn/spec.json')
        rtl=(a/'link.sv').read_text();obs=(a/'observer.sv').read_text()
        n=len(h['out'])
        assert rtl==synth(h,key[1:])[0] and obs==observer(h)
        logic,Q,start,codes=cells(h,key[1:])
        if n>1:
            assert logic in rtl
            transition='nxt(encoded,wm)';ch='pick(encoded)'
        else:
            assert 'assign data=LINE==0 ? rdata : cache[lookup];' in rtl
            logic='';transition=start;ch="1'b0"
        decoder=obs[obs.index(' reg take;'):obs.index(' assign expected=')].replace('mode[k]','q')
        lut=[]
        for j in range(n):
            lut.append(f"   {j}: begin enc={codes[j]}; sel={h['out'][j]}; exp_read={h['R'][j]}; exp_part={h['P'][j]}; exp_full={h['F'][j]};end")
        code=f"""module certify(input [1:0] q, input [3:0] wm,output wrong);
 {logic}
 {decoder}
 reg {Q} enc;
 reg [1:0] exp_read,exp_part,exp_full;
 reg sel;
 always @* begin
   enc=0;sel=0;exp_read=0;exp_part=0;exp_full=0;
   case(q)
{chr(10).join(lut)}
   endcase
 end
 wire [1:0] ref_next=!(|wm)?exp_read:(&wm)?exp_full:exp_part;
 wire {Q} enc_next={("("+str(n)+"'d1 << ref_next)") if key[1:]=='hot' else 'ref_next'};
 wire {Q} encoded=enc;
 assign wrong=(q<{n}) && (({transition}!=enc_next) || ({ch}!=sel) ||
      (take!=sel) || (future!=ref_next));
endmodule
"""
        put(d/'certify.sv',code)
        put(d/'test.ys','read_verilog -sv certify.sv\nprep -top certify -flatten\nmemory_map\nopt\nsat -verify -prove wrong 0 -show-inputs\n')
        log=cmd(d,'yosys',['yosys','test.ys'])
        assert 'no model found: SUCCESS' in log
        results.append(dict(key=key,states=n,mask_count=16,cases=16*n,result='UNSAT',spec=sha(root/key[0]/'learn/spec.json'),link=sha(a/'link.sv'),observer=sha(a/'observer.sv')))
    rows(root/'proof/relations.csv',results)
    print('Checked legal states and masks',sum(r['cases'] for r in results))
    return results
