import {WASI,File,Directory,OpenFile,ConsoleStdout,PreopenDirectory} from '@bjorn3/browser_wasi_shim'
import fs from 'node:fs'
import {createHash} from 'node:crypto'
import assert from 'node:assert/strict'
function blob(path,h){
 const data=fs.readFileSync(path)
 assert.equal(createHash('sha256').update(data).digest('hex'),h,path)
 return data
}
const engine=await WebAssembly.compile(blob('lab/sta.wasm','5764528ee0edc21ea917928729efa04848f331342a9eadbc29f793d888b151ea'))
const tcl=JSON.parse(blob('lab/tcl-lib.json','9c83cb6e503ec95b009f27b4a82bce4853bd4f022c9932ca0ec8c616f2311019'))
const file=t=>new File(typeof t==='string'?new TextEncoder().encode(t):new Uint8Array(t))
export async function sta(files){
 const dir=new Map(Object.entries(files).map(([k,v])=>[k,file(v)]))
 dir.set('tcl8.6',new Directory(new Map(Object.entries(tcl).map(([k,v])=>[k,file(v)]))))
 const lines=[],line=()=>ConsoleStdout.lineBuffered(x=>lines.push(x))
 const wasi=new WASI(['sta','-no_init','-no_splash','-exit','run.tcl'],['HOME=/','TCL_LIBRARY=/tcl8.6'],[new OpenFile(file('')),line(),line(),new PreopenDirectory('/',dir)])
 const w=await WebAssembly.instantiate(engine,{wasi_snapshot_preview1:wasi.wasiImport})
 const code=wasi.start(w),log=lines.join('\n')+'\n'
 if(code||/^Error:/m.test(log))throw new Error('OpenSTA '+code+' '+log.slice(-950))
 return log
}
