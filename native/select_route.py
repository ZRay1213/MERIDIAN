"""Select a GRT candidate on electrical feasibility, timing, and area."""
from pathlib import Path as P
import json
def choose(rows,arch):
    candidates=[r for r in rows if r['stage']=='GRT' and r['key']==arch and r['overflow']==0 and r['cases']==32 and r['limits']==0 and min(r['setup_ps'],r['hold_ps'])>=0]
    if not candidates:return None
    selected=min(candidates,key=lambda r:(r['cell_um2'],r['grt_um'],r['lane']))
    return dict(candidates=[r['lane']for r in candidates],lane=selected['lane'],estimated_um2=selected['cell_um2'],estimated_setup_ps=selected['setup_ps'],estimated_hold_ps=selected['hold_ps'],wire_guide_um=selected['grt_um'],net_sha256=selected['net_sha256'],post_route_qualified=False)
def make(d):
    rows=json.loads((d/'metrics.json').read_bytes())
    pick={k:choose(rows,k) for k in ('full','cost')}
    (d/'selected.json').write_bytes((json.dumps(pick,indent=2)+'\n').encode())
    for k in pick:print('GRT',k,pick[k]and pick[k]['lane'])
if __name__=='__main__':make(P('round2'))
