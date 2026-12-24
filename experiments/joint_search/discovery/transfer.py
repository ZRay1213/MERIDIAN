"""Online feedback, baseline-only control and online control without learned primitives."""
from library import *
from competitors import physical_trial

def apply(base,key,raw):
    q=read(base/'task.json');b=result(base/'baseline')['metrics']
    try:
        spec,formal=complete(q,raw)
        formal.update(prove_math(q,spec))
    except (ValueError,TypeError,KeyError,AssertionError,IndexError) as exc:
        return dict(name=key,raw=raw,formal=dict(status='rejected',error=str(exc)[:140]),spec=None,observation=dict(failed=['formal']))
    rec=physical_trial(base,key,spec)
    return dict(name=key,raw=raw,spec=spec,formal=formal,observation=observations(rec,b))

def compete(base,arm,lib,queue):
    q=read(base/'task.json');b=result(base/'baseline')['metrics']
    rules=[] if arm=='no_library' else applicable(q,lib)
    hist=[]
    for i in range(1,CFG['budget']):
        key=arm+'_'+str(i)
        if i==1 and rules:
            slot=apply(base,key,rules[0]['proposal'])
            slot['primitive']=rules[0]['id']
        else:
            x=prompt(q,b,hist,rules,73019+i,arm=='frozen')
            # Identical initial requests share a response. Later requests are per-arm.
            token=base.name+'_'+('start' if i==1 else key)
            if i==1:
                with queue_lock:reply=infer(queue,token,x)
            else:reply=infer(queue,token,x)
            try:raw=json.loads(reply['message']['content'])
            except json.JSONDecodeError:raw=reply['message']['content']
            slot=apply(base,key,raw)
            slot['query']=token
        hist.append(slot);save(base/(arm+'.json'),hist)
        print('decision',base.name,key,slot['formal']['status'][:12],flush=True)
    return hist

import threading
queue_lock=threading.Lock()
def run(root,n):
    lib=read(root/'library.json');digest=sha(root/'library.json')
    cases=[root/f.stem for f in inputs('holdout')]
    jobs=[(d,a)for d in cases for a in ('llm','frozen','no_library')]
    random.Random(624).shuffle(jobs)
    parallel(jobs,lambda da:compete(*da,lib,root.parent/'queue'),n)
    assert sha(root/'library.json')==digest
if __name__=='__main__':run(Path(sys.argv[1]).resolve(),int(sys.argv[2]))
