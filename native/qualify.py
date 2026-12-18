"""Apply only a supported fill ECO, preserve primary failures and check all independent evidence."""
from pathlib import Path as P
import json,sys,time,re
from eco import eco,inspect
from post import after
def load(p):return json.loads(p.read_bytes())
def decision(k):
    d=P(k);m=load(d/'result/metrics.json');f=load(d/'fresh/result/metrics.json')
    flags=[]
    if not m['lvs'] or not m['cdl_v']:flags.append('LVS_STOP')
    if m['drc_iters'][-1] or m['drt_bytes'] or m['drc']:flags.append('ROUTE_STOP')
    if not m['power_grid'] or m['antenna']:flags.append('PG_OR_ANTENNA_STOP')
    if not m['coverage']['passed'] or f['annotation']!=m['annotation'] or any(abs(i)>.5 for i in f['delta_ps'].values()):flags.append('RCX_STOP')
    if m['hold_ns']<0:flags.append('HOLD_STOP')
    if m['setup_ns']<0:flags.append('SETUP')
    if m['limit_violations']:flags.append('ELECTRICAL_STOP')
    if not m['physical_pass']and not flags:flags.append('INCOMPLETE')
    if k.split('-')[0] in ('full','cost'):
        activity=load(d/'result/activity.json')
        if m['gate_cases']!=32 or activity['outputs']!=32:flags.append('FUNCTIONAL_STOP')
        if 'workload_mW' not in f:flags.append('POWER_MISSING')
    elif k!='ctrl' and m['gate_cases']!=65536:flags.append('FUNCTIONAL_STOP')
    result=dict(pass_all=not flags,flags=flags)
    (d/'qualification.json').write_text(json.dumps(result,indent=2));print(k,result)
    return result
def fix(k):
    d=P(k)
    if 'FILLCELL_X2' in (d/'result/final.def').read_text() and 'FILLCELL_X2'in inspect():
        eco(k)
        if k in ['full','cost']:
            # Re-use only the prior signal activity if CDL identity and absence of active changes are established.
            a,b=(P(x)/'result'for x in [k,k+'-eco'])
            assert (a/'final.cdl').read_bytes()==(b/'final.cdl').read_bytes()
        k+='-eco'
        after(k,False)
    return decision(k)
if __name__=='__main__':
    k=sys.argv[1]
    if '--wait' in sys.argv:
        while not (P(k)/'fresh/result/metrics.json').exists():time.sleep(45)
    if '--inspect' in sys.argv:decision(k)
    else:fix(k)
