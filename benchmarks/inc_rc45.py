"""Localized OpenRCX differential extraction on Nangate45 route-only ECOs.
Construct reduced DEFs from actual pre-RCX input (not the post-RCX oracle).
Run the same extractor twice and patch only terms that change. See --help.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
from time import perf_counter as now

ROOT = Path(__file__).resolve().parents[1]
PARENTS = {'ibex': 'closure', 'picorv32': 'postfix'}
TECH = ('tech.lef', 'macro.mod.lef', 'rcx_patterns.rules')
GRID = 2000
WIRE = re.compile(r'metal\d+ (?:TAPER )?\( (\d+) (\d+)(?: -?\d+)? \) '
                  r'(?:\( (\d+|\*) (\d+|\*)(?: -?\d+)? \)|via\S+)')
TCL = """proc stage {tag} {puts "INC45 @TAG@ $tag [clock milliseconds]"; flush stdout}
stage LOAD
read_lef /work/tech.lef
read_lef /work/macro.mod.lef
read_def /work/@TAG@.def
stage RCX
define_process_corner -ext_model_index 0 X
extract_parasitics -ext_model_file /work/rcx_patterns.rules
write_spef @TAG@.spef
stage DONE
"""


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(path, info):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(info, indent=2, sort_keys=True) + '\n', encoding='utf8')


def split_rows(section):
    parts = section.split('\n    - ')
    rows = {r.split(None, 1)[0]: r for r in parts[1:]}
    if len(rows) != int(parts[0].split()[0]):
        raise ValueError('unexpected DEF row format or duplicate names')
    return rows


def parse(path):
    prefix, nets = path.read_text(encoding='ascii').split('\nNETS ')
    if 'UNITS DISTANCE MICRONS 2000 ;' not in prefix or not nets.endswith('\nEND NETS\nEND DESIGN\n'):
        raise ValueError('unsupported DEF')
    return prefix, split_rows(nets.split('\nEND NETS')[0])


def cells(segment):
    m = WIRE.fullmatch(segment)
    if not m:
        raise ValueError('unsupported route segment ' + segment)
    x, y, u, v = m.groups()
    i, j = int(x)//GRID, int(y)//GRID
    k = i if u in (None, '*') else int(u)//GRID
    l = j if v in (None, '*') else int(v)//GRID
    for a in range(min(i,k), max(i,k)+1):
        for b in range(min(j,l), max(j,l)+1):
            yield a,b


def segments(row):
    return re.split(r'\s+(?:NEW|\+ ROUTED) ', row.removesuffix(' ;'))[1:]


def window(before, after, halo):
    if not isinstance(halo, int) or not 1 <= halo <= 16:
        raise ValueError('halo outside supported range 1..16 um')
    if before.keys() != after.keys():
        raise ValueError('not a route-only edit')
    changed = [n for n in before if before[n] != after[n]]
    touched = set()
    for n in changed:
        if before[n].split('+ ROUTED')[0] != after[n].split('+ ROUTED')[0]:
            raise ValueError('connectivity changed on ' + n)
        delta = set(segments(before[n])) ^ set(segments(after[n]))
        if not delta:
            raise ValueError('changed order or multiplicity; full extraction required')
        for segment in delta:
            touched.update(cells(segment))
    if not touched:
        raise ValueError('no local differences')
    zone = {(x+dx, y+dy) for x,y in touched for dx in range(-halo, halo+1)
            for dy in range(-halo, halo+1)}
    kept = set(changed)
    for n, row in after.items():
        if '( PIN ' in row or any(c in zone for wire in segments(row) for c in cells(wire)):
            kept.add(n)
    return changed, kept, len(zone)


def reduced(prefix, rows, kept):
    # Preserve order, full wires of the selected signals, all ports and all PG geometry.
    top, tail = prefix.split('\nCOMPONENTS ')
    components, pins = tail.split('\nEND COMPONENTS')
    instances = split_rows(components)
    nets = [r for n,r in rows.items() if n in kept]
    endpoints = {i for row in nets for i in re.findall(r'\( (\S+) ', row.split(' + USE')[0]) if i != 'PIN'}
    if endpoints - instances.keys():
        raise ValueError('unexpected net endpoint')
    def section(key, items):
        return f'\n{key} {len(items)} ;' + ''.join('\n    - ' + r for r in items) + '\nEND ' + key
    return top + section('COMPONENTS', [r for n,r in instances.items() if n in endpoints]) + \
        pins + section('NETS', nets) + '\nEND DESIGN\n'


def extract(args):
    started = now()
    d = args.work / args.core
    src = d / 'input'
    src.mkdir(parents=True)
    base = args.eco / args.core
    parent = args.parent or PARENTS[args.core]
    old, new = [base/tag/'audit' for tag in (parent, args.child)]
    inputs = {'parent_spef': sha(old/'result/final.spef')}
    for f in TECH:
        inputs[f] = sha(new/'input'/f)
        if sha(old/'input'/f) != inputs[f]:
            raise ValueError('technology files changed')
        shutil.copyfile(new/'input'/f, src/f)
    data = {}
    for key, directory in [('before', old), ('after', new)]:
        source = directory/'input/design.def'
        inputs[key+'_def'] = sha(source)
        prefix, data[key] = parse(source)
        if key == 'after' and prefix != original:
            raise ValueError('cell placement, PG or other header changed')
        original = prefix
    changed, kept, area = window(data['before'], data['after'], args.halo)
    for key in data:
        (src/(key+'.def')).write_text(reduced(prefix, data[key], kept), encoding='ascii', newline='\n')
    vm = 'exec /bin/openroad -no_init -exit -threads 1 /work/before.tcl > before.log 2>@1\n'
    (src/'before.tcl').write_text(TCL.replace('@TAG@', 'before'), encoding='ascii', newline='\n')
    (src/'run.tcl').write_text((vm if args.vm else '') + TCL.replace('@TAG@', 'after'),
                                encoding='ascii', newline='\n')
    stats = dict(core=args.core, parent=parent, child=args.child, input_sha256=inputs,
                 cold_start=True, vm=args.vm, halo_um=args.halo, window_um2=area,
                 changed_nets=len(changed), edited=changed, extracted_nets=len(kept),
                 total_nets=len(data['after']), prepare_s=round(now()-started, 4))
    write(d/'run.json', stats)
    print(json.dumps(stats), flush=True)
    launched = now()
    if args.vm:
        subprocess.run([sys.executable, '-u', '-c',
                        'import vmcheckpoint,sys; vmcheckpoint.route(sys.argv[1],1,save=False)', str(d.resolve())],
                       cwd=ROOT.parent/'journal/native', check=True)
    else:
        out = d/'result'
        out.mkdir()
        for tcl, log in [('before.tcl','before.log'), ('run.tcl','run.log')]:
            code = (src/tcl).read_text().replace('/work/',src.resolve().as_posix()+'/')
            (out/tcl).write_text(code)
            with (out/log).open('w') as f:
                subprocess.run(['openroad', '-no_init', '-exit', '-threads', '1', tcl],
                               cwd=out, stdout=f, stderr=subprocess.STDOUT, check=True)
    stats['host_extraction_s'] = round(now()-launched,4)
    write(d/'run.json',stats)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('core',choices=PARENTS)
    p.add_argument('--eco',type=Path,default=ROOT.parent/'openeco45')
    p.add_argument('--work',type=Path,default=ROOT.parent/'inc_rc45')
    p.add_argument('--vm',action='store_true')
    p.add_argument('--parent')
    p.add_argument('--child',default='contact')
    p.add_argument('--halo',type=int,default=4)
    args = p.parse_args()
    extract(args)


if __name__ == '__main__':
    main()
