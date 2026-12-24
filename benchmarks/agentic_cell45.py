"""Recheck the implicated masters without any inter-cell routing."""
import argparse,os,sys
from pathlib import Path
from compare45 import ROOT,save,sha,require

def inspect_gds(work,out):
    if os.name=='nt' and os.environ.get('MERIDIAN_VC'):
        handle=os.add_dll_directory(os.environ['MERIDIAN_VC'])
    import klayout.db as db
    import klayout.rdb as rdb
    base=ROOT/'phys/pd'
    sys.path.insert(0,str(base))
    import klayout_drc
    source=base/'NangateOpenCellLibrary.gds'
    deck=base/'FreePDK45_drc.py'
    work.mkdir(exist_ok=True,parents=True)
    out.parent.mkdir(exist_ok=True,parents=True)
    evidence=dict(gds_sha256=sha(source),deck_sha256=sha(deck),masters={})
    cells=db.Layout()
    cells.read(str(source))
    for master in ('OAI221_X1','OAI221_X2','OAI221_X4'):
        if not cells.cell(master):continue
        filename=str(work/(master+'.gds'))
        isolated=db.Layout()
        isolated.dbu=cells.dbu
        isolated.create_cell(master).copy_tree(cells.cell(master))
        isolated.write(filename)
        report=str(work/(master+'.lyrdb'))
        code=klayout_drc.main(['--deck',str(deck),'--in-gds',filename,'--report-file',report])
        require(not code,'DRC '+master)
        result=rdb.ReportDatabase('check')
        result.load(report)
        evidence['masters'][master]={c.name():c.num_items() for c in result.each_category() if c.num_items()}
    require('OAI221_X4' in evidence['masters'],'missing master')
    save(out,evidence)
    print(evidence)
if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--work',type=Path,required=True)
    parser.add_argument('--out',type=Path,default=ROOT/'results/agentic45/cell-check.json')
    args=parser.parse_args()
    inspect_gds(args.work.resolve()/'cells',args.out.resolve())
