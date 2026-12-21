"""Compare Meridian and the pinned OpenLayout route recipe. Work under native/."""
from vm import *
import argparse, zipfile, re
HOME=P(__file__).resolve().parent
ROOT=HOME.parent
def digest(f):
    with f.open('rb') as h:return hashlib.file_digest(h,'sha256').hexdigest()
def external(name):
    path='native/upstream/'+name
    f=ROOT/path
    lock=json.loads((ROOT/'assets.lock.json').read_bytes())[path]
    if not f.is_file() or digest(f)!=lock['sha256']:raise ValueError('Verify inputs with python3 assets.py first: '+path)
    return f
def prepare(key):
    src=P('round2')/key/'original'
    evidence=ROOT/'artifacts/Meridian-ASIC-Evidence.zip'
    if digest(evidence)!=json.loads((ROOT/'artifacts/inventory.json').read_bytes())[evidence.name]['sha256']:
        raise ValueError('archive checksum')
    def restore(z,source,f):
        data=z.read(source)
        if f.exists() and f.read_bytes()!=data:raise FileExistsError(f)
        f.parent.mkdir(exist_ok=True,parents=True);f.write_bytes(data)
    with zipfile.ZipFile(evidence)as z:
        for n in ('clock.sdc','run.tcl','pdn.tcl','top.v'):restore(z,key+'/input/'+n,src/n)
        if key in ('cost','full'):
            variant='baseline' if key=='full'else'area'
            batch=P('round2')/key/'programs/flow/results/Abin'
            for n in ('batch.json','images.hex'):restore(z,'soc/'+variant+'/flow/results/Abin/'+n,batch/n)
            h=json.loads((ROOT/'results/soc'/variant/'hashes.json').read_bytes())
            assert h['flow/results/Abin/images.hex']==digest(batch/'images.hex')
            assert h['flow/out/meridian_soc-Abin.sized.v']==digest(src/'top.v')
    for n,f in [('tech.lef','../phys/pd/NangateOpenCellLibrary.tech.lef'),('cells.lib','../phys/flow/lab/Nangate45.lib'),('tracks.tcl','../phys/pd/make_tracks.tcl'),('rc.tcl','../phys/pd/setRC.tcl'),('macro.mod.lef','macro.mod.lef'),('nangate.cdl','nangate.cdl'),('rcx_patterns.rules','rcx_patterns.rules')]:
        shutil.copyfile(f,src/n)
    return src
def checkpoint(key):
    d=P('round2')/key/'place'
    src=prepare(key)
    path=d/'input'
    if d.exists():raise FileExistsError(d)
    shutil.copytree(src,path)
    t=(path/'run.tcl').read_text()
    (path/'run.tcl').write_text(t.split('start DRT')[0]+"""
write_def grt.def
write_verilog grt.v
write_sdc grt.sdc
start CHECKPOINT_READY
""")
    (d/'sha256.json').write_text(json.dumps({p.name:digest(p)for p in sorted(path.iterdir())},indent=2))
    run(d)
    dst=d/'result'
    assert 'MERIDIAN CHECKPOINT_READY' in (dst/'run.log').read_text()
    assert all((dst/f).stat().st_size>0 for f in ['cts.odb','grt.odb','grt.def','grt.v','grt.sdc'])
    (d/'outputs.json').write_text(json.dumps({p.name:digest(p)for p in sorted(dst.iterdir())},indent=2))
    print(key,digest(dst/'grt.odb'),flush=True)
def stage4():
    t=external('openlayout/scripts/route.tcl').read_text(encoding='utf-8')
    t=t.replace('$'+'{tech_dir}/lib/NangateOpenCellLibrary_typical.lib','/work/cells.lib')
    t=t.replace('set_wire_rc -signal','source /work/rc.tcl\nset_wire_rc -signal')
    return t.replace('-group_count','-group_path_count')
def setup(key,lane,threads):
    folder=P('round2')/key
    start=folder/('olgrt' if lane=='olresume' else 'place')
    d=folder/lane
    if d.exists():raise FileExistsError(d)
    src=folder/'original';inp=d/'input';inp.mkdir(parents=True)
    for f in ('clock.sdc','cells.lib','rc.tcl','rcx_patterns.rules','nangate.cdl'):shutil.copyfile(src/f,inp/f)
    checkpoint='grt.odb' if lane in ('native','olresume') else 'cts.odb'
    m=json.loads((start/'outputs.json').read_bytes())
    assert digest(start/'result'/checkpoint)==m[checkpoint]
    shutil.copy2(start/'result'/checkpoint,inp/checkpoint)
    flow=(src/'run.tcl').read_text()
    top=flow[:flow.index('start LOAD')]
    bottom=flow[flow.index('start FILL'):].replace(' FILLCELL_X2 ',' ')
    header=f'''
set num_threads {threads}
set save_dir .
set image_dir .
set report_dir .
set tag ol
set in_odb /work/{checkpoint}
set out_odb drt.odb
set sdc_file /work/clock.sdc
set data_dir /tmp
set tech_dir /tmp
'''
    if lane.startswith('olh'):
        margin=int(lane[3:])
        if not 0<=margin<=150:raise ValueError('margin outside test range')
        header+='set hold_margin %.3f\n'%(margin/1000)
    if lane!='native':
        first,drt=stage4().split('utl::report "Detailed routing',1)
        first=first.replace('utl::report "Global routing"','start OL_GRT\nutl::report "Global routing"')
        drt='start DRT\nutl::report "Detailed routing'+drt
        drt=drt.replace('estimate_parasitics -global_routing','write_db drt.odb\nestimate_parasitics -global_routing',1)
        drt=drt.replace('write_db ${out_odb}','')
        drt=drt.replace('${report_dir}/${tag}.drc.rpt','route.drc').replace('${report_dir}/${tag}.maze.log','/dev/null')
    if lane in ('native','olresume'):
        header+='''start RESTORE
read_liberty /work/cells.lib
read_db /work/grt.odb
read_sdc /work/clock.sdc
source /work/rc.tcl
set_thread_count $num_threads
set_propagated_clock [all_clocks]
check_placement
'''
        if lane=='native':
            header+='set_routing_layers -signal metal2-metal10 -clock metal4-metal10\n'
            drt=flow[flow.index('start DRT'):flow.index('start FILL')]
        else:
            header+='set_routing_layers -signal metal2-metal9 -clock metal3-metal7\nset droute_end_iter 8\n'
        t=top+header+drt+bottom
    elif lane=='olgrt':
        t=top+header+first+"""
sta olgrt
write_db grt.odb
write_def grt.def
write_verilog grt.v
start CHECKPOINT_READY
"""
    else:t=top+header+first+drt+bottom
    (inp/'run.tcl').write_bytes(t.encode())
    (d/'sha256.json').write_text(json.dumps({p.name:digest(p)for p in inp.iterdir()},indent=2))
    return d

def perform(key,lane,cores=4):
    d=setup(key,lane,cores)
    run(d)
    out=d/'result'
    log=(out/'run.log').read_text()
    marker='MERIDIAN CHECKPOINT_READY' if lane=='olgrt' else 'MERIDIAN DONE'
    if marker not in log:raise RuntimeError('incomplete stage '+str(d))
    (d/'outputs.json').write_text(json.dumps({p.name:digest(p)for p in out.iterdir() if p.is_file()},indent=2))
    print(key,lane,marker)
from gate import mul,soc
from lvs import lvs
from review import logical,keyval,BASE
from miss import annotation_audit
import importlib.util
def olparser():
    f=external('openlayout/metrics.py')
    spec=importlib.util.spec_from_file_location('olmetrics',f)
    mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
    return mod
def verify(key,lane):
    d=P('round2')/key/lane;r=d/'result'
    log=(r/'run.log').read_text()
    assert 'MERIDIAN DONE' in log and 'OPTIONAL FAILED' not in log and '[ERROR' not in log
    if lane.startswith('ol'):assert 'OL_STAGE_DONE route' in log
    with open(d/'drc.log','w')as f:sp.check_call([sys.executable,str(BASE/'stream.py'),str(r),'final.def','--drc'],stdout=f,stderr=sp.STDOUT)
    lv=lvs(r);lcheck=logical(r);cov=annotation_audit(r)
    if key=='balanced':mul(str(d),'final.v')
    elif key in ('full','cost'):soc(r,P('round2')/key/'programs')
    drc=json.loads((r/'final.drc.json').read_bytes())
    parser=olparser()
    post=log.split('MERIDIAN STA')[-1]
    m=parser.parse_log_metrics(log)
    assert all(k in m for k in ('drc_violations','wns_setup','wns_hold','wirelength_um','design_area_um2'))
    drc_count=parser.count_drc_violations(r/'route.drc')
    spef=(r/'final.spef').read_text()
    wires=int(keyval(r'Total wire length = (\d+) um',log))
    postdata={k:float(keyval('worst slack '+v+r' (\S+)',post)) for k,v in [('setup_ns','max'),('hold_ns','min')]}
    assert postdata['setup_ns']==m['wns_setup'] and postdata['hold_ns']==m['wns_hold']
    rec=dict(key=key,lane=lane,cell_um2=m['design_area_um2'],length_um=wires,vias=int(keyval(r'Total number of vias = (\d+)',log)),openlayout=m,drt_steps=[int(v)for v in re.findall(r'Number of violations = (\d+)',log)],drt=drc_count,drc=drc,lvs=lv['passed'],cdl_equal=lcheck,annotation=cov,terminals=lv['terminals'],mos=lv['mos'],spef=spef.count('\n*D_NET '),antenna=int(keyval(r'Found (\d+) net violations\.',log)),supply=all('All shapes on net '+name+' are connected.' in log for name in ['VDD','VSS']),limits=(r/'post.limits.rpt').read_text().count('VIOLATED'),**postdata)
    rec['gate_matches']=65536 if key=='balanced' else 32 if key in ('full','cost') else None
    rec['pass']=bool(lv['passed'] and lcheck and rec['supply'] and cov['passed'] and rec['spef']>0 and drc_count==drc['total']==rec['limits']==m['drc_violations']==rec['antenna']==0 and min(postdata.values())>=0)
    (d/'measured.json').write_text(json.dumps(rec,indent=2));print(rec,flush=True)
    return rec


def captrial(k,margin):
    if not 0<=margin<=30:raise ValueError(margin)
    d=P('round2')/k
    orig=d/'olgrt';case=d/('cap'+str(margin))
    if case.exists():raise FileExistsError(case)
    shutil.copytree(orig/'input',case/'input')
    f=case/'input/run.tcl'
    src=f.read_text(encoding='utf8')
    assert src.count('\n    repair_design\n')==1
    src=src.replace('\n    repair_design\n',f'\n    repair_design -cap_margin {margin}\n')
    f.write_bytes(src.encode())
    (case/'sha256.json').write_text(json.dumps({p.name:digest(p)for p in (case/'input').iterdir()},indent=2))
    run(case)
    r=case/'result'
    assert 'MERIDIAN CHECKPOINT_READY' in (r/'run.log').read_text()
    (case/'outputs.json').write_text(json.dumps({p.name:digest(p)for p in r.iterdir()},indent=2))
    print(k,margin,(r/'olgrt.limits.rpt').read_text().count('VIOLATED'),flush=True)
    sp.check_call(['node','activity.mjs',case.as_posix(),(d/'programs').as_posix(),'grt.v'])

def review_complete(key,lane):
    from guard_proof import prove
    from replay import audit
    path=P('round2')/key/lane
    r=path/'result'
    if key=='ctrl':prove(path/'proof',r/'final.v')
    if key in ('full','cost'):
        sp.check_call(['node','activity.mjs',path.as_posix(),(path.parent/'programs').as_posix()])
    rec=verify(key,lane)
    shutil.copyfile(path/'measured.json',r/'metrics.json')
    audit(str(path))
    fresh=json.loads((path/'fresh/result/metrics.json').read_bytes())
    assert fresh['annotation']==[rec['annotation']['raw'],rec['annotation']['partial']]
    if max(abs(v)for v in fresh['delta_ps'].values())>0.5:raise RuntimeError('fresh STA mismatch')
    if not rec['pass']:raise SystemExit(2)
if __name__=='__main__':

    os.chdir(HOME)
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('key',choices=['ctrl','balanced','cost','full'])
    p.add_argument('stage',choices=['place','cap20','native','olgrt','olresume','ol','verify','olh0','olh40','olh45','olh55','olh60'])
    p.add_argument('--lane',choices=['ol','native','olresume','olh0','olh40','olh45','olh55','olh60'],default='olresume')
    p.add_argument('--threads',type=int,default=4)
    a=p.parse_args()
    if a.threads<1:raise ValueError('positive threads required')
    if a.stage=='place':checkpoint(a.key)
    elif a.stage=='verify':review_complete(a.key,a.lane)
    elif a.stage=='cap20':captrial(a.key,20)
    else:
        cores=1 if a.stage=='olgrt' else a.threads
        perform(a.key,a.stage,cores)
    folder=P('round2')/a.key
    if a.stage in ('place','olgrt') and a.key in ('full','cost'):
        sp.check_call(['node','activity.mjs',(folder/a.stage).as_posix(),(folder/'programs').as_posix(),'grt.v'])
    if a.stage=='place' and a.key=='ctrl':
        from guard_proof import prove
        prove(folder/'place/proof',folder/'place/input/top.v')
