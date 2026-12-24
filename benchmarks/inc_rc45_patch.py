"""Apply measured OpenRCX deltas to the parent graph; independently audit afterward."""
import argparse
import json
import re
from decimal import Decimal
from pathlib import Path

from inc_rc45 import ROOT, PARENTS, sha, now, write


def load(path):
    text = path.read_bytes().decode('ascii').replace('\r','')
    header, *blocks = text.split('*D_NET ')
    if '*C_UNIT 1 PF' not in header or '*R_UNIT 1 OHM' not in header:
        raise ValueError('unsupported SPEF units')
    names = dict(re.findall(r'^(\*\d+) (\S+)',header,re.M))
    nets = {b.split(None,1)[0]:b for b in blocks}
    if len(nets) != len(blocks):
        raise ValueError('duplicate SPEF net IDs')
    return header, names, nets


def terms(row):
    tag, body = row.split('\n',1)
    con, body = body.split('*CAP\n')
    cap, res = body.split('*RES\n')
    result = {('total',):Decimal(tag.split()[1])}
    for kind,data in [('C',cap),('R',res.split('*END')[0])]:
        for line in data.splitlines():
            fields = line.split()
            key = (kind,*fields[1:-1])
            if key in result:
                raise ValueError('parallel edges not supported: '+str(key))
            result[key] = Decimal(fields[-1])
    return con,result


def render(net, con, values):
    text = [net+' '+str(values[('total',)]),con.rstrip()]
    for kind, label in [('C','*CAP'),('R','*RES')]:
        text.append(label)
        idx = 0
        for key,value in values.items():
            if key[0] == kind:
                idx += 1
                text.append(' '.join([str(idx),*key[1:],str(value)]))
    return '\n'.join(text)+'\n*END\n\n'


def relabel(pairs):
    # ECO can change OpenDB wire junction numbers even when topology is unchanged.
    # An order-preserving bijection on the resistor graph must also fix all pins.
    labels = {}
    for net,(a,b) in pairs.items():
        def nodes(block):
            return [p for k in terms(block)[1] if k[0]=='R' for p in k[1:]]
        for old,new in zip(nodes(a),nodes(b),strict=True):
            if old != new and not (old.startswith(net+':') and new.startswith(net+':')):
                raise ValueError('pin changed; full extraction required')
            if labels.setdefault(old,new) != new:
                raise ValueError('non-functional junction mapping')
    if len(set(labels.values())) != len(labels):
        raise ValueError('non-injective junction mapping')
    labels = {a:b for a,b in labels.items() if a!=b}
    lookup = re.compile(r'(?<!\S)(?:'+'|'.join(map(re.escape,labels))+r')(?=\s)')
    return labels, lambda row: lookup.sub(lambda m:labels[m[0]],row) if labels else row


def patch(base, a, b):
    con, old = terms(a)
    other, new = terms(b)
    full, vals = terms(base)
    if not (con == other == full):
        raise ValueError('CONN mismatch')
    for key in sorted(old.keys() | new.keys()):
        if old.get(key) == new.get(key):
            continue
        if vals.get(key) == old.get(key):
            if key in new:
                vals[key] = new[key]
            else:
                del vals[key]
        else:
            if key[0] == 'R':
                raise ValueError('resistor context changed')
            change = new.get(key,0)-old.get(key,0)
            vals[key] = Decimal(format(vals.get(key,0)+change,'.6g'))
            if vals[key] < 0:
                raise ValueError('invalid negative capacitance')
    return render(base.split(None,1)[0],con,vals)


def merge(parent, before, after, out):
    h,ids,base = load(parent)
    _,loc,x = load(before)
    _,loc2,y = load(after)
    if loc!=loc2 or x.keys()!=y.keys():
        raise ValueError('localized graphs do not share net identities')
    byname = {v:k for k,v in ids.items()}
    if len(byname)!=len(ids) or not x or not {loc[k] for k in x} <= {ids[k] for k in base}:
        raise ValueError('unmatched or ambiguous parent graph')
    def normalize(row):
        return re.sub(r'\*\d+',lambda m:byname[loc[m[0]]],row)
    pairs = {byname[loc[k]]:(normalize(x[k]),normalize(y[k])) for k in x if x[k]!=y[k]}
    labels, translate = relabel(pairs)
    prefixes = {key.split(':')[0]+':' for key in labels}
    affected = []
    for k,original in base.items():
        new = translate(original) if any(p in original for p in prefixes) else original
        if k in pairs:
            a,b = pairs[k]
            new = patch(new,translate(a),b)
        if new != original:
            affected.append(ids[k])
            base[k]=new
    with out.open('w',encoding='ascii',newline='\n') as f:
        f.write(h)
        for row in base.values():
            f.write('*D_NET '+row)
    return dict(target_nets=len(affected), local_deltas=len(pairs), relabelled_nodes=len(labels),
                annotated_nets=len(base), reused_nets=len(base)-len(affected),preview_sha256=sha(out))


def compare(candidate, reference):
    _,m,x=load(candidate)
    _,n,y=load(reference)
    if m!=n or x.keys()!=y.keys():
        raise ValueError('incompatible graph name maps')
    diffs={}
    for k,a in x.items():
        if a == y[k]:
            continue
        ca,p=terms(a)
        cb,q=terms(y[k])
        errs = [(key[0],abs(p.get(key,0)-q.get(key,0))) for key in p.keys()|q.keys()]
        def maxerr(kind):
            return float(max((v for t,v in errs if kind==t),default=0))
        err = dict(topology=int(ca!=cb or p.keys()!=q.keys()), max_R_ohm=maxerr('R'),
                   max_C_fF=1000*maxerr('C'), total_C_fF=1000*maxerr('total'))
        if any(err.values()):
            diffs[m[k]]=err
    fields = ('topology','max_R_ohm','max_C_fF','total_C_fF')
    return diffs, dict(exact=not diffs,net_mismatches=len(diffs),
                       max_error={f:max((v[f] for v in diffs.values()),default=0) for f in fields},
                       mismatched_nets={f:sum(v[f]!=0 for v in diffs.values()) for f in fields})


def run(args):
    d=args.work/args.core
    src=args.eco/args.core
    s=json.loads((d/'run.json').read_text())
    times = {}
    for log in ('before.log','run.log'):
        data=(d/'result'/log).read_text()
        for tag,key,val in re.findall(r'INC45 (\w+) (\w+) (\d+)',data):
            times[tag,key] = int(val)
    s['rcx_s']=sum(times[k,'DONE']-times[k,'RCX'] for k in ('before','after'))/1000
    s['load_s']=sum(times[k,'RCX']-times[k,'LOAD'] for k in ('before','after'))/1000
    start=now()
    parent=src/s['parent']/'audit/result/final.spef'
    if sha(parent)!=s['input_sha256']['parent_spef']:
        raise ValueError('parent changed')
    preview=d/'preview.spef'
    before,after=[d/'result'/(key+'.spef') for key in ('before','after')]
    s.update(merge(parent,before,after,preview))
    s['merge_s']=round(now()-start,4)
    s['wall_s']=round(s['prepare_s']+s['host_extraction_s']+s['merge_s'],4)
    s.update(decision='preview_only',requires_full_validation=True)
    dest=args.output/args.core
    write(d/'preview.json',s)
    if args.compare:
        start=now()
        ref=src/s['child']/'audit/result'
        diffs,metrics=compare(preview,ref/'final.spef')
        s.update(metrics)
        log=(ref/'run.log').read_text()
        tm={k:int(v) for k,v in re.findall(r'MERIDIAN (\w+) (\d+)',log)}
        s.update(full_rcx_s=tm['STA']-tm['RCX'],full_load_s=tm['RCX']-tm['LOAD'],
                 reference_sha256=sha(ref/'final.spef'),compare_s=round(now()-start,4))
        write(dest/'diffs.json',diffs)
        write(dest/'result.json',s)
    print(json.dumps({k:v for k,v in s.items() if k not in ('input_sha256','edited')}))


if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('core',choices=PARENTS)
    p.add_argument('--eco',type=Path,default=ROOT.parent/'openeco45')
    p.add_argument('--work',type=Path,default=ROOT.parent/'inc_rc45')
    p.add_argument('--output',type=Path,default=ROOT/'results/incremental45/rc')
    p.add_argument('--compare',action='store_true',help='only after writing preview, open full child SPEF for evaluation')
    run(p.parse_args())
