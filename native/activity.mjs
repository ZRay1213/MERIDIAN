import fs from 'node:fs'
import assert from 'node:assert/strict'
import {compileGateSim,count} from '../phys/flow/gates.mjs'
function trace(top,cycles,periodPs,vars){
 const lines=['(SAIFILE','(SAIFVERSION "2.0")','(DIRECTION "backward")','(DESIGN "'+top+'")','(DIVIDER /)','(TIMESCALE 1 ps)','(DURATION '+cycles*periodPs+')','(INSTANCE dut','(NET']
 for(const [name,high,tc] of vars){
  assert(high>=0&&high<=cycles&&tc>=0)
  lines.push('('+name+' (T0 '+Math.round((cycles-high)*periodPs)+')(T1 '+Math.round(high*periodPs)+')(TX 0)(TZ 0)(TC '+tc+')(IG 0))')
 }
 return lines.join('\n')+'\n)))\n'
}
const arg=process.argv[2], d=process.argv[5] ? process.argv[5]+'/' : arg+'/result/'
const get=f=>fs.readFileSync(f,'utf8')
const programRoot=process.argv[3]||(arg.split('/').includes('full')?'../unified-mixed':'rebuild')
const filename=process.argv[4]||'final.v'
assert(['grt.v','final.v'].includes(filename))
const batch=JSON.parse(get(programRoot+'/flow/results/Abin/batch.json'))
assert(batch.length>0)
const lib=get('../phys/flow/lab/Nangate45.lib'), netlist=get(d+filename).replaceAll('\\','')
const libs={},drivers=new Map(),names=['',''],index=new Map(),regs=[],nodes=[],clock=new Set()
const num=n=>{if(!index.has(n)){index.set(n,names.length);names.push(n)}return index.get(n)}
const pins=(k,length=1)=>Array.from({length},(_,i)=>num(length===1?k:k+'['+i+']'))
const clk=num('clk'),rst=num('rstn'),load=num('load'),ix=pins('index',7),word=pins('word',32),result=pins('result',32),done=num('done'),trap=num('trap')
clock.add(clk)
for(const block of lib.split(/\n  cell \(/).slice(1)){
 const id=block.split(')')[0]
 const obj={id,pins:{}}
 for(const p of block.split(/\n\s*pin \(/).slice(1)){
   const name=p.split(')')[0]
   obj.pins[name]={fn:p.match(/\bfunction\s*:\s*"([^"]+)"/)?.[1],dir:p.match(/\bdirection\s*:\s*(\w+)/)?.[1]}
 }
 libs[id]=obj
}
const roots=new Set([clk,rst,load,...ix,...word])
for(const [,id,inst,body] of netlist.matchAll(/^\s*(\w+)\s+(\S+)\s*\(([^;]*)\)\s*;/gm)){
 if(id==='module'||id.startsWith('FILLCELL')) continue
 const lib=libs[id],cell={lib,nets:{},inputs:[],outputs:[],inst}
 assert(lib,id)
 for(const [,name,expr] of body.matchAll(/\.(\w+)\s*\(([^)]*)\)/g)){
    const nameRef=expr.trim().replace(/\s+\[/g,'[')
    if(!nameRef)continue
    const n=num(nameRef)
    cell.nets[name]=n
    if(lib.pins[name].dir==='input')cell.inputs.push(name)
    else {assert.equal(lib.pins[name].dir,'output');cell.outputs.push(name)}
 }
 if(id.startsWith('DFF')){
    assert(/^DFF(?:R|S|RS)?_X/.test(id)&&cell.nets.D&&cell.nets.CK)
    assert(cell.nets.Q||cell.nets.QN)
    regs.push(cell)
    for(const q of cell.outputs)roots.add(cell.nets[q])
 } else if(cell.outputs.length===1){
    let n=cell.nets[cell.outputs[0]]
    assert(!drivers.has(n));drivers.set(n,cell)
 } else assert.equal(cell.outputs.length,0)
}
// OpenROAD emits direct output aliases for ports such as result[0].
let aliases=0
for(const [,lhs,rhs] of netlist.matchAll(/^\s*assign\s+([\w$]+(?:\s*\[\d+\])?)\s*=\s*([\w$]+(?:\s*\[\d+\])?)\s*;/gm)){
 const a=num(lhs.replaceAll(' ','')),b=num(rhs.replaceAll(' ',''))
 assert(!drivers.has(a)&&!roots.has(a))
 drivers.set(a,{lib:{id:'BUF_ALIAS',pins:{Z:{fn:'A'}}},nets:{A:b,Z:a},inputs:['A'],outputs:['Z']})
 aliases++
}
assert.equal(aliases,(netlist.match(/^\s*assign\b/gm)||[]).length)
const stack=new Set(),invertedClock=new Set()
function visit(n){
 if(roots.has(n))return
 assert(!stack.has(n),'logic cycle');stack.add(n)
 const c=drivers.get(n)
 assert(c,names[n])
 const ins=c.inputs.map(k=>c.nets[k])
 ins.forEach(visit)
 if(ins.some(m=>clock.has(m))){
   const fn=c.lib.pins[c.outputs[0]].fn.replace(/[()\s]/g,'')
   const inv=/^INV_X/.test(c.lib.id)&&fn==='!'+c.inputs[0]
   assert(ins.length===1&&(inv||(/BUF/.test(c.lib.id)&&fn===c.inputs[0])),c.lib.id+' '+fn)
   if(inv!==invertedClock.has(ins[0]))invertedClock.add(n)
   clock.add(n)
 }
 nodes.push(c);roots.add(n);stack.delete(n)
}
for(let n=2;n<names.length;n++)visit(n)
for(const r of regs)assert(clock.has(r.nets.CK)&&!invertedClock.has(r.nets.CK),'unexpected clock phase')
const size=names.length,sim=compileGateSim({nodes,regs,size})
const s=new Int32Array(size),prev=new Int32Array(size),q=new Int32Array(regs.length)
const high=new Float64Array(size),toggle=new Float64Array(size)
let total=0,seen=0
const commits=[]
for(let offset=0;offset<batch.length;offset+=32){
const chunk=batch.slice(offset,offset+32)
let mask=chunk.length===32?-1:(1<<chunk.length)-1
s.fill(0);q.fill(0);prev.fill(0)
for(const r of regs)if(r.nets.QN)s[r.nets.QN]=-1
for(let t=-127;t<50000 && mask;t++){
 s[rst]=t>0?-1:0;s[load]=t>0?0:-1
 for(let i=0;i<7;i++)s[ix[i]]=t<=0&&((t+127)>>i&1)?-1:0
 for(let i=0;i<32;i++){
    let v=0
    if(t<=0)for(let j=0;j<chunk.length;j++)v|=(chunk[j].words[t+127]>>>i&1)<<j
    s[word[i]]=v
 }
 sim(s,q,0)
 if(t>0){
   total+=count(mask)
   for(let n=2;n<size;n++){
    high[n]+=count(s[n]&mask)
    if(t>1)toggle[n]+=count((s[n]^prev[n])&mask)
   }
   prev.set(s)
   assert.equal(s[trap]&mask,0,'trap '+t)
   const retired=mask&s[done]
   for(let j=0;j<chunk.length;j++)if(retired>>>j&1){
      const z=result.reduce((x,n,i)=>x|((s[n]>>>j&1)<<i),0)
      assert.deepEqual([t,z],[chunk[j].cycles,chunk[j].gold])
      commits.push({index:offset+j,cycle:t,value:z});seen++
   }
   mask&=~retired
 }
 sim(s,q,1);sim(s,q,2)
}
assert.equal(mask,0)
}
assert.equal(seen,batch.length)
assert.equal(total,batch.reduce((a,x)=>a+x.cycles,0))
const vars=[]
for(let n=2;n<size;n++)vars.push([names[n].replace(/[[\]]/g,m=>'\\'+m),clock.has(n)?total/2:high[n],clock.has(n)?2*total:toggle[n]])
if(filename==='final.v')fs.writeFileSync(d+'post.saif',trace('meridian_soc',total,5000,vars))
const rec={netlist:filename,aliases,cycles:total,outputs:seen,nets:size-2,clocks:clock.size,regs:regs.length,logic:nodes.length}
fs.writeFileSync(d+'activity.json',JSON.stringify(rec))
fs.writeFileSync(d+'commits.json',JSON.stringify(commits.sort((a,b)=>a.index-b.index),null,2))
console.log(rec)
