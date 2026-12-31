"""Package a fresh physical audit. The digest should be pinned outside the ZIP."""
import argparse,hashlib,json,sys,zipfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from compare45 import js,sha,require
from lean_route45.run import judge

def export(p,out):
    a=p/'audit'
    r=a/'result'
    require(not out.exists(),'use a new bundle name')
    q=judge(p,a,a)
    inputs=js(a/'inputs.json')
    require(q['def_sha']==sha(p/'final.def')==inputs['design.def'] and
            q['gds']==sha(r/'final.gds') and q['passed'],'unqualified')
    require(sha(p/'final.v')==inputs['netlist']==js(p/'cec/result.json')['mapped'],'netlist changed')
    require(all(sha(a/'input'/name)==value for name,value in inputs.items() if name!='netlist'),
            'altered audit input')
    files={'inputs.json':a/'inputs.json','qualification.json':p/'qualification.json',
           'routed.def':p/'final.def','final.v':p/'final.v','filled.def':r/'final.def',
           'final.spef':r/'final.spef','final.gds':r/'final.gds','cec.json':p/'cec/result.json'}
    for name in ('final.cdl','final.drc.json','lvs.json','gds-audit.json','final.geometry.json',
                 'merge.log','drc.log','lvs.log','final.lyrdb'):
        files['physical/'+name]=r/name
    for name in ('run.log','min.rpt','max.rpt','pinpoint.rpt','workload.rpt','annotation.json'):
        files['sta/'+name]=r/name
    for name in ('moves.json','edits.json','lean-route.json','join.json'):
        if (p/name).exists():files['experiment/'+name]=p/name
    expected={name:sha(f) for name,f in files.items()}
    tmp=out.with_name(out.name+'.partial')
    with zipfile.ZipFile(tmp,'x',zipfile.ZIP_DEFLATED,compresslevel=3) as z:
        for name,path in files.items():z.write(path,name)
        z.writestr('files.json',json.dumps(expected,indent=2))
    with zipfile.ZipFile(tmp) as z:
        for name,value in expected.items():
            with z.open(name) as f:
                require(hashlib.file_digest(f,'sha256').hexdigest()==value,'modified file '+name)
    tmp.rename(out)
    print(sha(out),out,flush=True)

if __name__=='__main__':
    arg=argparse.ArgumentParser(description=__doc__)
    arg.add_argument('job',type=Path)
    arg.add_argument('out',type=Path)
    cfg=arg.parse_args()
    export(cfg.job.resolve(),cfg.out.resolve())