/* Capture the generic logic immediately before ABC, preserving the exact source,
 * synthesis commands, cell names and traversal order used by the physical flow. */
import fs from 'node:fs'
import path from 'node:path'
import {gunzipSync} from 'node:zlib'
import {pathToFileURL} from 'node:url'
import assert from 'node:assert/strict'
import {createHash} from 'node:crypto'
const {runYosys}=await import(process.env.YOSYS_JS ? pathToFileURL(path.resolve(process.env.YOSYS_JS)) : '@yowasp/yosys')
const root=path.resolve(process.argv[2]), out=path.resolve(process.argv[3])
const f=fs.existsSync(root+'/native45/flow/out/Abin.json')?root+'/native45/flow':root+'/flow'
const get=p=>fs.readFileSync(f+'/'+p)
const hash=b=>createHash('sha256').update(b).digest('hex')
const rtl=get('results/Abin/soc.sv')
const synth=path.basename(root)==='ibex'?get('results/Abin/soc.converted.v'):rtl
const lib=get('lab/Nangate45.lib')
assert.equal(hash(rtl),hash(fs.readFileSync(root+'/flow/results/Abin/soc.sv')))
assert.equal(hash(lib),hash(fs.readFileSync(root+'/native45/input/cells.lib')))
const mapping=gunzipSync(get('out/meridian_soc-Abin.json.gz'))
const command='read_verilog -sv -DSYNTHESIS soc.sv; synth -top meridian_soc -flatten -noabc; dfflibmap -liberty cells.lib; write_json generic.json'
assert(get('out/meridian_soc-Abin.log').toString().includes(command.split('write_json')[0]))
fs.mkdirSync(out,{recursive:true})
const log=fs.openSync(out+'/generic.log','w')
const cb=x=>{if(x!=null)fs.writeSync(log,x)}
const result=await runYosys(['-p',command],{'soc.sv':synth,'cells.lib':lib},{decodeASCII:true,stdout:cb,stderr:cb,fetchProgress:()=>{}})
fs.closeSync(log)
const {ports,cells}=JSON.parse(result['generic.json']).modules.meridian_soc
const names=Object.fromEntries(Object.entries(JSON.parse(mapping).cells).flatMap(([name,c],i)=>c.type.startsWith('DFF')?[[name,['g'+i,c.type]]]:[]))
const generic=JSON.stringify({ports,cells,names})
fs.writeFileSync(out+'/generic.json',generic)
const meta={rtl:hash(rtl),synth:hash(synth),library:hash(lib),mapping:hash(mapping),generic:hash(generic),command}
fs.writeFileSync(out+'/source.json',JSON.stringify(meta,null,2)+'\n')
console.log(root,Object.keys(names).length,Object.keys(cells).length)
