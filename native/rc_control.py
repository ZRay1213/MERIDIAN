"""Re-import unedited DEF under the same RCX settings as the metal ECO."""
from ant_rcx import run,digest
from bridge_metrics import read_spef
from pathlib import Path as P
import sys,shutil,json,re
def check(key):
    base=P('round2')/key
    lane=base/'antenna'
    src=lane/'reextract/input'
    control=lane/'control'
    i=control/'input'
    if not i.exists():
        i.mkdir(parents=True)
        for n in ('tech.lef','macro.mod.lef','cells.lib','clock.sdc','rcx_patterns.rules','rc.tcl'):shutil.copyfile(src/n,i/n)
        shutil.copyfile(base/'olresume/result/final.def',i/'final.def')
        s=(src/'run.tcl').read_text()
        t=s.split('\ncheck_placement')[0]+'\nstart RCX\n'+s.split('\nstart RCX\n')[1]
        t=t.replace('write_db final.odb\n','')
        (i/'run.tcl').write_bytes(t.encode())
        (control/'input.json').write_bytes(json.dumps({p.name:digest(p)for p in i.iterdir()},indent=2).encode())
        run(control)
    r=control/'result'
    log=(r/'run.log').read_text()
    assert 'MERIDIAN DONE' in log and '[ERROR' not in log
    m=lane/'reextract/result'
    original,a=read_spef(base/'olresume/result/final.spef')
    imported,b=read_spef(r/'final.spef')
    repaired,c=read_spef(m/'final.spef')
    assert a==b==c and original.keys()==imported.keys()==repaired.keys()
    e=json.loads((lane/'result/edits.json').read_bytes())['edits']
    out=dict(key=key,nets=len(original),matched_pin_groups=len(a),
             setup_ns=float(re.findall(r'worst slack max (\S+)',log)[-1]),hold_ns=float(re.findall(r'worst slack min (\S+)',log)[-1]),
             limits=(r/'post.limits.rpt').read_text().count('VIOLATED'),
             baseline_to_import=sum(original[k]!=imported[k]for k in original),
             import_to_repair=sum(imported[k]!=repaired[k]for k in original),
             delta_import_max_fF=max(abs(original[k]-imported[k])for k in original),
             changes=[dict(net=z['net'],original_fF=original[z['net']],control_fF=imported[z['net']],repaired_fF=repaired[z['net']])for z in e])
    (r/'control.json').write_bytes(json.dumps(out,indent=2).encode())
    print(out)
if __name__=='__main__':check(sys.argv[1])
