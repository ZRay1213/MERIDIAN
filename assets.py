from pathlib import Path as P
import json,hashlib,sys,urllib.request,shutil
ROOT=P(__file__).resolve().parent
lock=json.loads((ROOT/'assets.lock.json').read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def ensure(name,item):
    target=ROOT/name
    if target.exists():
        if sha(target)!=item['sha256']:raise SystemExit('Refusing to overwrite modified asset '+name)
        return
    target.parent.mkdir(parents=True,exist_ok=True)
    if '--check' in sys.argv:raise SystemExit('Missing '+name)
    print(name,flush=True)
    temp=target.with_name(target.name+'.part')
    with urllib.request.urlopen(item['url'],timeout=180) as stream,temp.open('wb') as fd:
        shutil.copyfileobj(stream,fd)
    if sha(temp)!=item['sha256']:raise SystemExit('Unexpected digest '+name)
    temp.replace(target)
for path,item in lock.items():ensure(path,item)
print('SHA-256 OK',len(lock))
