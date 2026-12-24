"""Repair an LVS-identified overlap of a signal via stack with an unrelated M4 trunk."""
import argparse,re,time
from pathlib import Path
from collections import defaultdict
from compare45 import read,js,sha,save,require,CORES
from eco_tree45 import describe,seg

def repair(base,out):
    start=time.perf_counter()
    require(not out.exists(),'use a new output')
    results=base/'audit/result'
    evidence=js(results/'lvs.json')
    shorts=evidence['sample']['shorts']
    require(evidence['shorts']==len(shorts)>0 and not evidence['missing'] and not evidence['opens'],'expected localized shorts')
    design=read(base/'final.def')
    block=design.split('\nNETS ')[1].split('END NETS')[0]
    signals={s.split()[1]:s for s in block.split(';')[1:]if s.strip()}
    touched={k for group in shorts for k in group}
    changes=[]
    for pair in shorts:
        require(len(pair)==2,'ambiguous group')
        solved=False
        for k,other in (pair,pair[::-1]):
            lines=signals[k]
            for m in re.finditer(r'metal3 \( (\d+) (\d+) \) via3_2',lines):
                x,y=map(int,m.groups())
                old3=m[0];old4=f'metal4 ( {x} {y} ) via4_0'
                if old4 not in lines or f'metal5 ( {x} {y} ) via5_0' not in lines:continue
                trunk=re.findall(r'metal4 \( '+str(x)+r' (\d+) \) \( \* (\d+) \)',signals[other])
                if not any(min(int(b),int(t))<=y<=max(int(b),int(t)) for b,t in trunk):continue
                edge=re.search(r'metal3 \( (\d+) '+str(y)+r' \) \( '+str(x)+r' \* \)',lines)
                if not edge:continue
                left=int(edge[1])
                obstacles=defaultdict(list)
                for label,net in signals.items():
                    if label==k:continue
                    for line in re.split(r'\s+(?:\+ ROUTED|NEW) ',net.strip())[1:]:
                        if not line.startswith(('metal2 ','metal3 ','metal4 ','metal5 ')):continue
                        a,b=describe(line)
                        if min(a[0],b[0])>x+900 or max(a[0],b[0])<left-900 or min(a[1],b[1])>y+900 or max(a[1],b[1])<y-900:continue
                        for z in range(max(a[2],3),b[2]+1):
                            w=140 if z>3 or a[2]!=b[2] else 70
                            h=140 if z>3 else 70
                            obstacles[z].append((min(a[0],b[0])-w,min(a[1],b[1])-h,max(a[0],b[0])+w,max(a[1],b[1])+h))
                def clear(z,l,r,h,space):
                    return all(max(l-u,a-r,0)**2+max(y-h-v,b-y-h,0)**2>=space**2 for a,b,u,v in obstacles[z])
                for u in range(x-560,left+420,-560):
                    if not (clear(3,u-140,u+140,70,140) and clear(4,u-140,u+140,140,280)and clear(5,u-140,x+140,140,280)):continue
                    upd=lines.replace(edge[0],seg((left,y,3),(u,y,3)))
                    upd=upd.replace(old3,f'metal3 ( {u} {y} ) via3_2').replace(old4,
                        f'metal4 ( {u} {y} ) via4_0\n      NEW metal5 ( {u} {y} ) ( {x} * )')
                    changes.append(dict(signal=k,crossing=other,from_xy=[x,y],to_xy=[u,y],from_layer=3,to_layer=5))
                    design=design.replace(lines,upd,1)
                    signals[k]=upd
                    solved=True
                    break
                if solved:break
            if solved:break
        require(solved,'unresolved '+str(pair))
    out.mkdir()
    (out/'final.def').write_bytes(design.encode())
    (out/'final.v').write_bytes((base/'final.v').read_bytes())
    require(sha(out/'final.v')==sha(base/'final.v') and sha(out/'final.def')!=sha(base/'final.def'),'geometry only')
    save(out/'edits.json',dict(source=sha(base/'final.def'),report=sha(results/'lvs.json'),edits=changes,seconds=time.perf_counter()-start))
    print(changes,flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('core',choices=CORES)
    p.add_argument('--work',type=Path,required=True)
    p.add_argument('--from-tag',required=True)
    p.add_argument('--tag',required=True)
    args=p.parse_args()
    root=args.work.resolve()/args.core
    repair(root/args.from_tag,root/args.tag)
