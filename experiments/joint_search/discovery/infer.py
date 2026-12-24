"""Serial queue for local Ollama. Only structured chat messages and schemas enter the model."""
import sys,time,json,urllib.request
from pathlib import Path
MODEL="qwen2.5-coder:7b"
URL="http://127.0.0.1:11434/api/"
def request(action,payload=None):
    data=None if payload is None else json.dumps(payload).encode()
    req=urllib.request.Request(URL+action,data=data,headers={"Content-Type":"application/json"})
    with urllib.request.urlopen(req,timeout=220) as resp:return json.load(resp)
def save(f,obj):
    tmp=f.with_suffix('.tmp');tmp.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n');tmp.replace(f)
def serve(queue):
    queue.mkdir(exist_ok=True,parents=True)
    tag=next(t for t in request('tags')['models'] if t['name']==MODEL)
    meta=dict(name=MODEL,digest=tag['digest'],version=request('version')['version'],details=tag['details'])
    save(queue/'model.json',meta)
    print(meta,flush=True)
    request('generate',{'model':MODEL,'prompt':'','keep_alive':'15m','stream':False})
    last=time.monotonic()
    while time.monotonic()-last<1500:
        requests=sorted(queue.glob('*.ask'),key=lambda f:f.stat().st_mtime_ns)
        todo=[f for f in requests if not f.with_suffix('.reply').exists()]
        if not todo:
            if (queue/'STOP').exists():break
            time.sleep(.15);continue
        f=todo[0];x=json.loads(f.read_text())
        body=dict(model=MODEL,messages=x['messages'],format=x['schema'],options=dict(seed=x['seed'],temperature=0.65,num_ctx=4096,num_predict=300),stream=False,keep_alive='15m')
        for retry in range(3):
            try:
                response=request('chat',body)
                assert response['done']
                break
            except Exception as exc:
                if retry==2:raise
                print(f.name,type(exc).__name__,flush=True);time.sleep(2)
        save(f.with_suffix('.reply'),response)
        print(f.name,response.get('eval_count'),round(response.get('total_duration',0)/1e9,3),flush=True)
        last=time.monotonic()
if __name__=='__main__':serve(Path(sys.argv[1]))
