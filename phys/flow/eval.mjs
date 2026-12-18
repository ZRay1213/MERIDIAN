import {compileGateSim,count,exportSized} from './gates.mjs'
import {read,save,assert,sha,load,csv,fs} from '../util.mjs'

import {analyze,trace} from './sta-flow.mjs'
import {gz} from './base.mjs'
import {topo} from './cells.mjs'
const top='meridian_soc',period=5,rtl='results/'
let ts
function activity(net,gold,all){
 const {port,regs,size,clock}=net,sim=compileGateSim(net)
 const s=new Int32Array(size),prev=new Int32Array(size),q=new Int32Array(regs.length)
 const high=new Float64Array(size),toggle=new Float64Array(size)
 let total=0
 for(let start=0;start<all.length;start+=32){
 ts=all.slice(start,start+32)
 s.fill(0);q.fill(0);prev.fill(0)
 const rom=ts.map(t=>t.words)
 let mask=(ts.length===32?-1:(1<<ts.length)-1)
 for(const r of regs)if(r.nets.QN)s[r.nets.QN]=-1
 const bit=(n,j)=>typeof n==='number'?s[n]>>>j&1:+n
 for(let t=-127;t<50000 && mask;t++){
  s[port.rstn[0]]=t>0?-1:0;s[port.load[0]]=t>0?0:-1
  for(let i=0;i<7;i++)s[port.index[i]]=t<=0&&((t+127)>>>i&1)?-1:0
  for(let i=0;i<32;i++){
   let v=0
   if(t<=0)for(let j=0;j<ts.length;j++)v|=(rom[j][t+127]>>>i&1)<<j
   s[port.word[i]]=v
  }
  sim(s,q,0)
  if(t>0){
   total+=count(mask)
   for(let n=2;n<size;n++){
    high[n]+=count(s[n]&mask)
    if(t>1)toggle[n]+=count((s[n]^prev[n])&mask)
   }
   prev.set(s)
   assert.equal(s[port.trap[0]]&mask,0,'trap at '+t)
   const done=mask&s[port.done[0]]
   for(let j=0;j<ts.length;j++)if(done>>>j&1){
    const z=port.result.reduce((v,n,i)=>v|(bit(n,j)<<i),0)
    assert.deepEqual([t,z],[gold[start+j],ts[j].gold],'gate lane '+j+' '+[t,z,gold[start+j],ts[j].gold])
   }
   mask&=~done
  }
  sim(s,q,1);sim(s,q,2)
 }
 assert.equal(mask,0,'timeout')
 }
 const vars=[]
 for(let n=2;n<size;n++)vars.push(['n\\['+n+'\\]',n===clock?total/2:high[n],n===clock?2*total:toggle[n]])
 return {saif:trace(top,total,1000*period,vars),total}
}
for(const k of process.argv.slice(2)){
 const dir=rtl+k+'/',stem='out/'+top+'-'+k
 ts=load(dir+'batch.json')
 assert(ts.length>0)
 assert.equal(sha(dir+'soc.sv'),read(stem+'.sha'))
 const gold=ts.map(t=>t.cycles)
 const net=topo(top,k)
 exportSized(net)
 const {saif,total}=activity(net,gold,ts)
 gz('out/'+k+'.saif.gz',saif)
 console.log(k,'gate pass',total)
 const [sta]=await analyze(k,top,'rstn',read(stem+'.sized.v'),{batch:saif},period)
 const over=[...net.driver].filter(([n,c])=>net.load[n]>c.lib.pins[c.outputs.find(p=>c.nets[p]===n)].limit).length
 const row={...sta,regs:net.regs.length,comb:net.nodes.length,resized:net.edits.length,overCap:over,area:+net.area.toFixed(3),gateMatches:gold.length,cycles:total,us:period*total/1000,nJ:+(period*total*sta.mw/1000).toFixed(3)}
 save('out/'+k+'.json',row);console.log(row)
}
