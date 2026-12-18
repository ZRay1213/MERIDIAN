import {mkdirSync,existsSync} from 'node:fs'
import {execFileSync} from 'node:child_process'
import {load,hash} from './base.mjs'
import assert from 'node:assert/strict'
const urls={
 'Nangate45.lib':['https://raw.githubusercontent.com/The-OpenROAD-Project/OpenROAD-flow-scripts/master/flow/platforms/nangate45/lib/NangateOpenCellLibrary_typical.lib','8d540a4d4cf6d09d27c87ad067857a9c0c2eeb023ab7a56e058cd3113db4e9b1'],
 'sta.wasm':['sta.wasm','5764528ee0edc21ea917928729efa04848f331342a9eadbc29f793d888b151ea'],
 'tcl-lib.json':['tcl-lib.json','9c83cb6e503ec95b009f27b4a82bce4853bd4f022c9932ca0ec8c616f2311019'],
}
mkdirSync('lab',{recursive:true})
for(const [name,[f,h]] of Object.entries(urls)){
 const dest='lab/'+name
 if(!existsSync(dest)&&!process.argv.includes('--offline'))execFileSync(process.platform==='win32'?'curl.exe':'curl',['-LfSs','--max-time','90','-o',dest,new URL(f,'https://vlsideepdive.com/sta/').toString()])
 assert.equal(hash(load(dest)),h,dest)
 console.log('Matched',dest)
}
