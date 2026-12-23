/* Run inside a fresh Meridian flow folder, with the sv2v result for Ibex. */
import fs from 'node:fs'
import {createHash} from 'node:crypto'
import {gzipSync} from 'node:zlib'
import {pathToFileURL} from 'node:url'
import path from 'node:path'
import assert from 'node:assert/strict'
const {runYosys}=await import(process.env.YOSYS_JS ? pathToFileURL(path.resolve(process.env.YOSYS_JS)) : '@yowasp/yosys')
const key='Abin', base='out/meridian_soc-'+key, dir='results/'+key+'/'
const sha=b=>createHash('sha256').update(b).digest('hex')
const src=fs.readFileSync(dir+'soc.sv')
const ibex=process.argv[2]==='ibex'
assert(ibex===/ibex_core\s*#/.test(src.toString()))
const v=ibex?fs.readFileSync(dir+'soc.converted.v'):src
const files={'soc.sv':v,'cells.lib':fs.readFileSync('lab/Nangate45.lib'),'load.txt':'set_driving_cell BUF_X1\nset_load 5.0\n'}
const cmd='read_verilog -sv -DSYNTHESIS soc.sv; synth -top meridian_soc -flatten -noabc; dfflibmap -liberty cells.lib; abc -liberty cells.lib -constr load.txt; clean; stat -liberty cells.lib; write_json mapped.json'
fs.mkdirSync('out',{recursive:true})
const log=fs.openSync(base+'.log','w')
const cb=x=>{if(x!=null) fs.writeSync(log,x)}
const out=await runYosys(['-p',cmd],files,{decodeASCII:true,stdout:cb,stderr:cb,fetchProgress:()=>{}})
fs.closeSync(log)
const {ports,cells}=JSON.parse(out['mapped.json']).modules.meridian_soc
const bits=Object.values(ports).flatMap(x=>x.bits)
assert(bits.every(Number.isInteger)&&bits.length===76&&new Set(bits).size===76,'constant or aliased port')
fs.writeFileSync(base+'.json.gz',gzipSync(JSON.stringify({ports,cells})))
fs.writeFileSync(base+'.sha',sha(src))
fs.writeFileSync(base+'.inputs.json',JSON.stringify({cmd,rtl:sha(src),synth:sha(v),library:sha(files['cells.lib']),ports},null,2)+'\n')
console.log('mapped',Object.keys(cells).length,'cells and',bits.length,'unique port bits')
