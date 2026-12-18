from discover import *
from synth import synth,cells
def observer(h):
    # Direct table decoder, separate from sum-of-products RTL. The monitor uses
    # transaction payloads, not cache entries or the implementation's state.
    table=[]
    for j,v in enumerate(h['out']):
        table.append(f"    {j}: begin take={v}; future=(wm==0)?{h['R'][j]}:(wm==15)?{h['F'][j]}:{h['P'][j]}; end")
    return """module observer(input clk,rstn,load,input [6:0] index,input [31:0] word,
 input req,ack,input [31:0] addr,wd,input [3:0] wm,input [31:0] data,output [31:0] expected,output error);
 reg [1:0] mode[0:127];
 reg [31:0] ram[0:127],view[0:127];
 wire [6:0] k=addr[8:2];
 reg take;reg [1:0] future;
 always @* begin
   take=0;future=0;
   case(mode[k])
"""+'\n'.join(table)+"""
   endcase
 end
 assign expected=take?view[k]:ram[k];
 wire compare=rstn && req && ack && wm==0;
 assign error=compare && (expected!=data);
 integer j;
 always @(posedge clk)begin
  if(!rstn && load)begin mode[index]<=0;ram[index]<=word;end
  if(rstn && req && ack)begin
    mode[k]<=future;
    if(wm==0)view[k]<=expected;
    for(j=0;j<4;j=j+1)if(wm[j])ram[k][8*j+:8]<=wd[8*j+:8];
  end
 end
 always @(posedge clk)if(compare)begin
   P_READ: assert(!error) else $display("P_READ mismatch %08h %08h",data,expected);
 end
endmodule
"""
def simulate(d,r,a,word,enc='bin'):
    d.mkdir(parents=True,exist_ok=True)
    q,bus=probe(word);img=q['image']
    lines=[]
    def reset(v):
        x=bytes.fromhex(v)
        for k in range(128):lines.append(f"{k} 16 {int.from_bytes(x[4*k:4*k+4],'little'):08x}")
    reset(img)
    for k,m,v in q['events']:
        if k==-1:reset(v)
        else:lines.append(f'{k} {m} {v:08x}')
    put(d/'link.sv',synth(r,enc)[0]);put(d/'observer.sv',observer(a))
    put(d/'stream.txt','\n'.join(lines)+'\n')
    cmd(d,'compile',['iverilog','-g2012','-s','stream','-o','test.vvp','link.sv','observer.sv',BASE/'ip/actions.sv'])
    out=cmd(d,'read',['vvp','test.vvp'])
    rows=[l.split()for l in out.splitlines()if l.startswith('R ')]
    assert len(rows)==word.count('R')+word.count('X')
    for row in rows:
        assert int(row[7])==int(row[3]!=row[4])
    assert len([l for l in out.splitlines() if 'P_READ mismatch' in l])==sum(int(r[7])for r in rows)
    return rows
def abstract(h,word):
    _,bus=probe(word)
    return [bus[k] if k is not None else None for k in predict(h,word)]
def classify(spec,rtl,assertion,oracle):
    if spec==rtl==assertion==oracle:return 'consistent'
    if spec==rtl==assertion:return 'spec'
    if spec==assertion==oracle:return 'rtl'
    if spec==rtl==oracle:return 'assertion'
    return 'ambiguous'
def actual(d,model,triple,w):
    s,r,a=triple
    obs=simulate(d,r,a,w)
    ys=model.ask([probe(w)[0]])[0]
    assert len(obs)==len(ys)
    si=iter(abstract(s,w))
    samples=[]
    for row,y in zip(obs,ys):
        if int(row[2])!=45:continue
        z=[next(si),int(row[3],16),int(row[4],16),y]
        samples.append(dict(spec=z[0],rtl=z[1],monitor=z[2],oracle=z[3],alarm=int(row[7]),verdict=classify(*z)))
    dump(d/'measurements.json',samples)
    return next((r for r in samples if r['verdict']!='consistent'),samples[-1])
def repair(d,model,triple):
    # Diagnosis has no injection label, no clean RTL and no Golden Spec.
    s,r,a=triple
    d.mkdir(parents=True,exist_ok=True)
    dump(d/'received.json',triple)
    # Shortest word from product exploration. For consensus errors ask fresh
    # discriminating questions until an observation refutes the shared explanation.
    diff=[w for pair in [(s,r),(s,a),(r,a)] if (w:=shortest(*pair))]
    history=[]
    if diff:
        w=min(diff,key=len)
    else:
        labels={}
        for j in range(110):
            alt=solve(d,'challenge-'+str(j),labels,3,s)
            if alt is None:return dict(verdict='consistent',action='none',word='')
            w=shortest(s,alt)
            q=probe(w)[0];ans=model.ask([q])[0]
            history.append(dict(w=w,ans=ans))
            if abstract(s,w)!=[y for c,y in zip([c for c in w if c in 'XR'],ans) if c=='R']:break
            labels.update(teach(w,ans))
        else:raise RuntimeError('challenge budget exhausted')
        dump(d/'challenges.json',history)
    record=actual(d/'before',model,triple,w)
    cause=record['verdict']
    assert cause!='consistent',record
    if cause=='ambiguous':return dict(verdict=cause,action='abstain',word=w,feedback=record)
    if cause=='spec':
        # A new learning run, seeded with the disputed example, never the evaluation answer.
        corrected=discover(d/'relearn',model,0x12345600,w)
        s=r=a=corrected
    elif cause=='rtl':r=s
    else:a=s
    fixed=[s,r,a]
    dump(d/'revised.json',fixed)
    retest=actual(d/'after',model,fixed,w)
    assert retest['verdict']=='consistent' and not retest['alarm']
    if cause=='rtl':assert sha(d/'before/observer.sv')==sha(d/'after/observer.sv')
    if cause=='assertion':assert sha(d/'before/link.sv')==sha(d/'after/link.sv')
    return dict(verdict=cause,word=w,action='learn-and-recompile' if cause=='spec' else 'recompile-'+cause,feedback=record,after=retest)
def trials(root):
    H=[js(root/n/'learn/spec.json')for n in 'ABC']
    tasks=[]
    for j,h in enumerate(H):
        for j2 in range(3):
            if j2==j:continue
            alt=H[j2]
            tasks.extend([(j,'spec',[alt,alt,alt]),(j,'rtl',[h,alt,h]),(j,'assertion',[h,h,alt]),(j,'ambiguous',[h,alt,alt])])
    rng=random.Random(738);rng.shuffle(tasks)
    records=[]
    for index,(k,expected,triple) in enumerate(tasks):
        model=Target(BASE/'oracles'/('ABC'[k]+'.py'))
        d=root/'faults'/f't{index:02}'
        try:
            result=repair(d,model,triple)
            assert result['verdict']==expected
            if expected!='ambiguous':
                updated=js(d/'revised.json')
                for h in updated:assert shortest(h,H[k])==None
                assert sha(d/'after/link.sv')==sha(root/'flow/results'/('ABC'[k]+'bin')/'link.sv')
                assert sha(d/'after/observer.sv')==sha(root/'flow/results'/('ABC'[k]+'bin')/'observer.sv')
            v=result['feedback']
            records.append(dict(test=d.name,model='ABC'[k],injected=expected,diagnosis=result['verdict'],word=result['word'],
                **{f:f'{v[f]:08X}' for f in ['spec','rtl','monitor','oracle']},alarm=v['alarm'],action=result['action'],retest='held' if expected=='ambiguous' else 'passed'))
            dump(d/'report.json',result)
            print('case',records[-1],flush=True)
            rows(root/'attribution.csv',records)
        finally:model.close()
    return records
