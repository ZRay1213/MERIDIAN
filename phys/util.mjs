import fs from 'node:fs'
import path from 'node:path'
import {fileURLToPath} from 'node:url'
import {execFileSync} from 'node:child_process'
import {createHash} from 'node:crypto'
import assert from 'node:assert/strict'
export {fs,path,assert}
export const ROOT=path.dirname(fileURLToPath(import.meta.url))
export const lib=f=>path.join(ROOT,'lib',f)
export const read=f=>fs.readFileSync(f,'utf8'), load=f=>JSON.parse(read(f))
export const hash=x=>createHash('sha256').update(x).digest('hex'), sha=f=>hash(fs.readFileSync(f))
export const mkdir=d=>fs.mkdirSync(d,{recursive:true})
export function save(f,x){mkdir(path.dirname(f)); fs.writeFileSync(f,typeof x==='string'||Buffer.isBuffer(x)?x:JSON.stringify(x,null,2)+'\n')}
export const seq=(n,f=i=>i)=>Array.from({length:n},(_,i)=>f(i))
export const hex=x=>(x>>>0).toString(16).padStart(8,'0')
export const sum=a=>a.reduce((a,b)=>a+b,0)
export const byte=i=>(i<<24)>>24
export function here(dir,fn){const old=process.cwd();try{process.chdir(dir);return fn()}finally{process.chdir(old)}}
export function run(dir,prog,args){
 try{return execFileSync(prog,args,{cwd:dir,encoding:'utf8',timeout:240000,maxBuffer:64*1024*1024,stdio:['ignore','pipe','pipe']})}
 catch(e){throw Error([dir,prog,e.message,e.stdout?.slice(-800),e.stderr?.slice(-800)].join('\n'))}
}
export function sim(dir,top,files){
 run(dir,'iverilog',['-g2012','-s',top,'-o','run.vvp',...files])
 return run(dir,'vvp',['run.vvp'])
}
export const csv=(f,rows)=>save(f,[Object.keys(rows[0]),...rows.map(Object.values)].map(r=>r.join(',')).join('\n')+'\n')
export function checkTasks(ts){
 assert(Array.isArray(ts)&&ts.length>0)
 for(const t of ts){
  assert(Number.isInteger(t.n)&&t.n>0&&t.n<=250)
  for(const a of [t.act,t.coeff])assert(Array.isArray(a)&&a.length===t.n&&a.every(x=>Number.isInteger(x)&&x>=-128&&x<=127))
  const z=sum(t.act.map((x,i)=>x*t.coeff[i]))
  if(t.gold!==undefined)assert.equal(t.gold,z)
  t.gold=z
 }
 return ts
}
