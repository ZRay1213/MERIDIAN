"""Run under a Python with the klayout wheel. The output is not signoff."""
import sys,os,re,json
from pathlib import Path
base=Path(__file__).resolve().parent/'pd'
if os.name=='nt' and os.environ.get('MERIDIAN_VC'):
    handle=os.add_dll_directory(os.environ['MERIDIAN_VC'])
sys.path.insert(0,str(base))
import klayout.db as db
import def2stream,klayout_drc
folder=Path(sys.argv[1]).resolve()
src=folder/sys.argv[2]
tag=src.stem
tech=(base/'FreePDK45.lyt').read_text()
tech=re.sub('<base-path>.*?</base-path>','<base-path>./</base-path>',tech)
tech=tech.replace('<lef-files>./NangateOpenCellLibrary.mod.lef</lef-files>', ''.join('<lef-files>'+name+'</lef-files>'for name in ['tech.lef','cells.lef']))
(folder/'tech.lyt').write_text(tech)
import shutil
shutil.copyfile(base/'NangateOpenCellLibrary.tech.lef',folder/'tech.lef')
shutil.copyfile(base/'NangateOpenCellLibrary.macro.lef',folder/'cells.lef')
shutil.copyfile(base/'NangateOpenCellLibrary.gds',folder/'cells.gds')
os.chdir(folder)
if def2stream.merge_gds(db,'tech.lyt','',src.name,'meridian_soc','cells.gds','',tag+'.gds'):raise SystemExit(1)
l=db.Layout();l.read(tag+'.gds')
top=l.top_cell()
info=dict(top=top.name,dbu=l.dbu,cells=l.cells(),instances=sum(1 for _ in top.each_inst()),bbox=str(top.dbbox()),geometry={})
for i in l.layer_indices():
    if 11<=l.get_info(i).layer<31:
        info['geometry'][str(l.get_info(i))]=top.shapes(i).size()
print(info);Path(tag+'.geometry.json').write_text(json.dumps(info,indent=2))
if '--drc' in sys.argv:
    ret=klayout_drc.main(['--deck',str(base/'FreePDK45_drc.py'),'--in-gds',tag+'.gds','--report-file',tag+'.lyrdb'])
    if ret:raise SystemExit(ret)
    import klayout.rdb as rdb
    dbx=rdb.ReportDatabase('m');dbx.load(tag+'.lyrdb')
    stats=dict(total=dbx.num_items(),errors={c.name():c.num_items()for c in dbx.each_category()if c.num_items()})
    print(stats)
    Path(tag+'.drc.json').write_text(json.dumps(stats,indent=2))
