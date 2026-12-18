import fs from 'node:fs'
import {createHash} from 'node:crypto'
import {gzipSync,gunzipSync} from 'node:zlib'
export const bytes=f=>fs.readFileSync(f),read=f=>bytes(f).toString(),json=f=>JSON.parse(read(f)),seq=(n,f=i=>i)=>Array.from({length:n},(_,i)=>f(i)),sum=a=>a.reduce((a,b)=>a+b,0)
export const save=(f,v)=>fs.writeFileSync(f,typeof v==='string'||Buffer.isBuffer(v)?v:JSON.stringify(v)+'\n'),hash=s=>createHash('sha256').update(s).digest('hex')
export const gz=(f,s)=>save(f+'.gz',gzipSync(s)),ungz=f=>gunzipSync(bytes(f+'.gz')).toString(),digest=names=>Object.fromEntries(names.map(f=>[f,hash(bytes(f))]))
