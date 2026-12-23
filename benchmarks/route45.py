"""Prepare matched OpenROAD decks, replay tie-resolved gates, or run a native installation."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys
from compare45 import ROOT, DEFAULT, CORES, js, manifest, read, require, save, tie_netlist
from post45 import native, post

SDC="""create_clock -name core -period 5 [get_ports clk]
set_input_delay -clock core -min 0.35 [all_inputs -no_clock]
set_input_delay -clock core -max 1.25 [all_inputs -no_clock]
set_output_delay -clock core -max 1 [all_outputs]
set_output_delay -clock core -min -0.05 [all_outputs]
set_load 5 [all_outputs]
"""

def script():
    tcl=read(ROOT/'native/flow.tcl')
    require('start DRT\n' in tcl and 'write_db drt.odb\n' in tcl,'changed native flow')
    # Leave global and detailed routing on the same layers. A GRT guide can use metal10.
    tcl=tcl.replace(' FILLCELL_X2 ',' ')
    tcl=tcl.replace('write_db drt.odb\n','write_db drt.odb\noptional {puts "ROUTED [design_is_routed]"}\n')
    return 'set util 42\nset_thread_count 4\n'+tcl

def mapping45(r):
    f=r/'flow'
    src=f/'results/Abin'
    if r.name=='ibex':
        subprocess.run([os.getenv('SV2V','sv2v'),'--top=meridian_soc',
                        '--write='+str(src/'soc.converted.v'),src/'soc.sv'],check=True)
    for args in [[ROOT/'benchmarks/map45.mjs',r.name],['eval.mjs','Abin']]:
        subprocess.run([shutil.which('node') or 'node',*args],cwd=f,check=True)
    data=js(f/'out/Abin.json')
    require(data['gateMatches']==len(js(src/'batch.json')),'gate output check failed')
    tie_netlist(r)
    return data

def prepare(r,preflight_only=False):
    d=r/'native45'
    src=d/'input'
    src.mkdir(parents=True,exist_ok=False)
    for x in ('macro.mod.lef','pdn.tcl','nangate.cdl','rcx_patterns.rules'):
        shutil.copyfile(ROOT/'native'/x,src/x)
    pd=ROOT/'phys/pd'
    for a,b in [('NangateOpenCellLibrary.tech.lef','tech.lef'),('make_tracks.tcl','tracks.tcl'),('setRC.tcl','rc.tcl')]:
        shutil.copyfile(pd/a,src/b)
    shutil.copyfile(r/'flow/lab/Nangate45.lib',src/'cells.lib')
    for name,content in [('clock.sdc',SDC),('top.v',tie_netlist(r))]:
        (src/name).write_bytes(content.encode())
    pre=d/'preflight'
    pre.mkdir()
    shutil.copyfile(src/'top.v',pre/'final.v')
    status=native('preflight',pre,['-c','import gate,sys,pathlib; gate.soc(*map(pathlib.Path,sys.argv[1:]))',pre,r])
    require(status==0,'gate replay failed, inspect preflight/preflight.log')
    if not preflight_only: finish_deck(r)

def finish_deck(r):
    tcl=script()
    if (r/'feedback.json').exists():
        from physical_feedback import recipe
        tcl=recipe(tcl,js(r/'feedback.json'))
    dest=r/'native45/input/run.tcl'
    require(not dest.exists(),'will not overwrite a physical deck')
    dest.write_bytes(tcl.encode())
    manifest(r)

def route(r,vm):
    d=r/'native45'
    manifest(r)
    from compare45 import replay,sha
    pre=d/'preflight'
    require(sha(pre/'final.v')==sha(d/'input/top.v') and
            sha(pre/'images.hex')==sha(r/'flow/results/Abin/images.hex') and
            (replay(pre,js(r/'flow/results/Abin/batch.json')) or {}).get('passed'),'missing verified preflight')
    require(not any((d/x).exists() for x in ('result','results.qcow2','console.log','checks.json')),
            'will not overwrite a physical run')
    if vm:
        subprocess.run([sys.executable,'-u','-c','import vmcheckpoint,sys; vmcheckpoint.route(sys.argv[1],4)',d],
                       cwd=vm,check=True)
    else:
        sys.path.insert(0,str(ROOT/'native'))
        from vm import local_run
        local_run(d)
    if (r/'feedback.json').exists():
        from resume45 import restore
        d=restore(r)
        if vm:
            subprocess.run([sys.executable,'-u','-c','import vmcheckpoint,sys; vmcheckpoint.route(sys.argv[1],4)',d],
                           cwd=vm,check=True)
        else: local_run(d)
    result=post(r,d/'result')
    if not result['physical_pass']: raise SystemExit('Physical checks failed')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out',type=Path,default=DEFAULT)
    p.add_argument('--vm-root',type=Path,help='optional Windows QEMU bundle containing vmcheckpoint.py')
    p.add_argument('action',choices=['prepare','route'])
    p.add_argument('core',choices=CORES)
    args=p.parse_args()
    r=args.out.resolve()/args.core
    if args.action=='prepare': prepare(r)
    else: route(r,args.vm_root)
