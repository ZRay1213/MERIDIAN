from vm import *
def setup(folder,src,period='5',util=42):
    d=P(folder)/'input';d.mkdir(parents=True,exist_ok=True)
    for f,n in [(src,'top.v'),('../phys/flow/lab/Nangate45.lib','cells.lib'),('../phys/pd/NangateOpenCellLibrary.tech.lef','tech.lef'),('../phys/pd/make_tracks.tcl','tracks.tcl'),('../phys/pd/setRC.tcl','rc.tcl')]+[(n,n)for n in ['macro.mod.lef','pdn.tcl','rcx_patterns.rules','nangate.cdl']]:
        shutil.copyfile(f,d/n)
    (d/'clock.sdc').write_text(P('../unified-mixed/orfs/clock.sdc').read_text().replace('-period 5 ',f'-period {period} '))
    (d/'run.tcl').write_text('set util '+str(util)+'\n'+P('flow.tcl').read_text())
if __name__=='__main__':
    f=sys.argv[1];setup(f,*sys.argv[2:]);run(f)
