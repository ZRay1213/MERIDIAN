"""Stream a routed stencil DEF, audit the merged GDS using the full FreePDK45 deck,
and optionally compare extracted connectivity and transistor masters to linked CDL.
Run with assertions enabled. Inputs are unchanged. A nonzero DRC count is saved.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time
import xml.etree.ElementTree as ET

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def save(d,name,obj):
    (d/name).write_text(json.dumps(obj,indent=2,ensure_ascii=False)+'\n')

def audit(platform,d,negative=False):
    sys.path.insert(0,str(platform))
    import klayout.db as db
    import klayout.rdb as rdb
    import def2stream
    import klayout_drc
    from connectivity import lvs
    t0=time.monotonic()
    raw=(d/'final.def').read_text()
    if not re.search(r'(?m)^DESIGN\s+stencil\s*;',raw):
        raise ValueError("Unexpected top module. Expected stencil.")
    assets=['tech.lef','macro.mod.lef','NangateOpenCellLibrary.gds','FreePDK45.lyt',
            'FreePDK45_drc.py','klayout_drc.py','def2stream.py','nangate.cdl']
    source_sha={item:sha(platform/item) for item in assets}
    # Keep the platform .lyt unchanged. Set only LEFs and the tech base directory.
    with tempfile.TemporaryDirectory(dir=d) as tmp:
        stage=Path(tmp)
        tech=(platform/'FreePDK45.lyt').read_text()
        tech=re.sub(r'<base-path>.*?</base-path>','<base-path>./</base-path>',tech)
        from xml.sax.saxutils import escape
        lefs=''.join('<lef-files>'+escape(str(platform/name))+'</lef-files>' for name in assets[:2])
        tech,n=re.subn(r'<lef-files>[^<]+</lef-files>',lefs,tech)
        units=int(re.search(r'UNITS DISTANCE MICRONS (\d+)',raw)[1])
        assert units==2000,units
        assert n==1
        (stage/'tech.lyt').write_text(tech)
        for name in assets[:3]:
            (stage/name).symlink_to(platform/name)
        import os
        old=Path.cwd()
        try:
            os.chdir(stage)
            rc=def2stream.merge_gds(db,'tech.lyt','',str(d/'final.def'),'stencil',
                                   'NangateOpenCellLibrary.gds','',str(d/'final.gds'))
        finally:
            os.chdir(old)
        if rc:raise RuntimeError(f"def2stream reported {rc} errors")
    gds=d/'final.gds'
    layout=db.Layout()
    layout.read(str(gds))
    top=layout.top_cell()
    # The stock technology uses 0.1 nm stream units. DEF in 0.5 nm units scales exactly by five.
    assert abs(layout.dbu-.0001)<1e-12 and abs(1/(layout.dbu*units)-5)<1e-12
    assert top.name=='stencil' and top.parent_cells()==0
    empty=[c.name for c in layout.each_cell() if c.is_empty()]
    assert not empty, empty
    geom={str(layout.get_info(i)):top.shapes(i).size() for i in layout.layer_indices()
          if 11<=layout.get_info(i).layer<=29}
    ncomp=int(re.search(r'(?m)^COMPONENTS\s+(\d+)\s*;',raw)[1])
    observed=sum(1 for i in top.each_inst() if not i.cell.name.startswith('VIA_'))
    assert observed==ncomp and ncomp>0,(observed,ncomp)
    base=dict(top=top.name,klayout=db.__version__,def_sha256=sha(d/'final.def'),gds_sha256=sha(gds))
    geometry=dict(**base,dbu=layout.dbu,cells=layout.cells(),def_components=ncomp,
                  via_instances=sum(1 for x in top.each_inst() if x.cell.name.startswith('VIA_')),
                  bbox_um=str(top.dbbox()),top_metal_shapes=geom,platform_sha256=source_sha)
    save(d,'final.geometry.json',geometry)
    print("Placement count",ncomp,"bbox",geometry['bbox_um'],flush=True)
    deck=klayout_drc.load_deck(str(platform/'FreePDK45_drc.py'))
    flags={k:bool(getattr(deck,k)) for k in ('FEOL','BEOL','OFFGRID','ANTENNA')}
    assert all(flags.values()) and deck.MODE=='deep'
    out=d/'final.lyrdb'
    evaluation_mode=os.environ.get('MERIDIAN_DRC_MODE','flat')
    assert evaluation_mode in ['flat','deep']
    engine=klayout_drc.Deck(str(gds),str(out),deck.DESCRIPTION,mode=evaluation_mode,threads=deck.THREADS)
    deck.drc(engine)
    engine.write()
    report=rdb.ReportDatabase('stencil checks')
    report.load(str(out))
    counts={c.name():c.num_items() for c in report.each_category()}
    total=report.num_items()
    assert total==sum(counts.values()) and len(counts)>20 and 'METAL10_ANTENNA' in counts
    stats=dict(**base,total=total,passed=(total==0),errors={k:n for k,n in counts.items() if n},
               categories=len(counts),checks=flags,mode=evaluation_mode,deck_sha256=source_sha['FreePDK45_drc.py'],
               lyrdb_sha256=sha(out),rule_counts=counts)
    markers=[dict(category=item.findtext('category'),cell=item.findtext('cell'),
                  values=[v.text for v in item.findall('values/value')]) for item in ET.parse(out).iter('item')]
    assert len(markers)==total
    save(d,'final.drc.json',stats)
    save(d,'final.markers.json',markers)
    print("DRC",len(counts),"categories",total,"markers",stats['errors'],flush=True)
    if (d/'final.cdl').is_file():
        result=dict(**base,reference='final.cdl',cdl_sha256=sha(d/'final.cdl'),**lvs(d,platform))
        if negative and result['passed']:
            result['controls']={}
            for fault in ('open','short'):
                control=lvs(d,platform,fault)
                assert not control['passed']
                result['controls'][fault]={k:control[k] for k in ('passed','shorts','opens','missing')}
            assert result['controls']['open']['missing']>0 and result['controls']['short']['shorts']>0
    else:
        result=dict(**base,passed=None,reason='missing final.cdl')
    save(d,'connectivity.json',result)
    print(f"Duration {time.monotonic()-t0:.3f} s",flush=True)

def main():
    if not __debug__:raise SystemExit("Run Python without -O")
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('platform',type=Path)
    p.add_argument('runs',nargs='+',type=Path)
    p.add_argument('--controls',action='store_true',help='also test injected open and short in memory')
    p.add_argument('--worker',action='store_true',help=argparse.SUPPRESS)
    a=p.parse_args()
    if a.worker:
        audit(a.platform.resolve(),a.runs[0].resolve(),a.controls)
        return
    failed=[]
    for d in a.runs:
        cmd=[sys.executable,'-B',Path(__file__).resolve(),a.platform.resolve(),d.resolve(),'--worker']
        if a.controls:cmd+=['--controls']
        with (d/'layout.log').open('w') as stream:
            rc=subprocess.run(cmd,stdout=stream,stderr=subprocess.STDOUT).returncode
        if rc:
            failed.append(d.name)
            print(d.name,"failed. Last log lines", (d/'layout.log').read_text()[-950:],flush=True)
            continue
        drc=json.loads((d/'final.drc.json').read_text())
        conn=json.loads((d/'connectivity.json').read_text())
        print(d.name,'DRC',drc['total'],drc['errors'],'connectivity',conn['passed'],flush=True)
    if failed:raise SystemExit("Failed audits: "+', '.join(failed))
if __name__=='__main__':main()
