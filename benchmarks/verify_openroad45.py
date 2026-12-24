"""Read-only verification of archived paired trials. Does not rerun extraction."""
import argparse, csv, hashlib
from pathlib import Path
from compare45 import ROOT,CORES,require,js,sha,read
from agentic_results45 import sha_gz,limits
from openroad_compare45 import OUT,V5
from agentic45 import source

def validate(folder):
    rows=js(folder/'matched.json')
    require(len(rows)==4,'two paired trials')
    for c in CORES:
        base=source(c,1)/'native45'
        here=[row for row in rows if row['core']==c]
        require(len(here)==2 and {r['backend']for r in here}=={'OpenROAD','Agentic-EDA v5'},'arm count')
        left=next(row for row in here if row['backend']=='OpenROAD')
        right=next(row for row in here if row!=left)
        design=folder/c/left['variant']
        ref=V5/c/'bank1'/right['variant']
        r=design/'audit/result'
        meta=js(design/'archive.json')
        for f,digest in meta.items():require(sha_gz(design/(f+'.gz'))==digest,c+' '+f)
        for f in ('cells.lib','macro.mod.lef','tech.lef','rcx_patterns.rules','rc.tcl','clock.sdc'):
            expected=js(ref/'audit/inputs.json')[f]
            require(expected==js(design/'audit/inputs.json')[f],f)
            if (base/'input'/f).is_file():require(expected==sha(base/'input'/f),f)
        for f in ('final.def','final.v'):
            require(sha_gz(folder/c/'original'/(f+'.gz'))==js(base/'checks.json')['exported_sha256'][f],f)
        require(meta['final.def']==js(design/'audit/inputs.json')['design.def'] and
                meta['final.v']==js(design/'audit/inputs.json')['netlist'],'artifact identity')
        require(js(design/'commits.json')==js(ref/'commits.json')and len(js(ref/'commits.json'))==55,'mismatched trace')
        for path,output,row in [(design,r,left),(ref,ref/'audit',right)]:
            proof=js(path/'cec/result.json')
            require(proof['proved'] and proof['source']==sha(base/'input/top.v') and proof['mapped']==sha_gz(path/'final.v.gz'),'proof')
            require(js(path/'activity.json')['cycles']==row['cycles'],'cycle count')
            require('MERIDIAN DONE'in read(output/'run.log') and 'ROUTED 1'in read(output/'run.log'),'route')
            require(not any(limits(output).values()) and js(output/'annotation.json')['passed'],'electrical')
            require(js(output/'lvs.json')['passed'] and js(output/'final.drc.json')['total']==0,'physical checks')
            info=js(output/'gds-audit.json')
            require(info['drc_gds']==info['gds']==sha_gz(output/'final.gds.gz'),'GDS identity')
            require(info['def_sha']==sha_gz(output/'final.def.gz') and info['cdl']==sha_gz(output/'final.cdl.gz'),'extracted checks')
            total=next(float(s.split()[4])*1000 for s in read(output/'workload.rpt').splitlines()if s.startswith('Total'))
            require(abs(total-row['power_mW'])<1e-6 and abs(total*.005*row['cycles']-row['energy_nJ'])<1e-3,'power and energy')
        print(c,'paired artifact checks passed',flush=True)
if __name__=='__main__':
    a=argparse.ArgumentParser()
    a.add_argument('--out',type=Path,default=OUT)
    validate(a.parse_args().out)
