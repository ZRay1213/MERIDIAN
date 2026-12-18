from pathlib import Path as P
import json,sys,os,shutil,hashlib,re,subprocess as sp,itertools as it,random,csv,time
BASE=P(__file__).resolve().parent
os.environ['PYTHONDONTWRITEBYTECODE']='1'
os.environ['PYTHONIOENCODING']='utf-8'
def put(p,s):
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_bytes(s.encode())
def dump(p,x):put(p,json.dumps(x,indent=2,ensure_ascii=False)+'\n')
def js(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rows(p,r):
    with p.open('w',newline='')as f:
        w=csv.DictWriter(f,list(r[0]));w.writeheader();w.writerows(r)
def cmd(d,tag,args,ok=(0,),limit=270):
    a=sp.run([shutil.which(args[0])or args[0],*map(str,args[1:])],cwd=d,timeout=limit,stdout=sp.PIPE,stderr=sp.STDOUT,text=True,encoding='utf8',errors='replace')
    put(d/(tag+'.log'),a.stdout)
    if a.returncode not in ok:raise RuntimeError(f'{d.name}/{tag} {a.returncode}\n{a.stdout[-850:]}')
    return a.stdout
class Target:
    def __init__(self,model):
        self.p=sp.Popen([sys.executable,str(BASE/'oracle.py'),str(model.resolve())],stdin=sp.PIPE,stdout=sp.PIPE,text=True)
    def ask(self,b):
        self.p.stdin.write(json.dumps(b)+'\n');self.p.stdin.flush()
        a=json.loads(self.p.stdout.readline());assert len(a)==len(b)
        return a
    def close(self):
        self.p.stdin.close()
        assert self.p.wait(timeout=10)==0
ALPH='RPFLX'
def raw(w):
    a=bytearray(512);a[180:184]=w.to_bytes(4,'little');return a.hex()
def probe(word,base=0x12345600):
    # Unique low bytes turn data-source selection into a meaningful observation.
    actions=[];physical=base;bus=[]
    for j,a in enumerate(word,1):
        if a=='L':
            physical=0x67000000+j;actions.append([-1,0,raw(physical)])
        elif a=='X':actions.append([44,0,0])
        elif a=='R':actions.append([45,0,0])
        else:
            m=1 if a=='P' else 15
            v=0x9abc0000+j
            physical=(physical&0xffffff00|j) if m==1 else v
            actions.append([45,m,v])
        bus.append(physical)
    return dict(image=raw(base),events=actions),bus
def teach(word,resp,base=0x12345600):
    _,bus=probe(word,base)
    D=None;read=iter(resp);obs={}
    for j,c in enumerate(word):
        if c=='X':assert next(read)==0
        if c!='R':continue
        y=next(read);cur=bus[j]
        if y!=cur and y!=D:raise ValueError('answer outside register language')
        if cur!=D:obs[word[:j]]=int(y!=cur)
        D=y
    return obs
def predict(h,w):
    s=0;last=None;out=[]
    for j,c in enumerate(w):
        if c=='R':
            if not h['out'][s]:last=j
            out.append(last)
        s=h[c][s]
    return out
def step(s,a,h):return h[a][s]
def bit(i,n=2):return '#b'+format(i,'0'+str(n)+'b')
def shortest(a,b):
    seen=set();todo=[(0,0,True,'')]
    for x,y,div,w in todo:
        if (x,y,div) in seen:continue
        seen.add((x,y,div))
        if div and a['out'][x]!=b['out'][y]:return w+'R'
        for c in ALPH:
            change=True if c in 'PFL' else (div if c=='X' else div and bool(a['out'][x]))
            todo.append((a[c][x],b[c][y],change,w+c))
    return None
