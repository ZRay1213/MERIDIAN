"""Run Meridian feedback for successive Nangate45 route candidates.

Input is a normalized final.def and matching final.v per candidate. Never
modify the inputs. Default to fresh whole-design validation. --replay is
restricted to the exact archived pair and verifies its original full audits.
"""
import argparse
import shutil
import subprocess
import sys
from pathlib import Path
from time import perf_counter

from agentic45 import source
from agentic_audit45 import prove, map_pins
from agentic_results45 import check_connections, def_area
from compare45 import ROOT, js, sha, save, require
from inc_schedule45 import PARENTS, ECO, Task, Scheduler, binary
from inc_schedule45_early import trial
from openroad_loop45 import validate


def copy_files(src, dest, files):
    for name in files:
        (dest/name).parent.mkdir(exist_ok=True, parents=True)
        shutil.copyfile(src/name, dest/name)


def logic_tasks(core, case):
    """Separate proof and activity keys. A missing, failed or changed result is never reused."""
    design = source(core, 1)
    fixed = design/'native45/input'
    common = dict(driver=Path(__file__), netlist=case/'final.v',
                  adapter=ROOT/'benchmarks/agentic_audit45.py',
                  gold=fixed/'top.v', library=fixed/'cells.lib', sdc=fixed/'clock.sdc')
    cfg = dict(core=core, python=sys.version.split()[0], bank=1)
    proof_inputs = dict(common, cut=ROOT/'benchmarks/lec45.py',
                        yosys=binary('yosys'), abc=binary('yosys-abc'))
    activity_inputs = dict(common, node=binary('node'), pinmap=ROOT/'native/pin_saif.py',
                           images=design/'flow/results/Abin/images.hex',
                           batch=design/'flow/results/Abin/batch.json',
                           models=ROOT/'phys/flow/gates.mjs',
                           activity=ROOT/'native/activity.mjs',
                           liberty=ROOT/'phys/flow/lab/Nangate45.lib')

    def cec(d):
        p = d/'proof'
        copy_files(case, p, ['final.v'])
        shutil.copyfile(common['gold'], d/'gold.v')
        prove(core, p)
        require(js(p/'cec/result.json')['proved'], 'cut equivalence')
        return [p/'cec'/x for x in ('result.json', 'cec.log','reference.ys','mapped.ys')]

    def activity(d):
        copy_files(case, d, ['final.v'])
        with (d/'node.log').open('wb') as log:
            subprocess.run([activity_inputs['node'], 'activity.mjs', '-', design, 'final.v', d],
                           cwd=ROOT/'native', check=True, timeout=600, stdout=log,
                           stderr=subprocess.STDOUT)
        map_pins(d, d/'audit')
        require(len(js(d/'commits.json')) == js(d/'activity.json')['outputs'] == 55,
                'incomplete workload')
        return [d/x for x in ('activity.json', 'commits.json', 'audit/input/post.saif',
                              'audit/mapped.json')]

    return [Task('proof','yosys-abc',proof_inputs,cfg,cec),
            Task('activity','node-pin',activity_inputs,cfg,activity)]


def logic(scheduler, core, case):
    result = scheduler.run(logic_tasks(core,case))
    save(case/'dispatch.json', result)
    require(result['ok'], str(result['states']))
    for kind, key in result['keys'].items():
        for path, identity in scheduler.cache[key].items():
            if kind == 'proof':
                target = case/'cec'/path.name
            elif path.name == 'post.saif':
                target = case/'audit/input/post.saif'
            elif path.name == 'mapped.json':
                target = case/'audit/mapped.json'
            else:
                target = case/path.name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(path, target)
            require(sha(target) == identity, 'cached output drift')
    proof = js(case/'cec/result.json')
    require(proof['proved'] and proof['mapped'] == sha(case/'final.v') and
            proof['source'] == sha(case.parent/'gold.v'), 'proof provenance')
    save(case/'audit/inputs.json', {'netlist':proof['mapped'],
                                   'post.saif':sha(case/'audit/input/post.saif')})
    return {k:result[k] for k in ('dispatches','states','elapsed_s','keys')}


def preview(opts, case, run):
    """An optional extra diagnostic. No child full audit is read here."""
    import inc_rc45
    import inc_rc45_patch
    old = opts.eco/opts.core/opts.preview_from
    manifest = js(old/'audit/inputs.json')
    require(sha(old/'audit/inputs.json') == js(old/'post.json')['sta_input'],
            'stale parent manifest')
    require(sha(old/'audit/result/final.spef') == js(old/'post.json')['spef_sha256'],
            'unbound parent SPEF')
    require(manifest['netlist'] == sha(case/'final.v') == sha(old/'final.v'),
            'RC preview requires unchanged logic')
    parent = run/'inputs'/opts.core/'parent'
    child = parent.parent/'child'
    fixed = source(opts.core,1)/'native45/input'
    for name in ('design.def', *inc_rc45.TECH):
        require(manifest[name] == sha(old/'audit/input'/name), 'parent extraction input')
    if opts.replay_rc:
        # Only for a measured pair. Rebuild the preview, do not read the full
        # candidate SPEF or use a cached approval to manufacture a preview.
        require(opts.replay and case.name == 'contact', 'not a replay pair')
        data = ROOT/'results/incremental45/rc'/opts.core
        hashes = js(data/'extraction.json')
        record = js(data/'result.json')
        for name in inc_rc45.TECH:
            require(sha(fixed/name) == record['input_sha256'][name] == manifest[name],
                    'technology drift')
        raw = opts.replay_rc/opts.core/'result'
        for name in ('before.spef','after.spef'):
            require(sha(raw/name) == hashes['result/'+name], 'local SPEF changed')
        expected = record['input_sha256']
        require(expected['parent_spef'] == sha(old/'audit/result/final.spef')
                and expected['before_def'] == manifest['design.def']
                and expected['after_def'] == sha(case/'final.def'), 'wrong layout pair')
        run.mkdir(parents=True)
        t0 = perf_counter()
        inc_rc45_patch.merge(old/'audit/result/final.spef',raw/'before.spef',
                             raw/'after.spef',run/'preview.spef')
        digest = sha(run/'preview.spef')
        require(record['preview_sha256'] == digest, 'nonrepeatable merge')
        return dict(source='archived_local_rcx',merge_s=round(perf_counter()-t0,6),
                    preview_sha256=digest,changed_nets=record['changed_nets'])
    copy_files(old, parent, ['audit/result/final.spef', 'audit/input/design.def']+
               ['audit/input/'+name for name in inc_rc45.TECH])
    copy_files(fixed, child/'audit/input', inc_rc45.TECH)
    shutil.copyfile(case/'final.def',child/'audit/input/design.def')
    args = argparse.Namespace(core=opts.core, eco=run/'inputs', parent='parent', child='child',
                              work=run/'rcx', output=run/'diagnostics', halo=4, vm=opts.vm,
                              compare=False)
    inc_rc45.extract(args)
    inc_rc45_patch.run(args)
    data = js(args.work/opts.core/'preview.json')
    require(data['preview_sha256'] == sha(args.work/opts.core/'preview.spef')
            and data['requires_full_validation'] and data['input_sha256']['after_def'] ==
            sha(case/'final.def'), 'invalid incremental result')
    return {k:data[k] for k in ('changed_nets','extracted_nets','wall_s','preview_sha256')}


def whole(opts, case):
    if opts.replay:
        from inc_schedule45_evidence import stage
        r = stage(opts.core,case.name,opts.eco)
        require(r['inputs']['design.def'] == sha(case/'final.def') and
                r['inputs']['netlist'] == sha(case/'final.v') and
                r['inputs']['post.saif'] == sha(case/'audit/input/post.saif') and
                r['cec'] == sha(case/'cec/result.json') and
                r['trace'] == sha(case/'commits.json') and
                r['activity'] == sha(case/'activity.json'), 'not the frozen design')
        save(case/'verified-archive.json',r)
        return r['checks']['accept']
    require(not (case/'audit/result').exists(), 'non-fresh full audit')
    return validate(opts.core,case,opts.vm,True)


def feedback(record, screen, preview_rc, verify):
    # A missing result cannot be treated as a clean physical check.
    try:
        answer = screen()
        require(answer['status'] in ('reject','escalate'), 'screen status')
        record['screen'] = {k:answer[k] for k in ('status','drc','shorts','gaps','elapsed_s')}
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as exc:
        record['screen'] = dict(status='fallback',reason=str(exc))
    if record['screen']['status'] == 'reject':
        record['decision'] = 'repair'
        return
    if preview_rc:
        try:
            record['preview'] = preview_rc()
        except (OSError, ValueError, RuntimeError, ArithmeticError, KeyError, subprocess.SubprocessError) as exc:
            record['preview'] = dict(status='fallback',reason=str(exc))
    record['whole_design'] = True
    record['decision'] = 'accepted' if verify() else 'repair'


def run(opts):
    tags = opts.tags
    if opts.preview_from:
        require(opts.preview_from not in ('.','..') and Path(opts.preview_from).name == opts.preview_from,
                'invalid parent tag')
    require(not opts.replay_rc or (opts.replay and opts.preview_from), 'missing RC replay context')
    require(len(set(tags)) == len(tags) and all(t and t not in ('.','..','gold.v')
            and Path(t).name == t and '/' not in t and '\\' not in t for t in tags), 'unsafe tag')
    if opts.replay:
        require(set(tags) <= {PARENTS[opts.core],'contact'}, 'unsupported frozen tag')
    out = opts.out.resolve()
    out.mkdir(parents=True)
    scheduler = Scheduler(out/'jobs', workers=2)
    root = out/'cases'/opts.core
    root.mkdir(parents=True)
    fixed = source(opts.core,1)/'native45/input'
    shutil.copyfile(fixed/'top.v',root/'gold.v')
    report = dict(core=opts.core,full_validation='archive_rechecked' if opts.replay else 'fresh',
                  candidates=[])
    for tag in tags:
        case = root/tag
        t0 = perf_counter()
        rec = dict(tag=tag,decision='incomplete',whole_design=False)
        report['candidates'].append(rec)
        try:
            copy_files(opts.eco/opts.core/tag,case,['final.def','final.v'])
            rec['inputs'] = {n:sha(case/n) for n in ('final.def','final.v')}
            _, masters = def_area(case/'final.def',fixed/'macro.mod.lef')
            check_connections(case,masters)
            rec['logic'] = logic(scheduler,opts.core,case)
            early = lambda: trial(opts.core,case,out/'screen',out/'scratch')
            optional = None
            if opts.preview_from:
                optional = lambda: preview(opts,case,out/'preview'/tag)
            feedback(rec,early,optional,lambda: whole(opts,case))
            require(all(sha(case/k)==v for k,v in rec['inputs'].items()),'candidate drift')
        except Exception:
            rec['decision'] = 'incomplete'
            raise
        finally:
            rec['wall_s'] = round(perf_counter()-t0,6)
            save(out/'report.json',report)
        print(tag,rec['decision'],rec['wall_s'],flush=True)
    return report


if __name__ == '__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('core',choices=PARENTS)
    ap.add_argument('tags',nargs='+',help='candidate directories in execution order')
    ap.add_argument('--eco',type=Path,default=ECO)
    ap.add_argument('--out',type=Path,required=True,help='new run directory')
    ap.add_argument('--preview-from',help='optional earlier audited tag with unchanged netlist')
    ap.add_argument('--replay',action='store_true',help='verify the matching frozen terminal audit')
    ap.add_argument('--replay-rc',type=Path,help='root with the archived local RCX results, replay only')
    ap.add_argument('--vm',action='store_true')
    args=ap.parse_args()
    args.eco=args.eco.resolve()
    outcome=run(args)
    if outcome['candidates'][-1]['decision']!='accepted':
        sys.exit(2)
