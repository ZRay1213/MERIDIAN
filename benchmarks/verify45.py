"""Verify the archived comparison without installing the place-and-route toolchain."""
import hashlib
import argparse
from zipfile import ZipFile
from compare45 import DEFAULT, ROOT, CORES, js, read, replay, require, sha, timing
from pathlib import Path

def verify(name,summary,out=DEFAULT):
    r=out/name
    n=r/'native45'
    ck=js(n/'checks.json')
    packed=js(n/'archive.json')
    archive=ROOT/packed['path']
    a=js(n/'activity-power.json')
    markers=js(n/'antenna-markers.json')
    coverage=js(n/'spef-coverage.json')
    d=n/ck['directory']
    batch=js(r/'flow/results/Abin/batch.json')
    def digest(path):
        key=path.relative_to(ROOT).as_posix()
        return packed['files'][key] if key in packed['files'] else sha(path)
    require(sha(archive)==packed['sha256'] and archive.stat().st_size==packed['bytes'],'archive mismatch')
    with ZipFile(archive) as z:
        require(sorted(z.namelist())==sorted(packed['files']),'archive inventory')
        for key,expected in packed['files'].items():
            with z.open(key) as f:
                require(hashlib.file_digest(f,'sha256').hexdigest()==expected,key)
    require(sha(n/'manifest.json')==ck['manifest_sha256'],'route inputs')
    for key,expected in js(n/'manifest.json').items():
        # Technology files remain external. Their identifiers are preserved.
        if Path(key).name in ('cells.lib','nangate.cdl','rcx_patterns.rules','macro.mod.lef','tech.lef',
                              'pdn.tcl','rc.tcl','tracks.tcl') and not (r/key).exists(): continue
        require(digest(r/key)==expected,key)
    if 'resume_sha256' in ck:
        state=d.parent/'resume.json'
        require(sha(state)==ck['resume_sha256'],'resume identity')
        resume=js(state)
        if 'guard_sha256' in resume:
            require(resume['guard_sha256']==sha(state.parent/'guard.json'),'ECO provenance')
            for k,expected in js(state.parent/'guard.json')['inputs'].items():
                require(digest(n/'result'/k)==expected,k)
        require(resume['parent_manifest']==ck['manifest_sha256'] and
                resume['parent_log']==sha(n/'result/run.log') and
                resume['inputs']['grt.odb']==digest(n/'result/grt.odb') and
                resume['inputs']['run.tcl']==sha(d.parent/'input/run.tcl'),'GRT restore')
    for file,expected in ck['exported_sha256'].items():
        require(digest(d/file)==expected,file)
    require(a['netlist_sha256']==digest(d/'final.v') and
            a['pin_saif_sha256']==digest(d.parent/'pin_power/input/post.saif') and
            a['spef_sha256']==coverage['spef_sha256']==digest(d/'final.spef'),'activity')
    require(coverage['passed'] and coverage['def_sha256']==markers['def_sha256']==digest(d/'final.def')
            and markers['lyrdb_sha256']==sha(d/'final.lyrdb'),'DEF or marker file')
    require(js(d/'final.drc.json')==ck['gds_drc'] and
            js(d/'lvs.json')['passed']==ck['lvs']['passed'],'physical reports')
    require(timing(read(d/'run.log').split('MERIDIAN STA')[-1])==ck['sta']==a['sta'],'STA')
    require(replay(d,batch)==ck['gate'] and ck['gate']['passed'] and replay(n/'preflight',batch)['passed'],'gate')
    require(js(r/'proof/read_write_read/result.json')['passed'],'memory check')
    require(ck['physical_pass']==all(ck['checks'].values()),'invalid overall status')
    post=summary['runs'][name]['physical']['post_route']
    require(post['workload']==a and post['sta']==ck['sta'] and post['physical_pass']==ck['physical_pass'],'summary')
    print(name,'evidence consistent, failing checks:',[k for k,v in ck['checks'].items() if not v],flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out',type=Path,default=DEFAULT)
    out=p.parse_args().out.resolve()
    summary=js(out/'summary.json')
    for core in CORES: verify(core,summary,out)
