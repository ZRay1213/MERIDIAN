from frontend import *
from discover import discover,holdout
from diagnose import observer
from formal import bmc
from certify import combinational
from mul_observer import monitor,validate
def simulation(r,key,h,arch,batch,transform=None):
    d=r/'flow/results'/key
    link,soc=design(h,arch)
    if transform is not None:
        soc=transform(soc)
    put(d/'soc.sv',soc);put(d/'link.sv',link);put(d/'observer.sv',observer(h))
    put(d/'images.hex',''.join(f'{v:08x}\n' for t in batch for v in t['words']))
    tb=(BASE/'ip/regression.sv').read_text().replace('0:4095','0:'+str(128*len(batch)-1)).replace('j<32','j<'+str(len(batch))).replace('t>500','t>50000')
    tb=tb.replace('integer j,i,t;',"""wire [31:0] expected; wire error;
 observer obs(clk,rstn,load,index,word,dut.valid,dut.ready,dut.addr,dut.wd,dut.wm,dut.data,expected,error);
 integer j,i,t,reads,mults;
 always @(posedge clk) if(!rstn)begin reads<=0;mults<=0;end
 else begin
   if(error!==0)$fatal(1,"read divergence");
   if(dut.ready && dut.valid && dut.wm==0)reads<=reads+1;
   if(dut.core.mul && dut.core.done) begin
    if(dut.core.rs1!={{24{dut.core.rs1[7]}},dut.core.rs1[7:0]} || dut.core.rs2!={{24{dut.core.rs2[7]}},dut.core.rs2[7:0]})$fatal(1,"MUL domain");
    if(dut.core.result !== (dut.core.rs1*dut.core.rs2))$fatal(1,"bad MUL");
    mults<=mults+1;
   end
   if(done)$display("EVENTS %0d %0d %0d",j,reads,mults);
 end""")
    put(d/'tb.sv',monitor(tb,arch))
    cmd(d,'build',['iverilog','-g2012','-s','tb','-o','sim.vvp','soc.sv','observer.sv','tb.sv'])
    log=cmd(d,'rtl',['vvp','sim.vvp'],limit=480)
    validate(log,batch)
    got=re.findall(r'COMMIT (\d+) (\d+) (\w+)',log)
    events={int(i):(int(a),int(b)) for i,a,b in re.findall(r'EVENTS (\d+) (\d+) (\d+)',log)}
    check(len(got)==len(events)==len(batch),'incomplete output')
    for t,(i,tm,v) in zip(batch,got):
        reads,muls=events[int(i)]
        check(t['id']==int(i) and int(v,16)==t['gold']&0xffffffff and t['n']==muls and reads>=2*muls,'RTL discrepancy '+str(i))
        t.update(cycles=int(tm),reads=reads,muls=muls,actual=int(v,16)-(1<<32 if int(v,16)>=2**31 else 0))
    dump(d/'batch.json',batch)
    rows(d/'commits.csv',[{k:v for k,v in t.items() if k not in ('a','b','words')} for t in batch])
    print('RTL',key,len(batch),sum(t['cycles']for t in batch),flush=True)
def prepare(r,j,model,arch,transform=None):
    a=js(j);batch,shapes=lower_tasks(a,arch);dump(r/'input.json',a)
    seed=batch[0]['words'][80]&0xffffff00
    d=r/model/'learn'
    m=Target(BASE/'oracles'/(model+'.py'))
    try:
        h=discover(d,m,seed)
        n=holdout(d,h,m)
    finally:m.close()
    key=model+'bin'
    shutil.copytree(BASE/'flow',r/'flow');shutil.copyfile(BASE/'util.mjs',r/'util.mjs')
    dump(r/'flow/keys.json',[key])
    dump(r/'spec.json',dict(memory=h,encoding='bin',backend=arch,queries=len(js(d/'queries.json')),history_checks=n,
         supplied={'lhs':'signed int8','rhs':'signed int8','out':'signed int32','tiles':'1..128 MACs per reset' if arch=='ibex' else '1..192 MACs per reset','bus':'private 512B RAM, no concurrency','clock':'one domain, synchronous inputs','firmware':'LB LB MUL ADD, store at 96'},shapes=shapes))
    simulation(r,key,h,arch,batch,transform)
    for s in shapes:
        w=s['shape'][1];nums=[t['actual'] for t in batch[s['first']:s['first']+s['count']]]
        s['values']=[nums[i:i+w] for i in range(0,len(nums),w)]
    dump(r/'outputs.json',shapes)
    return key
def mapping(r,k):
    f=r/'flow'
    cmd(f,'check',['node','fetch.mjs','--offline'])
    cmd(f,'map',['node','map.mjs',k])
    cmd(f,'sta',['node','eval.mjs',k],limit=900)
    a=js(f/'out'/(k+'.json'))
    check(a['gateMatches']==len(js(f/'results'/k/'batch.json')) and a['miss']==a['overCap']==0,'gate or SAIF')
    return a
