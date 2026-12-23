"""Create two deterministic route archives. Paths are relative to the repository root."""
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED
import argparse
import hashlib

from compare45 import CORES, DEFAULT, ROOT, active_route, read, require, sha, save

def pack(name,out=DEFAULT):
    base=out/name/'native45'
    current=active_route(base)
    d,=[p for p in current.glob('result*') if p.is_dir() and 'MERIDIAN DONE' in read(p/'run.log')]
    files=[d/key for key in ('final.gds','final.spef','final.cdl','final.v','final.def','final.odb','post.saif')]
    files.extend([current/'pin_power/input/post.saif',base/'result/grt.odb'])
    if (current/'guard.json').exists():
        files.extend(base/'result'/n for n in ('grt.v','loads.rpt','transitions.rpt'))
        if (d/'guarded.odb').exists(): files.append(d/'guarded.odb')
    meta={p.relative_to(ROOT).as_posix():sha(p) for p in files}
    suffix='' if out==DEFAULT else '-'+out.name
    target=ROOT/'artifacts'/f'Meridian-{name}-Nangate45{suffix}.zip'
    tmp=target.with_suffix('.zip.part')
    with ZipFile(tmp,'w',compression=ZIP_DEFLATED,compresslevel=6) as z:
        for key in sorted(meta):
            info=ZipInfo(key)
            info.compress_type=ZIP_DEFLATED
            z.writestr(info,(ROOT/key).read_bytes())
    with ZipFile(tmp) as z:
        require(set(z.namelist())==set(meta),'archive inventory mismatch')
        for key,digest in meta.items():
            require(hashlib.sha256(z.read(key)).hexdigest()==digest,'archive member checksum')
    if target.exists():
        require(sha(target)==sha(tmp),'existing archive differs')
    tmp.replace(target)
    summary=dict(path=target.relative_to(ROOT).as_posix(),bytes=target.stat().st_size,
                 sha256=sha(target),files=meta)
    save(base/'archive.json',summary)
    print(name,summary['bytes'],summary['sha256'],flush=True)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('core',choices=CORES)
    parser.add_argument('--out',type=Path,default=DEFAULT)
    args=parser.parse_args()
    pack(args.core,args.out.resolve())
