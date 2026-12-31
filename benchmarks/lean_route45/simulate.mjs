import fs from 'node:fs'
import {pathToFileURL} from 'node:url'
import path from 'node:path'
import assert from 'node:assert/strict'
const {simulate}=await import(process.env.IVERILOG_JS ? pathToFileURL(path.resolve(process.env.IVERILOG_JS)) : '@veriflow/iverilog-wasm')
const sources=['soc.converted.v','observer.sv','tb.sv']
const files=[...sources,'images.hex'].map(path=>({path,data:fs.readFileSync(path,'utf8')}))
const r=await simulate({files,sources,top:'tb',generation:'2012',timeoutMs:120000})
fs.writeFileSync('rtl.log',r.combinedOutput)
assert(r.success,r.stderr)
