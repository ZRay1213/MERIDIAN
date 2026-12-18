import fs from 'node:fs'
import {createHash} from 'node:crypto'
import {gunzipSync,gzipSync} from 'node:zlib'
export const load=f=>fs.readFileSync(f),read=f=>load(f).toString(),save=(f,x)=>fs.writeFileSync(f,x),write=(f,o)=>save(f,JSON.stringify(o,null,2)+'\n'),json=f=>JSON.parse(read(f)),hash=x=>createHash('sha256').update(x).digest('hex'),gz=(f,x)=>save(f,gzipSync(x)),gun=f=>gunzipSync(load(f)).toString()
export const lib=()=>load('lab/Nangate45.lib')
export function csv(k,rows){
 const head=Object.keys(rows[0])
 const q=a=>/[,"\n]/.test(String(a))?'"'+String(a).replaceAll('"','""')+'"':a
 save('out/'+k+'.csv',[head,...rows.map(r=>head.map(h=>q(r[h]??'')))].map(x=>x.join(',')).join('\n')+'\n')
 write('out/'+k+'.json',rows)
}
export const round=(x,n=5)=>Number(x.toFixed(n))
