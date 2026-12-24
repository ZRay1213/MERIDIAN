"""Independent metal/via geometry check for differently serialized OpenROAD DEFs."""
import argparse
import json
import shutil
import subprocess
import sys

from inc_rc45 import ROOT, Path, PARENTS, now, sha, write
from inc_rc45_verify import load, require
from inc_schedule45_stream import normalized_gds


def run(args):
    from kdb import db
    path=args.output/args.core
    sta=load(path/'sta.json')
    src=args.work/args.core/args.tag/'result'
    orig=args.eco/args.core/load(path/'result.json')['child']/'audit/result'
    ref=orig/'final.gds'
    provenance=load(orig/'gds-audit.json')
    require(sha(src/'final.def')==sta['hashes']['final.def']['preview'],'wrong preview DEF')
    require(sha(orig/'final.def')==provenance['def_sha']==sta['hashes']['final.def']['reference']
            and sha(ref)==provenance['gds']==provenance['drc_gds'],'full GDS drift')
    macro=src.parent/'input/macro.mod.lef'
    require(sha(macro)==provenance['lef'],'wrong macro LEF')
    d=src.parent/'stream'
    d.mkdir(exist_ok=True)
    shutil.copyfile(src/'final.def',d/'final.def')
    t=now()
    with (d/'merge.log').open('wb') as log:
        subprocess.run([sys.executable,ROOT/'phys/stream.py',d.resolve(),'final.def',
                        '--macro-lef',macro.resolve()],stdout=log,stderr=subprocess.STDOUT,
                       check=True,timeout=180)
    candidate=d/'final.gds'
    report=dict(preview_def=sha(src/'final.def'),reference_def=sha(orig/'final.def'),
                preview_gds=sha(candidate),reference_gds=sha(ref),
                normalized_preview=normalized_gds(candidate),normalized_reference=normalized_gds(ref))
    xor={}
    if report['normalized_preview']!=report['normalized_reference']:
        layouts=[]
        for f in (candidate,ref):
            layout=db.Layout()
            layout.read(str(f))
            require(layout.dbu==.0001 and layout.top_cell().name=='meridian_soc','unexpected GDS')
            layouts.append(layout)
        for k in range(11,30):
            a,b=[db.Region(l.top_cell().begin_shapes_rec(l.layer(k,0))) for l in layouts]
            delta=a^b
            xor[str(k)]=dict(area_dbu2=delta.area(),count=delta.size())
    report.update(xor=xor,metal_via_match=all(not v['count'] for v in xor.values()),
                  seconds=round(now()-t,4))
    write(path/'geometry.json',report)
    print(args.core,'same serialized GDS modulo dates',
          report['normalized_preview']==report['normalized_reference'],
          'nonempty XOR', {k:v for k,v in xor.items() if v['count']},'s',report['seconds'])
    require(report['metal_via_match'],'geometry changed')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('core',choices=PARENTS)
    p.add_argument('--eco',type=Path,default=ROOT.parent/'openeco45')
    p.add_argument('--work',type=Path,default=ROOT.parent/'inc_rc45')
    p.add_argument('--output',type=Path,default=ROOT/'results/incremental45/rc')
    p.add_argument('--tag',default='sta')
    run(p.parse_args())
