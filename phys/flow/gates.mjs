function exportSized(net){
 const stem='out/'+net.top+'-'+net.key
 const ports=JSON.parse(ungz(stem+'.json')).ports
 const decl=Object.entries(ports).map(([p,v])=>v.direction+' wire '+(v.bits.length>1?'['+(v.bits.length-1)+':0] ':'')+p)
 const lines=['module '+net.top+'('+decl.join(', ')+');','wire ['+(net.size-1)+':0] n;']
 const id=n=>typeof n==='number'?'n['+n+']':"1'b"+n
 for(const [k,v] of Object.entries(ports))for(const [i,n] of v.bits.entries()){
  const name=k+(v.bits.length===1?'':'['+i+']')
  lines.push('assign '+(v.direction==='input'?id(n)+' = '+name:name+' = '+id(n))+';')
 }
 for(const [i,c] of net.cells.entries()){
  const ports=Object.entries(c.nets).map(([p,n])=>'.'+p+'('+id(n)+')')
  lines.push(c.lib.id+' g'+i+' ('+ports.join(', ')+');')
 }
 save(stem+'.sized.v',lines.concat(['endmodule','']).join('\n'))
}
function compileGateSim(net){
 const {nodes,regs,port,size}=net
 const lines=[]
 const ref=n=>typeof n==='number'?'s['+n+']':n==='1'?'(-1)':'0'
 for(const c of nodes){
  const key=c.outputs[0],fn=c.lib.pins[key].fn
  assert(/^[A-Z0-9&^|!() ]+$/.test(fn))
  const expr=fn.replaceAll('!','~').replace(/[A-Z][A-Z0-9]*/g,p=>{assert(c.inputs.includes(p));return ref(c.nets[p])})
  lines.push(ref(c.nets[key])+'='+expr+';')
 }
 const updates=[],commit=[]
 regs.forEach(({nets:n},i)=>{
  let expr=ref(n.D)
  if(n.RN)expr='('+expr+'&'+ref(n.RN)+')'
  if(n.SN)expr='('+expr+'|~'+ref(n.SN)+')'
  updates.push('q['+i+']='+expr+';')
  assert(n.Q || n.QN,'unconnected register outputs')
  commit.push((n.Q?ref(n.Q)+'=q['+i+'];':'')+(n.QN?ref(n.QN)+'=~q['+i+'];':''))
 })
 const functions=[]
 for(const statements of [lines,updates,commit]){
  functions.push(seq(Math.ceil(statements.length/300),i=>new Function('s','q',statements.slice(i*300,(i+1)*300).join('\n'))))
 }
 return (s,q,k)=>{for(const f of functions[k])f(s,q)}
}
function count(x){x-=x>>>1&0x55555555;x=(x&0x33333333)+(x>>>2&0x33333333);return ((x+(x>>>4)&0xf0f0f0f)*0x1010101)>>>24}
export {compileGateSim,count,exportSized}
import {save,seq,ungz} from './common.mjs'
import assert from 'node:assert/strict'
