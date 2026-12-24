"""Verify saved layout evidence, including file hashes and full rule counts.
No KLayout dependency. Inputs are one or more directories with unpacked outputs.
"""
from collections import Counter
import csv
import hashlib
import json
from pathlib import Path
import re
import sys
import xml.etree.ElementTree as ET

def verify(d):
    def read(name):return json.loads((d/name).read_text())
    def sha(name):return hashlib.sha256((d/name).read_bytes()).hexdigest()
    g=read('final.geometry.json')
    drc=read('final.drc.json')
    con=read('connectivity.json')
    marks=read('final.markers.json')
    for r in (g,drc,con):
        assert r['top']=='stencil'
        assert r['gds_sha256']==sha('final.gds') and r['def_sha256']==sha('final.def')
    assert con['cdl_sha256']==sha('final.cdl')
    assert drc['lyrdb_sha256']==sha('final.lyrdb')
    assert g['platform_sha256']['FreePDK45_drc.py']==drc['deck_sha256']
    lock=Path(__file__).resolve().parent.parent/'assets.lock.json'
    if lock.exists():
        sources={Path(f).name:v['sha256'] for f,v in json.loads(lock.read_text()).items()}
        for name,digest in g['platform_sha256'].items():
            key='NangateOpenCellLibrary.tech.lef' if name=='tech.lef' else name
            assert sources[key]==digest,(name,digest)
    assert drc['categories']==len(drc['rule_counts'])==129
    assert all(drc['checks'][k] for k in ('FEOL','BEOL','OFFGRID','ANTENNA'))
    assert len(marks)==drc['total']==sum(drc['rule_counts'].values())
    assert drc['errors']=={k:n for k,n in drc['rule_counts'].items() if n}
    rdb=ET.parse(d/'final.lyrdb')
    assert Counter(m.findtext('category').strip("'") for m in rdb.iter('item'))==drc['errors']
    assert drc['passed']==(drc['total']==0)
    assert con['def_gds_instances']==g['def_components']
    if con['passed']:
        assert not (con['missing'] or con['shorts'] or con['opens'] or con['bad_masters'])
        assert con['physical_groups']==con['probed_nets']>0
        assert all(t['pass'] and t['mos']==t['reference'] for t in con['library'].values())
        assert sum(t['instances']*t['mos'] for t in con['library'].values())==con['mos']
        assert sum(t['instances'] for t in con['library'].values())==con['signal_instances']
        if 'controls' in con:
            assert con['controls']['open']['missing']>0 and con['controls']['short']['shorts']>0
    return dict(design=d.name,drc=drc['total'],connectivity=con['passed'],negative_controls='controls' in con,
                components=g['def_components'],nonfill=con['signal_instances'],via_instances=g['via_instances'],
                masters=len(con['library']),mos=con['mos'],terminals=con['terminals'],nets=con['probed_nets'],
                opens=con['opens'],shorts=con['shorts'],missing=con['missing'])

if __name__=='__main__':
    if not __debug__ or len(sys.argv)<2:raise SystemExit('Run python3 validate.py DIR [DIR...] without -O')
    rows=[verify(Path(arg)) for arg in sys.argv[1:]]
    writer=csv.DictWriter(sys.stdout,fieldnames=list(rows[0]))
    writer.writeheader()
    writer.writerows(rows)
    if any(r['drc'] or not r['connectivity'] for r in rows):raise SystemExit(1)
