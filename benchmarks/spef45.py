"""Cross-check each multi-terminal signal net against the SPEF name map."""
import argparse
from pathlib import Path
import re
from compare45 import CORES, DEFAULT, active_route, read, require, save, sha

def extract(d):
    layout=read(d/'final.def')
    spef=read(d/'final.spef')
    require('*DESIGN "meridian_soc"' in spef and 'DESIGN meridian_soc ;' in layout,'different top')
    norm=lambda n:n.replace('\\','')
    section=layout.split('\nNETS ')[1].split('END NETS')[0]
    rows=section.split('\n    - ')
    require(len(rows)-1==int(rows[0].split()[0]),'malformed DEF')
    expected={}
    for row in rows[1:]:
        head=row.split('+',1)[0]
        name=norm(head.split()[0])
        require(name not in expected,'duplicate DEF net')
        expected[name]=head.count('(')
    ref={token:norm(net) for token,net in re.findall(r'(?m)^(\*\d+)\s+(\S+)$',
         spef.split('*NAME_MAP')[1].split('*PORTS')[0])}
    entries=re.findall(r'(?m)^\*D_NET\s+(\S+)\s+(\S+)',spef)
    require(entries and len(entries)==spef.count('\n*END'),'incomplete SPEF')
    nets={ref.get(token,norm(token)):float(cap) for token,cap in entries}
    require(len(nets)==len(entries) and min(nets.values())>=0,'duplicate net or invalid cap')
    targets={n for n,k in expected.items() if k>=2}
    missing=sorted(targets-nets.keys())
    unexpected=sorted(nets.keys()-targets)
    return dict(def_sha256=sha(d/'final.def'),spef_sha256=sha(d/'final.spef'),
                def_total=len(expected),multi_pin=len(targets),one_pin=sum(k==1 for k in expected.values()),
                zero_pin=sum(k==0 for k in expected.values()),spef_nets=len(nets),
                matched=len(targets&nets.keys()),missing=len(missing),unexpected=len(unexpected),
                sample=[missing[:5],unexpected[:5]],passed=bool(targets and not missing and not unexpected))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out',type=Path,default=DEFAULT)
    args=p.parse_args()
    for name in CORES:
        base=args.out.resolve()/name/'native45'
        d,=[x for x in active_route(base).glob('result*') if x.is_dir() and 'MERIDIAN DONE' in read(x/'run.log')]
        result=extract(d)
        save(base/'spef-coverage.json',result)
        print(name,result)
        require(result['passed'],'SPEF and DEF differ')
