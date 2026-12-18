import {read,ungz,sum,seq,hash,json} from './common.mjs'
import assert from 'node:assert/strict'
const lib=read('lab/Nangate45.lib')
assert.equal(hash(lib),'8d540a4d4cf6d09d27c87ad067857a9c0c2eeb023ab7a56e058cd3113db4e9b1')
function blocks(s,type){
 const items=[]
 const pat=new RegExp('(?:^|\\n)\\s*'+type+'\\s*\\(([^)]*)\\)\\s*\\{','g')
 let a
 while((a=pat.exec(s))!==null){
  let depth=1,i=pat.lastIndex
  while(depth>0&&i<s.length){
   if(s[i]==='{')depth++
   if(s[i]==='}')depth--
   i++
  }
  assert(!depth)
  items.push({id:a[1].trim(),body:s.slice(pat.lastIndex,i-1)})
  pat.lastIndex=i
 }
 return items
}
const attr=(s,name)=>s.match(new RegExp('\\b'+name+'\\s*:\\s*([^;]+);'))?.[1].replaceAll('"','').trim()
const nums=(s,key)=>{
 const vals=s.match(new RegExp('\\b'+key+'\\s*\\(([^)]*)\\)'))?.[1]??''
 return (vals.match(/[-+]?(?:[0-9]+\.?[0-9]*|\.[0-9]+)(?:[eE][-+]?[0-9]+)?/g)??[]).map(Number)
}
function lut(s,key){
 const block=blocks(s,key)[0]
 if(!block)return null
 const a=nums(block.body,'index_1'),b=nums(block.body,'index_2'),v=nums(block.body,'values')
 if(!a.length&&v.length===1)return {a:[0,1],b:[],v:[v[0],v[0]]}
 assert(a.length>0&&v.length===a.length*Math.max(b.length,1),key+' '+[a.length,b.length,v.length]+' '+block.body.slice(0,240))
 return {a,b,v}
}
function point(arr,x){
 if(!arr.length)return [0,0]
 let i=0
 while(i+2<arr.length&&x>arr[i+1])i++
 return [i,Math.max(0,Math.min(1,(x-arr[i])/(arr[i+1]-arr[i])))]
}
export function value(lut,x,y){
 if(!lut)return 0
 const {a,b,v}=lut,[i,u]=point(a,x),[j,w]=point(b,y)
 if(!b.length)return v[i]*(1-u)+v[i+1]*u
 const at=k=>v[k*b.length+j]*(1-w)+v[k*b.length+j+1]*w
 return at(i)*(1-u)+at(i+1)*u
}
const parts=Object.fromEntries(blocks(lib,'cell').map(x=>[x.id,x.body])),cache=new Map()
function info(id){
 if(cache.has(id))return cache.get(id)
 const s=parts[id];assert(s,id)
 const pins={}
 for(const {id:p,body:z} of blocks(s,'pin')){
  const arcs=[]
  for(const a of blocks(z,'timing')){
   const t=a.body,type=attr(t,'timing_type')||'combinational'
   if(!['rising_edge','combinational','setup_rising'].includes(type))continue
   arcs.push({pin:attr(t,'related_pin'),type,sense:attr(t,'timing_sense'),time:['fall','rise'].map(k=>lut(t,'cell_'+k)),slew:['fall','rise'].map(k=>lut(t,k+'_transition')),setup:['fall','rise'].map(k=>lut(t,k+'_constraint'))})
  }
  const power=blocks(z,'internal_power').map(a=>{
   const t=a.body
   return {related:attr(t,'related_pin'),when:attr(t,'when')??'',p:[lut(t,'fall_power'),lut(t,'rise_power')]}
  })
  pins[p]={dir:attr(z,'direction'),cap:+(attr(z,'capacitance')||0),fn:attr(z,'function'),limit:+(attr(z,'max_capacitance')||1e9),arcs,power}
 }
 const a={id,pins,area:+attr(s,'area'),leak:+attr(s,'cell_leakage_power'),reg:id.startsWith('DFF')}
 assert(Number.isFinite(a.area+a.leak))
 cache.set(id,a);return a
}
export const topo=(top,key)=>{
 const mod=JSON.parse(ungz('out/'+top+'-'+key+'.json'))
 const port=Object.fromEntries(Object.entries(mod.ports).map(([k,p])=>[k,p.bits]))
 const cells=Object.values(mod.cells).filter(c=>!c.type.includes('scopeinfo')).map(c=>{
  const lib=info(c.type),nets={},inputs=[],outputs=[]
  for(const [p,[n]] of Object.entries(c.connections)){
   assert(lib.pins[p],lib.id+'/'+p)
   assert(Number.isInteger(n)||n==='1'||n==='0')
   nets[p]=n
   if(lib.pins[p].dir==='input')inputs.push(p);else outputs.push(p)
  }
  return {lib,nets,inputs,outputs}
 })
 const size=cells.reduce((m,c)=>Math.max(m,...Object.values(c.nets).filter(Number.isInteger)),0)+1
 const load=new Float64Array(size),pins=new Set(),portsOut=new Set(),driver=new Map()
 for(const p of Object.values(mod.ports))for(let n of p.bits)if(Number.isInteger(n)){
  if(p.direction==='input')pins.add(n)
  else{load[n]+=5;portsOut.add(n)}
 }
 const regs=cells.filter(c=>c.lib.reg),clock=port.clk[0]
 for(const c of cells){
  if(c.lib.reg)assert(c.nets.CK===clock)
  for(const i of c.inputs)if(typeof c.nets[i]==='number')load[c.nets[i]]+=c.lib.pins[i].cap
  for(const o of c.outputs){assert(!driver.has(c.nets[o]));driver.set(c.nets[o],c)}
 }
 const seen=new Set(pins),nodes=[]
 for(const r of regs)for(const o of r.outputs)seen.add(r.nets[o])
 const walk=n=>{
  if(typeof n==='string'||seen.has(n))return
  const c=driver.get(n);assert(c,'driver '+n)
  for(const pin of c.inputs)walk(c.nets[pin])
  assert(c.outputs.length===1)
  seen.add(n);nodes.push(c)
 }
 for(const n of driver.keys())walk(n)
 assert.equal(cells.length,regs.length+nodes.length)
 const log=read('out/'+top+'-'+key+'.log')
 const rawArea=sum(cells.map(c=>c.lib.area)),abcArea=Number(log.match(/Chip area for module [^:]+:\s*([\d.]+)/)[1])
 assert(Math.abs(rawArea-abcArea)<.001)
 // Common guardband for the base case and the +2 fF sensitivity test.
 const edits=[]
 const rawCap=[...driver].filter(([n,c])=>load[n]>c.lib.pins[c.outputs.find(p=>c.nets[p]===n)].limit).length
 for(const c of nodes.slice().reverse()){
  const p=c.outputs[0],n=c.nets[p]
  if(load[n]+2<=c.lib.pins[p].limit)continue
  const old=c.lib,match=old.id.match(/^(.*_X)(\d+)$/)
  const next=[2,4,8,16,32].map(v=>match[1]+v).filter(id=>parts[id]).map(info).find(z=>z.pins[p].limit>=load[n]+2)
  if(!next)continue; assert(next.pins[p].fn===old.pins[p].fn,old.id)
  for(const pin of c.inputs)if(typeof c.nets[pin]==='number')load[c.nets[pin]]+=next.pins[pin].cap-old.pins[pin].cap
  edits.push({n,from:old.id,to:next.id,fanout:load[n]})
  c.lib=next
 }
 const area=sum(cells.map(c=>c.lib.area))
 const abcPs=+log.match(/Delay =\s*([\d.]+) ps/)[1]
 return {top,key,port,load,pins,portsOut,driver,size,nodes,regs,cells,clock,rawArea,rawCap,edits,area,abcPs,leak:sum(cells.map(c=>c.lib.leak))}
}

