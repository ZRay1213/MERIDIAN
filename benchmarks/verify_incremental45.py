"""Replay the frozen dual-core differential SPEFs and audit the decision chain.

This uses only the repository and Python. The archive contains untrusted
measurements to cross-check, not authorization for a new design.
"""
import csv
import gzip
import shutil
from pathlib import Path
from tempfile import TemporaryDirectory

from compare45 import ROOT, js, require, sha
from inc_rc45 import PARENTS
from inc_rc45_patch import merge, compare

DATA = ROOT/'results/incremental45'
FULL = ROOT/'results/openroad_local45'


def inflate(src, output, expected):
    with gzip.open(src,'rb') as f, output.open('wb') as g:
        shutil.copyfileobj(f,g)
    require(sha(output)==expected,'wrong archived file '+str(src))
    return output


def verify_rc(core, bundle):
    data = DATA/'rc'/core
    ref = js(data/'result.json')
    raw = js(data/'extraction.json')
    packed = DATA/'parasitics'/core
    old, new = bundle['parent'],bundle['final']
    expected = ref['input_sha256']
    require(expected['parent_spef'] == old['spef'] and ref['reference_sha256'] == new['spef'],
            'reference SPEF changed')
    require(expected['before_def']==old['inputs']['design.def'] and
            expected['after_def']==new['inputs']['design.def'],'RC layout pair')
    with TemporaryDirectory() as tmp:
        d=Path(tmp)
        parent=inflate(packed/'parent.spef.gz',d/'parent.spef',old['spef'])
        before, after = [inflate(packed/(k+'.spef.gz'),d/(k+'.spef'),raw['result/'+k+'.spef'])
                         for k in ('before','after')]
        preview=d/'preview.spef'
        merge(parent,before,after,preview)
        require(sha(preview)==ref['preview_sha256'],'non-reproducible preview')
        full=inflate(FULL/core/'contact/audit/result/final.spef.gz',d/'full.spef',new['spef'])
        diff,stats=compare(preview,full)
        require(diff==js(data/'diffs.json') and all(ref[k]==v for k,v in stats.items()),
                'unexplained parasitic difference')
    sta=js(data/'sta.json')
    require(sta['preview_sha256']==ref['preview_sha256'] and sta['reference_sha256']==new['spef']
            and sta['metrics_match'] and sta['preview']==sta['reference']
            and sta['requires_full_validation'],'full chip STA preview disagreement')
    for k in ('max.rpt','min.rpt','activity.rpt','workload.rpt','annotation.rpt',
              'check_setup.rpt','pinpoint.rpt'):
        item=sta['hashes'][k]
        require(item['reference']==item['preview'] and sta['byte_match'][k],k+' changed')
    geom=js(data/'geometry.json')
    require(geom['metal_via_match'] and geom['reference_gds']==new['gds']
            and geom['preview_def']==sta['hashes']['final.def']['preview']
            and {int(i) for i in geom['xor']}==set(range(11,30))
            and all(x['count']==x['area_dbu2']==0 for x in geom['xor'].values()),
            'back-end metal or via geometry differs')
    print(core,'preview regenerated, differing nets',len(diff),'full-chip STA matches')


def verify_integration(core, bundle):
    for config in ('local-scheduler','with-preview'):
        run=js(DATA/'integrated'/config/(core+'.json'))
        bad, good=run['candidates']
        require(run['core']==core and run['full_validation']=='archive_rechecked','invalid mode')
        require(bad['decision']=='repair' and not bad['whole_design']
                and bad['screen']['status']=='reject' and 'preview' not in bad,'did not prune')
        require(good['decision']=='accepted' and good['whole_design'] and
                good['screen']['status']=='escalate','missing full audit')
        for v,proof in ((bad,bundle['parent']),(good,bundle['final'])):
            require(proof['tag']==v['tag'] and proof['inputs']['design.def']==v['inputs']['final.def']
                    and proof['inputs']['netlist']==v['inputs']['final.v'],'input mismatch')
            require(proof['checks']['drc']['errors']==v['screen']['drc']
                    and proof['checks']['lvs']['shorts']==len(v['screen']['shorts'])
                    and proof['checks']['accept']==(v is good),'local verdict mismatch')
        require(bad['logic']['keys']==good['logic']['keys'] and bad['logic']['dispatches']==2
                and good['logic']['dispatches']==0
                and good['logic']['states']=={'activity':'hit','proof':'hit'},'cache mismatch')
        if config=='with-preview':
            require(good['preview']['preview_sha256']==js(DATA/'rc'/core/'result.json')['preview_sha256'],
                    'preview skipped or changed')
        else:
            require('preview' not in good,'unexpected preview')
    print(core,'integrated decisions and cache hits match full validation')


def main():
    with (DATA/'schedule/ablation.csv').open(encoding='utf-8-sig') as f:
        rows=list(csv.DictReader(f))
    require(len(rows)==18,'wrong row count')
    for core in PARENTS:
        bundle=js(DATA/'schedule/evidence'/(core+'.json'))
        part=[r for r in rows if r['core']==core]
        require(len({r['policy'] for r in part})==9
                and all(r['final_validation']==bundle['final_digest'] for r in part),
                'ablation lost validation identity')
        verify_integration(core,bundle)
        verify_rc(core,bundle)


if __name__=='__main__':
    main()
