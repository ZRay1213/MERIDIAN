"""Recover cached inputs from the checked-in archives and a matching local Nangate45 directory."""
import argparse,hashlib,zipfile
from pathlib import Path
from compare45 import ROOT,CORES,require,js,sha

ASSETS={
    'native/macro.mod.lef':'a43aea339f12a57a63497783e508ba16f3da2dc056d3247dec7d99707c2dedef',
    'native/pdn.tcl':'7a4db980e37d5cd4329f14b734ad612825d14a0365a3d2ada8d8b8fe62e4f3cf',
    'native/rcx_patterns.rules':'2f65fafbe2c704b378563c53a680b93cef080c2799997019d43df7d1e5a563e9',
    'native/nangate.cdl':'457f0e3836b369f56d2cb04aab2a16d0e40b56d32bf2c62f19475b0abca2f6b3',
    'phys/flow/lab/Nangate45.lib':'8d540a4d4cf6d09d27c87ad067857a9c0c2eeb023ab7a56e058cd3113db4e9b1',
    'phys/pd/NangateOpenCellLibrary.gds':'7fdbd7f4e46283fdd9b9a369e1cae1a7f6f742c8e75cfe943c17f451626fe8e8',
    'phys/pd/NangateOpenCellLibrary.tech.lef':'834a79295054cd4209178d1bade67c353863c47bb4b3c22ee38b862b7cec37f2',
    'phys/pd/NangateOpenCellLibrary.macro.lef':'840b01e500826096d1edcc752350834da647fdbf360798f243f8122b52b357c3',
}

def restore(dest,platforms):
    def put(rel,data):
        path=dest/rel
        require(path.resolve().is_relative_to(dest),'outside destination')
        if path.exists():
            require(path.read_bytes()==data,'different existing file '+str(path))
            return
        path.parent.mkdir(exist_ok=True,parents=True)
        with path.open('xb') as f:f.write(data)

    available={sha(ROOT/n):ROOT/n for n in ASSETS if (ROOT/n).is_file()}
    for platform in platforms:
        for p in platform.rglob('*'):
            if p.is_file() and p.suffix.lower() in {'.tcl','.lib','.lef','.gds','.rules','.cdl'}:
                digest=sha(p)
                if digest in ASSETS.values():available[digest]=p
    missing=[n for n,v in ASSETS.items() if v not in available]
    require(not missing,'Provide matching --platform directory for '+str(missing))
    for n,digest in ASSETS.items():put(n,available[digest].read_bytes())
    with zipfile.ZipFile(ROOT/'artifacts/Meridian-ASIC-Replay.zip') as z:
        for n in ('def2stream.py','FreePDK45.lyt','FreePDK45_drc.py','klayout_drc.py','setRC.tcl'):
            put('phys/pd/'+n,z.read('phys/pd/'+n))
    for core in CORES:
        root=Path('results/ibex_compare')/core/'native45'
        meta=js(ROOT/root/'checks.json')
        ref=root/meta['directory']/'final.def'
        with zipfile.ZipFile(ROOT/f'artifacts/Meridian-{core}-Nangate45.zip') as z:
            data=z.read(ref.as_posix())
            require(hashlib.sha256(data).hexdigest()==meta['exported_sha256']['final.def'],core)
            put(ref,data)
        for experiment in ('ibex_compare','ibex_repair'):
            folder=Path('results')/experiment/core/'native45/input'
            for n in ('macro.mod.lef','nangate.cdl','pdn.tcl','rcx_patterns.rules'):
                put(folder/n,(dest/'native'/n).read_bytes())
            for n,s in [('cells.lib','phys/flow/lab/Nangate45.lib'),('tech.lef','phys/pd/NangateOpenCellLibrary.tech.lef'),
                        ('rc.tcl','phys/pd/setRC.tcl')]:
                put(folder/n,(dest/s).read_bytes())
    print('Verified matched physical inputs for both cores and both RAM configurations.')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--platform',type=Path,action='append',default=[])
    p.add_argument('--dest',type=Path,default=ROOT)
    a=p.parse_args()
    restore(a.dest.resolve(),a.platform)
