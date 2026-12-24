"""Validate the preview against frozen full-RCX evidence. Never authorizes signoff."""
import argparse
import json
import math
import re
import shutil
import sys

from inc_rc45 import ROOT, TECH, PARENTS, Path, write, sha, parse

sys.path.insert(0, str(ROOT/'native'))
from miss import annotation_audit


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def load(path):
    return json.loads(path.read_text())


def guard(metrics, margin_ps=10.0):
    """Illustrative guard band for interim triage, not a certified error bound."""
    if not math.isfinite(margin_ps) or margin_ps < 0:
        raise ValueError('invalid margin')
    try:
        values = [metrics[k] for k in ('setup_ns','hold_ns','setup_tns_ns','hold_tns_ns')]
        rc = metrics['annotation']
        if not all(math.isfinite(v) for v in values):
            return 'full_now_incomplete'
        if not rc['passed'] or rc['partial'] or rc['unresolved']:
            return 'full_now_annotation'
        violations = [metrics['electrical'][k] for k in ('capacitance','slew','fanout')]
        if any(type(v) is not int or v < 0 for v in violations):
            return 'full_now_incomplete'
        if min(values)<0 or any(violations):
            return 'full_now_violation'
        if min(values[:2])*1000 <= margin_ps:
            return 'full_now_boundary'
    except (KeyError, TypeError, ValueError):
        return 'full_now_incomplete'
    return 'preview_only'


def metrics(r):
    log=(r/'run.log').read_text()
    require('MERIDIAN DONE' in log and 'ROUTED 1' in log and '[ERROR' not in log
            and 'OPTIONAL FAILED' not in log, 'missing or failed STA')
    data={}
    for key,pat in [('setup_ns','worst slack max'),('hold_ns','worst slack min'),
                    ('setup_tns_ns','tns max'),('hold_tns_ns','tns min'),
                    ('area_um2','Design area'),('annotated_pins','Annotated')]:
        vals = re.findall('^'+pat+r' ([-+.\d]+)',log,re.M)
        require(len(vals)==1 and math.isfinite(float(vals[0])),'bad report '+key)
        data[key]=float(vals[0])
    power=re.findall(r'^Total\s+\S+\s+\S+\s+\S+\s+(\S+)',(r/'workload.rpt').read_text(),re.M)
    require(len(power)==1 and float(power[0])>0, 'power report missing')
    data['power_mW']=round(1000*float(power[0]),8)
    # Frozen geometry-only pairs are expected to be clean. Any text at all
    # fails closed, including a nonempty report in an unsupported format.
    require(not (r/'pinpoint.rpt').read_text().strip(),'nonempty electrical report; full audit needed')
    data['electrical']={'capacitance':0,'slew':0,'fanout':0}
    data['annotation']=load(r/'annotation.json')
    return data


def archive_rc(args):
    d=args.work/args.core
    dest=args.output/args.core
    s=load(dest/'result.json')
    src=args.eco/args.core
    for key,tag in [('before',s['parent']),('after',s['child'])]:
        inp=src/tag/'audit/input'
        require(sha(inp/'design.def')==s['input_sha256'][key+'_def'], 'input DEF drift')
        for f in TECH:
            require(sha(inp/f)==s['input_sha256'][f]==sha(d/'input'/f),f+' drift')
    require(sha(src/s['parent']/'audit/result/final.spef')==s['input_sha256']['parent_spef'],
            'parent SPEF drift')
    require(sha(src/s['child']/'audit/result/final.spef')==s['reference_sha256'],
            'reference SPEF drift')
    require(sha(d/'preview.spef')==s['preview_sha256'], 'preview drift')
    for f in ('before.log','run.log'):
        shutil.copyfile(d/'result'/f,dest/f)
    write(dest/'extraction.json',{path:sha(d/path) for path in (
        'input/before.def','input/after.def','input/before.tcl','input/run.tcl',
        'result/before.spef','result/after.spef','result/before.log','result/run.log')})


def archive_sta(args):
    d=args.work/args.core
    dest=args.output/args.core
    s=load(dest/'result.json')
    src=args.eco/args.core/s['child']
    orig=src/'audit/result'
    inp=d/args.tag/'input'
    r=d/args.tag/'result'
    manifest=load(src/'audit/inputs.json')
    require(sha(inp/'preview.spef')==s['preview_sha256'], 'STA used the wrong SPEF')
    for name in ('cells.lib','clock.sdc','design.def','macro.mod.lef','post.saif','rc.tcl','tech.lef'):
        require(sha(inp/name)==manifest[name],name+' changed')
    require(sha(src/'final.v')==manifest['netlist'],'logic changed')
    require(sha(src/'audit/input/run.tcl')==manifest['run.tcl'],'audit script changed')
    raw=(src/'audit/input/run.tcl').read_text()
    intended=raw.split('start RCX\n')[0]+'start STA\nread_spef /work/preview.spef\n'+\
             raw.split('start STA\nread_spef final.spef\n')[1]
    require((inp/'run.tcl').read_text()==intended,'STA flow changed')
    shutil.copyfile(src/'final.v',r/'final.v')
    annotation_audit(r)
    run,ref=metrics(r),metrics(orig)
    files=('max.rpt','min.rpt','pinpoint.rpt','check_setup.rpt','activity.rpt',
           'annotation.rpt','workload.rpt','final.def')
    hashes={f:dict(preview=sha(r/f),reference=sha(orig/f)) for f in files}
    matches={f:v['preview']==v['reference'] for f,v in hashes.items()}
    # Full OpenRCX may re-encode sequences of NEW segments as continuous
    # paths. Do not assert that its exported DEF is byte-identical. Check
    # the exact common pre-RCX layout and the actual post-fill header.
    prefix,signals=parse(r/'final.def')
    _,source=parse(inp/'design.def')
    physical=dict(def_input_sha256=sha(inp/'design.def'),net_count=len(signals),
                  preview_signals_match_input=(signals.keys()==source.keys() and
                     all(row==source[n] or row.split()==source[n].split()
                         for n,row in signals.items())),
                  preview_non_signal_prefix_matches_full=(
                     prefix==(orig/'final.def').read_text().split('\nNETS ',1)[0]))
    tm={k:int(v) for k,v in re.findall(r'MERIDIAN (\w+) (\d+)',(r/'run.log').read_text())}
    report=dict(load(d/args.tag/'timing.json'),preview=run,reference=ref,
                metrics_match=run==ref,hashes=hashes,byte_match=matches,geometry=physical,
                preview_sha256=s['preview_sha256'],reference_sha256=s['reference_sha256'],
                read_spef_s=tm['CHECKS']-tm['STA'],checks_s=tm['EXPORT']-tm['CHECKS'],
                guest_s=tm['DONE']-tm['LOAD'],scope='full_chip_sta_on_preview_only',
                decision=guard(run,args.margin_ps),margin_ps=args.margin_ps,requires_full_validation=True)
    write(dest/'sta.json',report)
    for f in ('run.log','workload.rpt','annotation.json','max.rpt','min.rpt'):
        shutil.copyfile(r/f,dest/('sta-'+f))
    print(args.core,'metrics_match',run==ref,'byte_match',matches, run)
    require(run==ref and all(matches[f] for f in files if f!='final.def')
            and physical['preview_signals_match_input']
            and physical['preview_non_signal_prefix_matches_full'],
            'a report, input signal route or post-fill header changed')


def offline(args):
    dest=args.output/args.core
    s=load(dest/'result.json')
    diffs=load(dest/'diffs.json')
    bundle=load(dest/'extraction.json')
    require(len(diffs)==s['net_mismatches'] and s['exact']==(not diffs),'difference count')
    require(s['requires_full_validation'] and s['decision']=='preview_only','unsafe preview')
    require(s['target_nets']+s['reused_nets']==s['annotated_nets'],'coverage accounting')
    for key,v in s['max_error'].items():
        require(max((r[key] for r in diffs.values()),default=0)==v, 'error bound '+key)
        require(sum(r[key]!=0 for r in diffs.values())==s['mismatched_nets'][key],'mismatch '+key)
    guest={}
    for f in ('before.log','run.log'):
        require(sha(dest/f)==bundle['result/'+f],'log drift')
        log=(dest/f).read_text()
        require(f"Extract {s['extracted_nets']} nets," in log and '[ERROR' not in log,'coverage')
        for tag,name,val in re.findall(r'INC45 (\w+) (\w+) (\d+)',log):
            guest[tag,name]=int(val)
    for key,a,b in [('rcx_s','RCX','DONE'),('load_s','LOAD','RCX')]:
        require(sum(guest[k,b]-guest[k,a] for k in ('before','after'))==round(s[key]*1000), 'bad timing')
    require(round(s['prepare_s']+s['host_extraction_s']+s['merge_s'],4)==s['wall_s'],'wall timing')
    if args.sta:
        sta=load(dest/'sta.json')
        require(sta['preview_sha256']==s['preview_sha256']
                and sta['reference_sha256']==s['reference_sha256'],'STA input drift')
        require(sta['metrics_match'] and sta['preview']==sta['reference'],'STA mismatch')
        geom=sta['geometry']
        require(geom['def_input_sha256']==s['input_sha256']['after_def']
                and geom['net_count']==s['total_nets'] and geom['preview_signals_match_input']
                and geom['preview_non_signal_prefix_matches_full'],'input geometry drift')
        require(all(v for k,v in sta['byte_match'].items() if k!='final.def'),'changed report')
        require(sta['decision']==guard(sta['preview'],sta['margin_ps'])
                and sta['requires_full_validation'],'STA guard')
        for f,v in sta['hashes'].items():
            require(sta['byte_match'][f]==(v['preview']==v['reference']),'hash comparison')
            if (dest/('sta-'+f)).exists():
                require(sha(dest/('sta-'+f))==v['preview'],'report drift '+f)
        if args.geometry:
            g=load(dest/'geometry.json')
            require(g['preview_def']==sta['hashes']['final.def']['preview']
                    and g['reference_def']==sta['hashes']['final.def']['reference'],
                    'geometry input changed')
            require(g['metal_via_match'],'geometry mismatch')
            if g['normalized_preview']!=g['normalized_reference']:
                require(set(g['xor'])==set(map(str,range(11,30))) and all(
                    v==dict(area_dbu2=0,count=0) for v in g['xor'].values()),'layer XOR mismatch')
    print(args.core,'evidence consistent')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('core',choices=PARENTS)
    p.add_argument('--eco',type=Path,default=ROOT.parent/'openeco45')
    p.add_argument('--work',type=Path,default=ROOT.parent/'inc_rc45')
    p.add_argument('--output',type=Path,default=ROOT/'results/incremental45/rc')
    p.add_argument('--tag',default='sta')
    p.add_argument('--sta',action='store_true')
    p.add_argument('--geometry',action='store_true',help='also check archived GDS XOR')
    p.add_argument('--archive',action='store_true',help='use raw run files, then check archived evidence')
    p.add_argument('--margin-ps',type=float,default=10.0)
    args=p.parse_args()
    if args.geometry:
        args.sta=True
    if args.archive:
        archive_rc(args)
        if args.sta:
            archive_sta(args)
    offline(args)
