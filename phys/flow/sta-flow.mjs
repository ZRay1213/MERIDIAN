import {sta} from './opensta.mjs'
import {save,lib,read,round,gz} from './base.mjs'
import assert from 'node:assert/strict'
const report='check_setup -verbose\nreport_checks -path_delay max -digits 5\nreport_checks -path_delay min -digits 5\nreport_worst_slack -max -digits 5\nreport_worst_slack -min -digits 5\nreport_tns -max -digits 5\nreport_tns -min -digits 5\n'
const timing=(rst,min,max)=>'set_input_delay -clock core -min '+min+' [get_ports '+rst+']\nset_input_delay -clock core -max '+max+' [get_ports '+rst+']\n'
export function sdc(rst,period=2.5){
 return 'create_clock -name core -period '+period+' [get_ports clk]\nset_clock_transition 0.02 [get_clocks core]\nset_input_transition 0.02 [all_inputs]\nset_input_delay 0 -clock core [all_inputs -no_clock]\nset_output_delay 0 -clock core [all_outputs]\nset_load 5 [all_outputs]\n'+timing(rst,period/2-.1,period/2+.1)
}
export function metrics(log){
 const table=log.split('PHASE_B')[0],final=log.split('PHASE_B')[1]
 const field=(s,re)=>Number(s.match(re)?.[1]??NaN)
 const result={}
 for(const [p,s] of [['edge',table],['mid',final]]){
  for(const [k,f] of Object.entries({max:'worst slack max',min:'worst slack min',tnsMax:'tns max',tnsMin:'tns min'})){
   const n=field(s,new RegExp(f+' +(-?[.0-9]+)'))
   assert(Number.isFinite(n),k)
   result[p+k]=n
  }
 }
 assert(log.includes('FINISHED'))
 return result
}
export function power(s){
 const p=s.match(/^Total\s+(\S+)\s+(\S+)\s+(\S+)\s+(\S+)/m)
 const count=+s.match(/Annotated (\d+) pin activities/)?.[1]
 const miss=+s.match(/unannotated\s+(\d+)/)?.[1]
 assert(p&&count>0&&Number.isFinite(miss),s.slice(-850))
 const [internalMw,netMw,leakMw,mw]=p.slice(1).map(x=>round(+x*1e3,7))
 assert(Math.abs(internalMw+netMw+leakMw-mw)<.00002)
 return {count,miss,pct:round(100*count/(count+miss)),internalMw,netMw,leakMw,mw}
}
export async function analyze(key,top,rst,net,activities,period=2.5){
 const standard=sdc(rst,period)
 const b='puts [sta::version]\nread_liberty cells.lib\nread_verilog design.v\nlink_design '+top+'\nread_sdc design.sdc\nputs PHASE_A\n'+timing(rst,0,0)+report+'puts PHASE_B\n'+timing(rst,period/2-.1,period/2+.1)+report
 let p='', files={}
 for(const [name,act] of Object.entries(activities)){
  const fn=name+'.saif'
  p+='puts ACT_'+name+'\nread_saif -scope dut '+fn+'\nreport_activity_annotation -report_unannotated\nreport_power -digits 7\n'
  files[fn]=act
 }
 const script=b+p+'puts FINISHED\nexit\n'
 const log=await sta({'run.tcl':script,'design.sdc':standard,'cells.lib':lib(),'design.v':net,...files})
 save('out/'+key+'.sta.log',log);save('out/'+key+'.sdc',standard);save('out/'+key+'.tcl',script)
 const timingResult=metrics(log)
 // Compare the data path under the same zero-delay primary input convention as v0.33.
 const out=Object.keys(activities).map(name=>({key,name,period,...timingResult,delayNs:round(period-timingResult.edgemax),...power(log.split('ACT_'+name+'\n')[1])}))
 return out
}
export function trace(top,cycles,periodPs,vars){
 const lines=['(SAIFILE','(SAIFVERSION "2.0")','(DIRECTION "backward")','(DESIGN "'+top+'")','(DIVIDER /)','(TIMESCALE 1 ps)','(DURATION '+cycles*periodPs+')','(INSTANCE dut','(NET']
 for(const [name,high,tc] of vars){
  assert(high>=0&&high<=cycles&&tc>=0)
  lines.push('('+name+' (T0 '+Math.round((cycles-high)*periodPs)+')(T1 '+Math.round(high*periodPs)+')(TX 0)(TZ 0)(TC '+tc+')(IG 0))')
 }
 return lines.join('\n')+'\n)))\n'
}
