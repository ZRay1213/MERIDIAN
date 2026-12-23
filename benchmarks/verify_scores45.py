"""Recompute all task scores from the frozen RTL, firmware and paired raw traces."""
import argparse
from pathlib import Path
import csv
import hashlib
import re
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED
from score45 import cases, DEST, DEFAULT, CORES, sha, js, oracle, lower_tasks, require
from mul_observer import validate

def bundle(base):
    dst=base/'scores'
    with ZipFile(dst/'traces.zip','w') as archive:
        for core in CORES:
            for suite,_ in cases():
                for mode in ['before','after']:
                    for f in ['rtl.log','commits.csv','images.hex']:
                        key=f'{core}/{suite}/{mode}/{f}'
                        data=(dst/core/suite/'flow/results'/mode/f).read_bytes()
                        archive.writestr(ZipInfo(key),data,compress_type=ZIP_DEFLATED)

def verify(base,core,z):
    r=base/core
    s=base/'scores'/core
    scores=js(s/'scores.json')
    hashes=js(s/'hashes.json')
    tasks=list(csv.DictReader((s/'tasks.csv').read_text().splitlines()))
    index={(t['suite'],int(t['id'])):t for t in tasks}
    require(len(index)==len(tasks)==sum(len(a['tasks']) for _,a in cases()),'task inventory')
    arch=js(r/'spec.json')['backend']
    for suite,src in cases():
        require(src==js(s/suite/'input.json'),'changed tasks')
        keep=[]
        for i,t in enumerate(src['tasks']):
            rec=index[suite,i]
            try: lower_tasks(dict(tasks=[t]),arch)
            except ValueError as e:
                require(rec['status']=='unsupported' and core=='ibex' and suite=='bounds45'
                        and len(t['a']) in [129,192] and 'overlap' in str(e),'unexpected rejection')
            else: keep.append(i)
        batch,shapes=lower_tasks(dict(tasks=[src['tasks'][i] for i in keep]),arch)
        for key,design in [('before',DEFAULT/core),('after',r)]:
            digests=hashes[suite+'/'+key]
            require(sha(design/'flow/results/Abin/soc.sv')==digests['soc.sv'],'RTL mismatch')
            trace={f:z.read(f'{core}/{suite}/{key}/{f}') for f in ['rtl.log','commits.csv','images.hex']}
            for f,content in trace.items():
                require(hashlib.sha256(content).hexdigest()==digests[f],'corrupt trace '+f)
            if key=='before': first=trace
            else: require(first==trace,'paired traces differ')
        require([int(x,16) for x in trace['images.hex'].split()]==[v for t in batch for v in t['words']],'firmware mismatch')
        log=trace['rtl.log'].decode()
        validate(log,batch)
        commits=re.findall(r'COMMIT (\d+) (\d+) (\S+)',log)
        events=re.findall(r'EVENTS (\d+) (\d+) (\d+)',log)
        table=list(csv.DictReader(trace['commits.csv'].decode().splitlines()))
        require('FATAL' not in log and len(batch)==len(commits)==len(events)==len(table),'missing commit')
        for i,(t,(j,c,v),(k,q,m),row) in enumerate(zip(batch,commits,events,table)):
            require(i==int(j)==int(k)==int(row['id']) and int(q)==int(row['reads']) and
                    int(c)==int(row['cycles']) and int(m)==t['n']==int(row['muls']) and
                    int(v,16)==(t['gold']&0xffffffff) and int(row['actual'])==t['gold'],'trace mismatch')
        totals=dict(tasks=len(src['tasks']),passed=len(keep),outputs=0,muls=0,cycles=0,reads=0)
        for i,x in zip(keep,shapes,strict=True):
            group=table[x['first']:x['first']+x['count']]
            rec=index[suite,i]
            require(rec['status']=='pass' and rec['op']==x['op'] and
                    [int(a['actual']) for a in group]==oracle(src['tasks'][i]),'task answer')
            for name in ['muls','cycles','reads','outputs']:
                n=len(group) if name=='outputs' else sum(int(a[name]) for a in group)
                require(n==int(rec[name]),'task totals')
                totals[name]+=n
        require(scores[suite]==totals,'suite totals')
    print(core,len(index),'tasks, paired logs verified')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out',type=Path,default=DEST)
    p.add_argument('--pack',action='store_true')
    a=p.parse_args()
    if a.pack: bundle(a.out)
    with ZipFile(a.out/'scores/traces.zip') as z:
        for core in CORES: verify(a.out,core,z)
