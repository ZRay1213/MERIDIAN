from common import *
def cells(h,enc):
    n=len(h['out']);w=max(1,(n-1).bit_length()) if enc=='bin' else n
    codes=[1<<i if enc=='hot' else i for i in range(n)]
    lit=lambda x:f"{w}'d{codes[x]}"
    Q=f'[{w-1}:0]'
    choices=[f'(s=={lit(k)})' for k,v in enumerate(h['out']) if v]
    # Technology-independent sum of products over state and accepted action.
    gates=[]
    for col in range(w):
        terms=[]
        for op in 'RPF':
            active={'R':'(m==0)','P':'(m!=0 && m!=15)','F':'(m==15)'}[op]
            ss=[f'(s=={lit(k)})' for k,v in enumerate(h[op]) if codes[v]>>col&1]
            if ss:terms.append('('+active+' && ('+' || '.join(ss)+'))')
        gates.append('   nxt['+str(col)+']=' + (' || '.join(terms) or "1'b0")+';')
    sel=' || '.join(choices) or "1'b0"
    return f"""function automatic {Q} nxt(input {Q} s,input [3:0] m);
 begin
{chr(10).join(gates)}
 end
endfunction
function automatic pick(input {Q} s);
 begin pick={sel};end
endfunction
""",Q,lit(0),codes
def synth(h,enc,arch='mul8'):
    assert enc in ['bin','hot']
    n=len(h['out'])
    assert h['L']==[0]*n and h['X']==list(range(n))
    logic,Q,initial,codes=cells(h,enc)
    core='assign data=LINE==0 ? rdata : cache[lookup];'
    if any(h['out']):
        core=logic+f"""
 reg {Q} states[0:127];
 reg [31:0] last_read[0:127];
 wire {Q} q=states[key];
 wire [31:0] phys=LINE==0 ? rdata : cache[lookup];
 assign data=pick(q) ? last_read[key] : phys;
 integer z;
 always @(posedge clk) begin
  if(!rstn) begin
   for(z=0;z<128;z=z+1) states[z]<={initial};
  end else if(valid && ready) begin
   states[key]<=nxt(q,wm);
   if(wm==0) last_read[key]<=data;
  end
 end"""
    link=(BASE/'ip/fabric.sv.in').read_text().replace('@DATAPATH@',core)
    template = BASE/'ip/ibex_system.sv.in' if arch=='ibex' else BASE/'ip/system.sv.in'
    return link,template.read_text().replace('@LINK@',link)
def batch(d,model,training):
    samples=[];requests=[]
    for j in range(32):
        t=training[2*j]
        w=int.from_bytes(bytes(t['b'][0:4]),'little')
        x=t['a'][j%len(t['a'])];xx=x-256 if x>=128 else x
        warm=(j%4)!=3;repeat=(j%4)==1;full=j%4==2
        rom=[0x0b400513,0x06000613,0x00052e03 if warm else 0xffc52e03,((xx<<20)|0x293)&0xffffffff,0x00500313,0x026283b3,0x007500a3]
        payload=((xx*5)&255)*0x01010101
        ev=[[45 if warm else 44,0,0],[45,2,payload]]
        if full:rom+=[0x00752023];ev.append([45,15,(xx*5)&0xffffffff])
        rom+=[0x00052e03];ev.append([45,0,0])
        if repeat:rom+=[0x00052e03];ev.append([45,0,0])
        rom+=[0x01c62023,0x00100073]
        img=rom+[0]*(128-len(rom));img[45]=w
        requests.append(dict(image=raw(w),events=ev))
        samples.append(dict(id=j,x=xx,w=w,case=['warm','repeat','full','neighbor'][j%4],words=img))
    gold=model.ask(requests)
    put(d/'images.hex',''.join(f'{v:08x}\n' for r in samples for v in r['words']))
    cmd(d,'iverilog',['iverilog','-g2012','-s','tb','-o','sim.vvp','soc.sv',BASE/'ip/regression.sv'])
    s=cmd(d,'rtl',['vvp','sim.vvp'])
    results=re.findall(r'^COMMIT (\d+) (\d+) (\w+)',s,re.M)
    assert len(results)==32
    for j,(r,(i,t,z))in enumerate(zip(samples,results)):
        assert int(i)==j and int(z,16)==gold[j][-1],(i,z,gold[j])
        reads=[int(x,16)for x in re.findall(r'^DATA '+str(j)+r' \d+ 0 (\w+)',s,re.M)]
        assert reads==(gold[j][1:] if j%4==3 else gold[j]),(j,reads,gold[j])
        r.update(cycles=int(t),gold=int(z,16)-(1<<32 if int(z,16)>=2**31 else 0),reads=reads)
    dump(d/'batch.json',samples)
    return sum(r['cycles'] for r in samples)
def lower(out,name,h,model,training):
    keys=[]
    for enc in ['bin','hot'] if len(h['out'])>1 else ['bin']:
        key=name+enc
        link,soc=synth(h,enc);d=out/'results'/key
        put(d/'link.sv',link);put(d/'soc.sv',soc)
        cycles=batch(d,model,training)
        print('RTL',key,cycles,flush=True)
        keys.append(key)
    return keys
def ppa(out,keys):
    cmd(out,'libraries',['node','fetch.mjs','--offline'])
    table=[]
    for key in keys:
        cmd(out,'map-'+key,['node','map.mjs',key])
        print('mapped',key,flush=True)
        cmd(out,'sta-'+key,['node','eval.mjs',key])
        stats=js(out/'out'/(key+'.json'))
        assert stats['gateMatches']==32 and stats['miss']==0 and stats['overCap']==0
        print(key,stats['area'],stats['mw'],stats['nJ'],flush=True)
        table.append(stats);rows(out/'ppa.csv',table)
    return table
