"""Replay the original pair using the tracked route and closure ZIPs and a local Liberty."""
from pathlib import Path
from zipfile import ZipFile
from compare45 import ROOT,CORES,require,sha,js,save
from package_closure45 import ARCHIVE,DEST
from grid_metrics45 import collect
import sys,argparse,shutil,json
from lec45 import prove
from gls45 import run as timed

def restore(core,work,lib):
    r=work/'ibex_compare'/core
    origin=ROOT/'results/ibex_compare'/core
    native=origin/'native45'
    meta=js(native/'archive.json')
    archive=ROOT/meta['path']
    require(sha(archive)==meta['sha256'] and sha(ARCHIVE)==js(DEST/'summary.json')['archive'],'archive provenance')
    dest=r/'native45'
    directory=js(native/'checks.json')['directory']
    d=dest/directory
    grid=work/'grid'
    with ZipFile(ARCHIVE) as z,ZipFile(archive) as raw:
        def item(key):return z.read(core+'/grid/'+key)
        source=json.loads(item('source.json'))
        require(sha(lib)==source['inputs']['cells.lib'],'incorrect Nangate45 library')
        require(not work.exists(),'use a new workspace')
        d.mkdir(parents=True)
        (grid/'input').mkdir(parents=True)
        (grid/'result').mkdir()
        (dest/'input').mkdir()
        (r/'flow/results/Abin').mkdir(parents=True)
        for key in ['input/top.v','input/clock.sdc','checks.json','activity-power.json',directory+'/gate.sv']:
            shutil.copyfile(native/key,dest/key)
        for key in ['images.hex','batch.json']:
            shutil.copyfile(origin/'flow/results/Abin'/key,r/'flow/results/Abin'/key)
        shutil.copyfile(r/'flow/results/Abin/images.hex',d/'images.hex')
        shutil.copyfile(lib,dest/'input/cells.lib')
        for key in ['final.v','final.def','final.spef','final.odb']:
            (d/key).write_bytes(raw.read((native/directory/key).relative_to(ROOT).as_posix()))
        for key,digest in source['inputs'].items():
            target=grid/'input'/key
            if key=='post.saif':
                target.write_bytes(raw.read((native/Path(directory).parent/'pin_power/input/post.saif').relative_to(ROOT).as_posix()))
            else:shutil.copyfile(d/key if key.startswith('final.') else dest/'input'/key,target)
            require(sha(target)==digest,key)
        require(sha(d/'final.v')==source['netlist'],'netlist provenance')
        for key,digest in json.loads(item('metrics.json'))['files'].items():
            require(key==Path(key).name,'bad path')
            (grid/'result'/key).write_bytes(item('result/'+key))
            require(sha(grid/'result'/key)==digest,key)
        (grid/'source.json').write_bytes(item('source.json'))
    return r,grid,d

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('core',choices=CORES)
    p.add_argument('--work',type=Path,required=True)
    p.add_argument('--lib',type=Path,required=True)
    p.add_argument('--openroad',action='store_true',help='recompute the static grid and SDF on Linux')
    p.add_argument('--skip-gls',action='store_true',help='only check the grid reports and run the netlist proof')
    args=p.parse_args()
    w=args.work.resolve()
    r,grid,d=restore(args.core,w,args.lib)
    if args.openroad:
        sys.path.insert(0,str(ROOT/'native'))
        from vm import local_run
        fresh=w/'openroad'
        shutil.copytree(grid/'input',fresh/'input')
        shutil.copyfile(ROOT/'benchmarks/grid45.tcl',fresh/'input/run.tcl')
        src=js(grid/'source.json')
        src['tcl']=sha(fresh/'input/run.tcl')
        save(fresh/'source.json',src)
        local_run(fresh)
        grid=fresh
    collect(r,grid)
    prove(w/'lec',r/'native45/input/top.v',d/'final.v',args.lib)
    if not args.skip_gls:timed(r,grid,w/'gls')
