"""Independent audit of Agentic-EDA v5 candidates. Use --vm for the Windows guest."""
import sys, re, shutil, subprocess as sp, argparse
from pathlib import Path
from compare45 import ROOT,CORES,sha,save,js,require
from agentic45 import source
from lec45 import cut
sys.path.insert(0,str(ROOT/'native'))
from pin_saif import map_pins

def audit(core,p,name,vm,mode):
    baseline=source(core,1)
    a=p/name
    d=a/'input'
    if (a/'result/run.log').exists():
        manifest=js(a/'inputs.json')
        require(manifest['netlist']==sha(p/'final.v') and manifest['design.def']==sha(p/'final.def')
                and all(sha(d/k)==v for k,v in manifest.items() if k!='netlist')
                and 'MERIDIAN DONE' in (a/'result/run.log').read_text(errors='replace'),
                'audit changed, choose a fresh --audit')
        require(mode!='full' or (a/'result/final.cdl').exists(),'use a fresh --audit for full export')
        print('Verified existing audit inputs',a)
        return
    require(not (a/'results.qcow2').exists() and not (a/'result').exists(),'choose a fresh --audit')
    if not (d/'post.saif').exists():
        sp.run(['node','activity.mjs','-',baseline,'final.v',p],cwd=ROOT/'native',check=True)
        map_pins(p,a)
    else:
        hashes=js(a/'inputs.json')
        require(hashes['netlist']==sha(p/'final.v') and hashes['post.saif']==sha(d/'post.saif'),'stale pin trace')
    require(js(p/'activity.json')['outputs']==55 and js(a/'mapped.json')['nets']==js(p/'activity.json')['nets'],'activity')
    for f in ('tech.lef','macro.mod.lef','rc.tcl','cells.lib','clock.sdc','nangate.cdl','rcx_patterns.rules'):
        shutil.copyfile(baseline/'native45/input'/f,d/f)
    shutil.copyfile(p/'final.def',d/'design.def')
    flow=(ROOT/'native/flow.tcl').read_text()
    power=(ROOT/'native/audit.tcl').read_text().split('read_spef /work/final.spef')[1].split('puts "REPLAY_OK"')[0]
    t=flow[:flow.index('read_verilog /work/top.v')]+"""read_def /work/design.def
read_sdc /work/clock.sdc
source /work/rc.tcl
set_propagated_clock [all_clocks]
add_global_connection -net VDD -inst_pattern {.*} -pin_pattern {^VDD$} -power
add_global_connection -net VSS -inst_pattern {.*} -pin_pattern {^VSS$} -ground
global_connect
optional {check_placement}
optional {puts "ROUTED [design_is_routed]"}
start FILL
optional {filler_placement {FILLCELL_X32 FILLCELL_X16 FILLCELL_X8 FILLCELL_X4 FILLCELL_X2 FILLCELL_X1}}
global_connect
optional {check_placement}
"""+flow[flow.index('write_def final.def'):flow.index('read_spef final.spef')]+"""read_spef final.spef
report_design_area
report_power -digits 6 > vectorless.rpt
"""+power+"""
report_check_types -max_slew -max_capacitance -max_fanout -violators -digits 6 > pinpoint.rpt
write_db final.odb
start DONE
"""
    # The independent STA job needs the same signal routing and propagated
    # clock. Physical-only exports can run after the numerical checks.
    start=t.index('write_def final.def')
    end=t.index('start RCX')
    export=t[start:end]
    for label in ['global_connect','optional {check_placement}','optional {filler_placement']:
        t=t.replace('\n'+label,'\nstart '+label.split('{')[-1].upper()+'\n'+label)
    t=t.replace(export,'').replace('write_db final.odb','start EXPORT\n'+export+'write_db final.odb')
    for label in ['write_def','write_verilog','optional {write_cdl','optional {check_antennas','optional {check_power_grid']:
        t=t.replace('\n'+label,'\nstart '+label.split('{')[-1].upper()+'\n'+label)
    if mode in ('ppa','prepare'):
        # Preserve the physical DEF, extracted RC, full pin-activity analysis,
        # setup/hold and electrical checks. No redundant HDL/CDL/ODB export.
        t=t[:t.index('start EXPORT')]+'start EXPORT\nwrite_def final.def\nstart DONE\n'
        t=t.replace('report_power -digits 6 > vectorless.rpt','start CHECKS')
    (d/'run.tcl').write_bytes(t.encode())
    save(a/'inputs.json',{f.name:sha(f) for f in d.iterdir()}|{'netlist':sha(p/'final.v')})
    if mode=='prepare':return
    if vm:
        sp.run([sys.executable,'-u','-c','import vmcheckpoint,sys;vmcheckpoint.route(sys.argv[1],1,save=False)',a],
                cwd=ROOT.parent/'journal/native',check=True)
    else:
        out=a/'result'
        out.mkdir()
        (out/'job.tcl').write_bytes(t.replace('/work/',d.as_posix()+'/').encode())
        with (out/'run.log').open('wb') as f:
            sp.run(['openroad','-threads','1','-exit','job.tcl'],cwd=out,stdout=f,stderr=sp.STDOUT,check=True)
    require('MERIDIAN DONE' in (a/'result/run.log').read_text(errors='replace'),'incomplete audit')

def prove(core,p):
    d=p/'cec'
    d.mkdir(exist_ok=True)
    pre,post=p.parent/'gold.v',p/'final.v'
    ref,keys,n=cut(pre,'soc')
    mapped,k2,n2=cut(post,'soc')
    require(keys==k2 and n==n2,'cut mismatch')
    shutil.copyfile(source(core,1)/'native45/input/cells.lib',d/'cells.lib')
    results={}
    for label,design in [('reference',ref),('mapped',mapped)]:
        (d/(label+'.v')).write_bytes(design.encode())
        script=f"""read_liberty -ignore_miss_func -ignore_miss_dir cells.lib
read_verilog -sv {label}.v
hierarchy -check -top soc
proc
flatten
opt
check -assert
select -assert-none t:$*dff* t:$*latch* t:$mem*
techmap
opt
aigmap
write_aiger -symbols {label}.aig
"""
        (d/(label+'.ys')).write_bytes(script.encode())
        with (d/(label+'.log')).open('wb') as f:
            sp.run(['yosys','-s',label+'.ys'],cwd=d,stdout=f,stderr=sp.STDOUT,check=True)
        aig=d/(label+'.aig')
        header=aig.open('rb').readline().split()
        require(header[0]==b'aig' and list(map(int,header[2:5]))==[n+42,0,len(keys)+34],'AIG ports')
        results[label]=sha(aig)
    with (d/'cec.log').open('wb') as f:
        sp.run(['yosys-abc','-s','-c','cec -T 300 reference.aig mapped.aig'],cwd=d,stdout=f,stderr=sp.STDOUT,check=True)
    log=(d/'cec.log').read_text(errors='replace')
    print(p,log[-470:],flush=True)
    require('Networks are equivalent' in log and 'NOT EQUIVALENT' not in log,'CEC failed')
    save(d/'result.json',dict(source=sha(pre),mapped=sha(post),aig=results,flops=n,cut_inputs=n+42,
          compared_bits=len(keys)+34,proved=True,scope='Pre-layout to routed gates. Equal cut states, two-state logic.'))

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('core',choices=CORES)
    parser.add_argument('--work',type=Path,required=True)
    parser.add_argument('--banks',type=int,choices=[1,4],default=1)
    parser.add_argument('--tag',default='pnr')
    parser.add_argument('--audit',default='audit')
    parser.add_argument('--vm',action='store_true')
    parser.add_argument('--mode',choices=['prepare','ppa','full'],default='ppa')
    parser.add_argument('--cec',action='store_true')
    args=parser.parse_args()
    p=args.work.resolve()/args.core/('bank'+str(args.banks))/args.tag
    if args.cec: prove(args.core,p)
    else: audit(args.core,p,args.audit,args.vm,args.mode)
