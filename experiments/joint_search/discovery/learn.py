from language import *
def ask(base,arm,queue,rounds,rules,seed,frozen=False):
    q=read(base/'task.json');b=result(base/'baseline')['metrics']
    hist=[]
    for i in range(rounds):
        key=arm+'_'+str(i+1)
        x=prompt(q,b,hist,rules,seed+i,frozen)
        name=base.name+'_'+key
        reply=infer(queue,name,x)
        print(name,'tokens',reply['eval_count'],flush=True)
        raw=reply['message']['content']
        try:
            raw=json.loads(raw)
            spec,status=complete(q,raw)
        except (ValueError,AssertionError,KeyError,TypeError) as e:
            rec=dict(name=key,metrics=dict(feasible=False,checks=dict(formal=False)))
            spec=None;status=dict(status='rejected',error=str(e)[:170])
        else:rec=run_one(base,key,spec)
        hist.append(dict(name=key,raw=raw,spec=spec,formal=status,observation=observations(rec,b)))
        save(base/(arm+'.json'),hist)
    return hist
def train_one(d):
    return ask(d,'learn',d.parent.parent/'queue',CFG['train_rounds'],[],20153)
if __name__=='__main__':
    r=Path(sys.argv[1]).resolve()
    parallel([r/f.stem for f in inputs('train')],train_one,4)
