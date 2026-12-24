"""Save separate mechanism experiment. No changes to the search ledger."""
from joint import *
from collect import extract
def save_demo(d,out):
    task=read(d/'task.json')
    info=dict(task=task,formula=read(d/'rewrite.json'),rows={})
    for k in sorted(old_names(task)+['transferred']):
        info['rows'][k]=extract(d/k)
    save(out/'transfer.json',info)
    shutil.copyfile(d/'transferred/dut.sv',out/'transferred.sv')
if __name__=='__main__':save_demo(*map(Path,sys.argv[1:]))
