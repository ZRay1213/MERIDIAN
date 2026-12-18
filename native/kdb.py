import os,sys,json,re
from pathlib import Path as P
if os.name=='nt' and 'MERIDIAN_VC'in os.environ:handle=os.add_dll_directory(os.environ['MERIDIAN_VC'])
import klayout.db as db
if __name__=='__main__':
    l=db.Layout();l.read('ctrl/result/final.gds');t=l.top_cell()
    for i in l.layer_indices():
        a=list(l.cell('INV_X1').shapes(i).each())
        if a or t.shapes(i).size():print(l.get_info(i),t.shapes(i).size(),len(a),str(a[:2])[:105])
    print(l.dbu)
    print(list(t.each_inst())[:4])
    print(db.LayoutToNetlist.probe_net.__doc__[:700])
    print(db.DeviceExtractorMOS3Transistor.__doc__[:850])
