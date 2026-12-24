"""Check a geometric ECO without repeating an identical netlist proof or simulation."""
import argparse,shutil,re
from pathlib import Path
from compare45 import sha,js,require,read,save
from eco_tree45 import tree,check_tree
from openroad_loop45 import validate

def prepare(p,base):
    require(sha(p/'final.v')==sha(base/'final.v')==js(base/'cec/result.json')['mapped'],'changed logic')
    archived=js(base/'audit/inputs.json')
    require(archived['netlist']==sha(p/'final.v') and archived['post.saif']==sha(base/'audit/input/post.saif'),'changed activity')
    if not (p/'audit/inputs.json').exists():
        text=read(p/'final.def')
        changed={e['net']for e in js(p/'edits.json')['edits']if 'net'in e}
        for row in text.split('\nNETS ')[1].split('END NETS')[0].split(';')[1:]:
            if not row.strip()or row.split()[1]not in changed:continue
            head,*lines=re.split(r'\s+(?:\+ ROUTED|NEW) ',row.rstrip())
            norm=tree(lines)
            check_tree(norm,len(re.findall(r'\( (\w+) (\w+) \)',head)))
            text=text.replace(row+';',head+'\n      + ROUTED '+'\n      NEW '.join(norm)+' ;',1)
        (p/'final.def').write_bytes(text.encode())
        for name in ['cec/result.json','cec/cec.log','cec/reference.ys','cec/mapped.ys','commits.json','activity.json','audit/input/post.saif','audit/inputs.json','audit/mapped.json']:
            (p/name).parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(base/name,p/name)
        save(p/'reused.json',dict(netlist=sha(p/'final.v'),proof=sha(base/'cec/result.json'),trace=sha(base/'commits.json'),pin_saif=archived['post.saif']))
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('core')
    parser.add_argument('--work',type=Path,required=True)
    parser.add_argument('--base',required=True)
    parser.add_argument('--tag',required=True)
    parser.add_argument('--vm',action='store_true')
    args=parser.parse_args()
    root=args.work.resolve()/args.core
    p=root/args.tag
    prepare(p,root/args.base)
    require(validate(args.core,p,args.vm,True),'unclosed')
