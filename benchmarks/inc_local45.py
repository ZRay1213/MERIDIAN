"""Nangate45 ECO triage from DEF changes and independent GDS geometry.

A local pass authorizes escalation to full signoff, never substitution. Neither the
new candidate nor any DRC/LVS results are needed to screen a previous one.
"""
import argparse
from collections import defaultdict
import csv
import gzip
import json
import re
import shutil
import sys
import tempfile
from statistics import median
from time import perf_counter as clock
from pathlib import Path
import xml.etree.ElementTree as ET

from compare45 import ROOT, read, sha, js, save, require
from eco_tree45 import describe
sys.path.insert(0,str(ROOT/'native'))
try:
    from kdb import db
except ModuleNotFoundError as exc:
    if exc.name!='klayout':
        raise
    db=None  # --verify uses the standard library only

TAGS = {'ibex':'closure','picorv32':'postfix'}
# Nangate45 BEOL minimum separations (nm), from the physical rule deck.
# These differ from some router LEF values, e.g. VIA2 85 vs 90 nm.
RULES = {11:65, 12:75, 13:70, 14:85, 15:70, 16:85, 17:140, 18:160,
         19:140, 20:160, 21:140}
SCALE = 5  # DEF 2000 DBU/um to GDS 10000 DBU/um
SPLIT = re.compile(r'\s+(?:\+ ROUTED|NEW) ')


def nets(text):
    require('UNITS DISTANCE MICRONS 2000' in text,'DEF units')
    block = text.split('\nNETS ',1)[1].split('END NETS',1)[0].split(';')
    result = {row.split(None,2)[1]:row for row in block[1:] if row.strip()}
    require(len(result)==int(block[0]),'DEF signal count')
    return result


def windows(base, current):
    regions = defaultdict(db.Region)
    samples = []
    changed = set()
    for key,row in current.items():
        old = base.get(key,'')
        if row == old:
            continue
        before = set(SPLIT.split(old.rstrip())[1:])
        after = set(SPLIT.split(row.rstrip())[1:])
        for line in sorted(after-before):
            (x,y,a),(u,v,b) = describe(line)
            changed.add(key)
            i,j = 9+a*2,9+b*2
            p,q = db.Point(SCALE*x,SCALE*y),db.Point(SCALE*u,SCALE*v)
            samples.append((key, i,p, j,q))
            for z in range(i,j+1):
                # search surrounding geometry, not clipped rectangles
                halo = 4000 if z <= 21 else 12000
                regions[z].insert(db.Box(p,q).enlarged(halo))
    require(samples,'no changed route shapes')
    return {i:r.merged() for i,r in regions.items()}, samples, sorted(changed)


def extract(layout, top, regions):
    layers = {}
    for i,region in sorted(regions.items()):
        it = db.RecursiveShapeIterator(layout,top,[layout.layer(i,0)],region)
        layers[i] = db.Region(it).merged()
    return layers


def rule(i):
    return ('METAL' if i%2 else 'VIA') + str((i-9)//2) + '.2'


def spacing(layers):
    flat = {}
    for i,dist in RULES.items():
        if i not in layers:
            continue
        pairs = layers[i].space_check(dist*10)
        if not pairs.is_empty():
            flat[i] = list(pairs.each())
    return flat


def key(cell, pair):
    # Save integer coordinates in the original cell frame of the RDB marker.
    return cell, tuple(int(k) for k in re.findall(r'-?\d+',str(pair).split(' props=')[0]))


def hierarchy(layout, top, flat):
    """Recheck flat hits on unmerged shapes. Preserve instances in the hierarchy.

    A single notch can produce overlapping top-level edge pairs and a via-cell
    marker. DeepShapeStore sees all instances; only geometry touching each halo
    participates. Do not clip the edges (this creates artificial notches).
    """
    marks = {}
    for i,pairs in flat.items():
        hits = db.Region()
        halo = db.Region()
        for pair in pairs:
            hits.insert(pair.bbox().enlarged(1))
            halo.insert(pair.bbox().enlarged(4000))
        store = db.DeepShapeStore()
        all_shapes = db.Region(top.begin_shapes_rec(layout.layer(i,0)),store)
        all_shapes.merged_semantics = False
        local = all_shapes.interacting(halo)
        local.merged_semantics = True
        out = db.Layout()
        out.dbu = layout.dbu
        root = out.create_cell(top.name)
        idx = out.layer(i,0)
        local.space_check(RULES[i]*10).insert_into(out,root.cell_index(),idx)
        it = root.begin_shapes_rec(idx)
        found = set()
        confirmed = db.Region()
        while not it.at_end():
            edge_pair = it.shape().edge_pair
            box = edge_pair.transformed(it.trans()).bbox().enlarged(1)
            if not hits.interacting(db.Region(box)).is_empty():
                found.add(key(it.cell().name,edge_pair))
                confirmed.insert(box)
            it.next()
        require(hits.not_interacting(confirmed).is_empty(),'unresolved local DRC hit')
        marks[rule(i)] = sorted(found)
    return marks


def connectivity(layers, samples):
    engine = db.LayoutToNetlist('meridian_soc',0.0001)
    for i,layer in sorted(layers.items()):
        engine.register(layer,'layer'+str(i))
        engine.connect(layer)
        if i-1 in layers:
            engine.connect(layers[i-1],layer)
    engine.extract_netlist()
    groups = defaultdict(set)
    gaps = []
    for key,i,p,j,q in samples:
        left = engine.probe_net(layers[i],p)
        right = engine.probe_net(layers[j],q)
        if left is None or right is None or left.cluster_id!=right.cluster_id:
            gaps.append([key,i,str(p),j,str(q)])
        for part in left,right:
            if part is not None:
                groups[part.cluster_id].add(key)
    shorts = [sorted(v) for v in groups.values() if len(v)>1]
    return sorted(shorts), gaps


def screen(base, path):
    t = clock()
    regions,samples,changed = windows(base,nets(read(path/'final.def')))
    d = path/'audit/result'
    h = {'gds':sha(d/'final.gds'),'v':sha(path/'final.v'),'def':sha(path/'final.def'),
         'cec':sha(path/'cec/result.json'),'gold_v':sha(path.parent/'gold.v')}
    proof = js(path/'cec/result.json')
    inputs = js(path/'audit/inputs.json')
    require(h['def']==inputs['design.def'],'unbound DEF')
    require(h['v']==proof['mapped']==inputs['netlist'] and proof['proved'],'unproved logic')
    require(h['gold_v']==proof['source'],'changed reference netlist')
    a = clock()
    layout = db.Layout()
    layout.read(str(d/'final.gds'))
    top=layout.top_cell()
    require(top.name=='meridian_soc' and layout.dbu==0.0001,'GDS format')
    b = clock()
    layers = extract(layout,top,regions)
    c = clock()
    flat = spacing(layers)
    e = clock()
    shorts,gaps = connectivity(layers,samples)
    f = clock()
    marks = hierarchy(layout,top,flat)
    g = clock()
    print(path.name,round(g-t,3),len(samples),len(changed),
          {k:len(v) for k,v in marks.items()},shorts[:3],len(gaps),flush=True)
    return dict(tag=path.name,sha256=h,seconds=g-t,triage_s=f-t,
                stage_s=dict(delta=a-t,gds=b-a,extract=c-b,drc=e-c,topology=f-e,hierarchy=g-f),
                changed_nets=len(changed),segments=len(samples),
                flat={rule(k):len(v) for k,v in flat.items()},
                layers={str(i):r.size() for i,r in layers.items()},
                drc={k:len(v) for k,v in marks.items()},marks=marks,
                shorts=shorts,gaps=gaps,
                status='reject' if marks or shorts or gaps else 'escalate')


def reference_marks(path):
    grouped = defaultdict(list)
    for item in ET.parse(path).iterfind('items/item'):
        category = item.findtext('category').strip("'")
        value = item.findtext('values/value')
        require(value.startswith('edge-pair: '),'unhandled reference marker')
        coords = tuple(round(float(z)*10000) for z in re.findall(r'-?\d+(?:\.\d+)?',value))
        require(len(coords)==8,'malformed reference edge pair')
        grouped[category].append((item.findtext('cell'),coords))
    return {k:sorted(v) for k,v in grouped.items()}


def score(core,path,rec):
    """Called only after all local decisions are written to disk."""
    d=path/'audit/result'
    audit=js(d/'gds-audit.json')
    full=js(d/'final.drc.json')
    lvs=js(d/'lvs.json')
    require(rec['sha256']['gds']==audit['gds']==audit['drc_gds'] and
            audit['def_sha']==sha(d/'final.def') and audit['cdl']==sha(d/'final.cdl'),
            'audit input mismatch')
    expected=reference_marks(d/'final.lyrdb')
    require(full==audit['drc'] and full['errors']=={k:len(v) for k,v in expected.items()} and
            full['total']==sum(full['errors'].values()),'inconsistent full DRC')
    pairs=sorted(sorted(v) for v in lvs['sample']['shorts'])
    require(len(pairs)==lvs['shorts'],'truncated reference')
    times=ROOT/'results/openroad_local45/timings.csv'
    with times.open() as f:
        row=next(r for r in csv.DictReader(f) if r['case']==core+'/'+path.name)
    full_failure=bool(full['total'] or not lvs['passed'])
    rec.update(full_drc=full['errors'],full_shorts=pairs,full_lvs_passed=lvs['passed'],
               full_lvs_s=float(row['lvs_s']),full_deck_s=float(row['deck_s']),
               full_sha256={k:sha(d/k) for k in ('final.lyrdb','lvs.json','gds-audit.json')},
               distinct_status_matches=(rec['status']=='reject')==full_failure,
               coordinates_match=json.loads(json.dumps(rec['marks']))==json.loads(json.dumps(expected)),
               topology_match=rec['shorts']==pairs and
                              not (lvs['opens'] or lvs['missing'] or rec['gaps'] or lvs['bad_masters']))
    rec['matches']=rec['coordinates_match'] and rec['topology_match'] and rec['distinct_status_matches']


def run(core,work,out,repeat):
    require(db is not None,'Install klayout==0.30.14 to run local geometry checks')
    out.mkdir(parents=True,exist_ok=True)
    source=ROOT/'results/openroad_local45'/core/'original/final.def.gz'
    report=dict(core=core,original_def_gz=sha(source),repeat=repeat,rules_nm={rule(k):v for k,v in RULES.items()})
    prepares=[]
    phases={'before':TAGS[core],'after':'contact'}
    for _ in range(repeat):
        st=clock()
        with gzip.open(source,'rt') as src:
            baseline=nets(src.read())
        prepares.append(clock()-st)
        for name,tag in phases.items():
            st=clock()
            trial=screen(baseline,work/core/tag)
            seconds=clock()-st
            stages=trial.pop('stage_s')
            stages['release']=seconds-trial.pop('seconds')
            case=dict(seconds=seconds,triage_s=trial.pop('triage_s'),stage_s=stages)
            rec=report.setdefault(name,dict(**trial,trials=[]))
            require(all(rec[k]==v for k,v in trial.items()),'nonrepeatable local verdict')
            rec['trials'].append(case)
        del baseline
    report['prepares_s']=prepares
    report['prepare_s']=median(prepares)
    for name in phases:
        rec=report[name]
        rec['seconds']=median(v['seconds'] for v in rec['trials'])
        rec['triage_s']=median(v['triage_s'] for v in rec['trials'])
    save(out/'local.json',report)
    for name,tag in phases.items():
        score(core,work/core/tag,report[name])
    report['both_match']=all(report[name]['matches'] for name in phases)
    require(report['before']['sha256']['v']==report['after']['sha256']['v'],'netlist changed between trials')
    save(out/'result.json',report)
    require(report['both_match'],'local/full disagreement')


ARCHIVE=ROOT/'results/incremental45/local'


def restore(core,work):
    """Rebuild only the files needed for local screening and scoring."""
    def copy(src,dst):
        dst.parent.mkdir(parents=True,exist_ok=True)
        if src.exists():
            shutil.copyfile(src,dst)
        else:
            with gzip.open(str(src)+'.gz','rb') as data,dst.open('wb') as out:
                shutil.copyfileobj(data,out)

    target=work/core
    copy(ROOT/'results/ibex_compare'/core/'native45/input/top.v',target/'gold.v')
    for tag in TAGS[core],'contact':
        src=ROOT/'results/openroad_local45'/core/tag
        dst=target/tag
        for file in 'final.def','final.v','cec/result.json','audit/inputs.json':
            copy(src/file,dst/file)
        for file in 'final.lyrdb','lvs.json','gds-audit.json','final.drc.json':
            copy(src/'audit/result'/file,dst/'audit/result'/file)
        geometry=src/'audit/result' if tag=='contact' else ARCHIVE/core/'failed'
        for file in 'final.def','final.gds','final.cdl':
            copy(geometry/file,dst/'audit/result'/file)


def verify(core,work):
    """Check stored decisions, input hashes, timings and full-reference files."""
    results=js(ARCHIVE/core/'result.json')
    pre=js(ARCHIVE/core/'local.json')
    source=ROOT/'results/openroad_local45'/core/'original/final.def.gz'
    require(sha(source)==pre['original_def_gz'],'initial layout changed')
    require(pre['repeat']==len(pre['prepares_s']) and median(pre['prepares_s'])==pre['prepare_s'],'timing mismatch')
    for phase,tag in [('before',TAGS[core]),('after','contact')]:
        path=work/core/tag
        rec=pre[phase]
        for k,f in [('def',path/'final.def'),('v',path/'final.v'),('gold_v',path.parent/'gold.v'),
                    ('gds',path/'audit/result/final.gds'),('cec',path/'cec/result.json')]:
            require(rec['sha256'][k]==sha(f),'archive mismatch '+k)
        proof,inp=js(path/'cec/result.json'),js(path/'audit/inputs.json')
        require(proof['proved'] and proof['mapped']==inp['netlist']==rec['sha256']['v'] and
                proof['source']==rec['sha256']['gold_v'] and inp['design.def']==rec['sha256']['def'],
                'unbound proof')
        require(rec['drc']=={k:len(v) for k,v in rec['marks'].items()},'DRC summary')
        require(len(rec['trials'])==pre['repeat'] and
                rec['seconds']==median(x['seconds'] for x in rec['trials']) and
                all(abs(sum(x['stage_s'].values())-x['seconds'])<1e-6 for x in rec['trials']),'timing mismatch')
        score(core,path,rec)
    pre['both_match']=pre['before']['matches'] and pre['after']['matches']
    require(pre['both_match'] and pre==results,'saved vs reference mismatch')
    print(core,'archive evidence verified (no new GDS screening)')


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('core',choices=TAGS)
    mode=p.add_mutually_exclusive_group()
    mode.add_argument('--work',type=Path,help='Root of unpacked OpenROAD trials')
    mode.add_argument('--archive',action='store_true',help='Run from tracked design files')
    mode.add_argument('--verify',action='store_true',help='Audit archived evidence without KLayout')
    p.add_argument('--out',type=Path)
    p.add_argument('--repeat',type=int,default=3)
    args=p.parse_args()
    require(args.repeat>0,'positive repetitions')
    if args.archive or args.verify:
        with tempfile.TemporaryDirectory(prefix='local45-') as work:
            restore(args.core,Path(work))
            if args.verify:
                verify(args.core,Path(work))
            else:
                out=(args.out or ROOT/'build/inc_local45')/args.core
                require(out.resolve()!=(ARCHIVE/args.core).resolve(),'avoid overwriting reference timings')
                run(args.core,Path(work),out,args.repeat)
    else:
        run(args.core,args.work or ROOT.parent/'openeco45',(args.out or ARCHIVE)/args.core,args.repeat)
