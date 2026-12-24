"""Pack only raw measurements and proofs. No simulator binaries or process libraries."""
from compare45 import ROOT, CORES, js, require, sha, save
from pathlib import Path
from zipfile import ZipFile,ZipInfo,ZIP_DEFLATED
import argparse,hashlib
DEST=ROOT/'results/closure45'
ARCHIVE=ROOT/'artifacts/Meridian-closure45.zip'

def bundle(work,target=ARCHIVE):
    files={}
    def include(p,*names):
        for name in names:
            f=p/name
            files[f.relative_to(work).as_posix()]=f
    include(work/'arch','fresh.json','predictions.json')
    for core in CORES:
        include(work/'arch'/core,'model.json')
        for tag in ['before','after']:
            include(work/'arch'/core/'flow/results'/tag,'rtl.log','commits.csv','images.hex')
        w=work/core
        for p in [w,work/'repair'/core]:
            include(p/'premap','reference.aig','mapped.aig','source.json','result.json','cec.log')
        include(w/'lec','miter.sv','prove.ys','result.json','witness.json','proof.log')
        include(w/'grid','source.json','metrics.json')
        include(w/'grid/result','routed.sdf','VDD.em','VSS.em','VDD.volt','VSS.volt','run.log','workload.rpt')
        include(w/'gls','annotation.json','tb.sv','routed.v','cell.sdf','images.hex',
                'edges.sv','edges.log','edges.json')
    tmp=target.with_suffix('.zip.part')
    with ZipFile(tmp,'w',compression=ZIP_DEFLATED,compresslevel=5) as z:
        for name,p in sorted(files.items()):
            data=p.read_bytes()
            item=ZipInfo(name)
            item.compress_type=ZIP_DEFLATED
            z.writestr(item,data)
    with ZipFile(tmp) as z:
        require(set(files)==set(z.namelist()),'missing file')
        for name,p in files.items():
            require(hashlib.sha256(z.read(name)).hexdigest()==sha(p),name)
    tmp.replace(target)
    print(target,len(files),target.stat().st_size,sha(target),flush=True)

def publish(work):
    DEST.mkdir(parents=True,exist_ok=True)
    meta=dict(archive=sha(ARCHIVE),results={})
    for core in CORES:
        w=work/core
        common=js(w/'summary.json')
        meta['results'][core]=common
        dst=DEST/core
        dst.mkdir(exist_ok=True)
        for name,path in [('edges',w/'gls/edges.json'),('model',work/'arch'/core/'model.json'),('mapping',w/'premap/result.json'),
                          ('mapping_repair',work/'repair'/core/'premap/result.json'),('lec',w/'lec/result.json'),
                          ('gls',w/'gls/result.json'),('pdn',w/'grid/metrics.json')]:
            save(dst/(name+'.json'),js(path))
        # Store the byte-exact simulation transcript independently of Git line endings.
        raw=(w/'gls/sim.log').read_bytes()
        require(len(raw)<8000 and sha(w/'gls/sim.log')==js(w/'gls/result.json')['transcript'],'bad transcript')
        (dst/'timed.log').write_bytes(raw)
    save(DEST/'summary.json',meta)
    print(DEST)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--work',type=Path,required=True)
    p.add_argument('--only',choices=['bundle','publish'])
    args=p.parse_args()
    if args.only!='publish':bundle(args.work.resolve())
    if args.only!='bundle':publish(args.work.resolve())
