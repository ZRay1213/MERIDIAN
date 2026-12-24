"""Exact signed bilinear checking on Yosys proc/memory_map word netlists.

A symbolic data word is an integer polynomial over streaming signed INT8 input
variables. Every required signed width is checked before interpreting its bits.
Reject unsupported logical rewrites instead of guessing their meaning.
"""
import argparse,csv,hashlib,json,re,sys,tempfile,subprocess as sp
from collections import Counter
from pathlib import Path
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from matmul import generate,variants,shape
if not __debug__:raise RuntimeError('Enable Python assertions')

# Canonical polynomials are tuples of (sorted monomial, signed coefficient).
def norm(p):
    if not any(p.values()):return 0
    return tuple(sorted((k,v) for k,v in p.items() if v))
def sym(i):return (((i,),1),)
def poly(a):
    if type(a)==int:
        assert a==0
        return ()
    return a
def arithmetic(kind,a,b):
    if a is None or b is None:return None
    if type(a)==type(b)==int:
        return {'$add':a+b,'$sub':a-b,'$mul':a*b}[kind]
    p=Counter()
    if kind=='$mul':
        for x,u in poly(a):
            for y,v in poly(b):
                assert len(x)==len(y)==1
                p[tuple(sorted(x+y))]+=u*v
    else:
        for t,u in poly(a):p[t]+=u
        for t,v in poly(b):p[t]+=v if kind=='$add' else -v
    return norm(p)
def check_range(v,w):
    assert isinstance(v,tuple)
    lo=hi=0
    for t,c in v:
        a,b={1:(-128,127),2:(-16256,16384)}[len(t)]
        lo+=min(a*c,b*c);hi+=max(a*c,b*c)
    assert -(1<<(w-1)) <= lo <= hi < 1<<(w-1),('width',w,lo,hi,v)
def bits(value,w):
    if value is None:return [None]*w
    if type(value)==int:return [(value>>i)&1 for i in range(w)]
    check_range(value,w)
    return [(value,i) for i in range(w)]
def word(data,signed):
    if None in data:return None
    if all(type(a)==int for a in data):
        return sum(x<<i for i,x in enumerate(data))-(int(signed)*data[-1]<<len(data))
    assert signed and isinstance(data[0],tuple) and isinstance(data[-1],tuple)
    value=data[0][0]
    w=data[-1][1]+1
    assert 1<=w<=len(data)
    assert all(x==(value,min(i,w-1)) for i,x in enumerate(data)),('non-contiguous word',w)
    check_range(value,w)
    return value
class Net:
    def __init__(self,mod):
        self.p={k:port['bits'] for k,port in mod['ports'].items()}
        assert len(self.p['pixel'])==8 and len(self.p['result'])==32
        self.ctrl={k:v['bits'] for k,v in mod['netnames'].items() if k in ('step','row','col')}
        self.ov=self.p['out_valid'][0]
        self.ff={};self.driver={};self.mul=0
        for cell in mod['cells'].values():
            io=cell['connections']
            par={k:int(v,2) for k,v in cell['parameters'].items()}
            typ=cell['type']
            if typ=='$dff':
                assert io['CLK']==self.p['clk'] and par['CLK_POLARITY']==1
                self.ff.update(zip(io['Q'],io['D'],strict=True))
            else:
                assert typ in ('$mux','$or','$not','$add','$mul','$sub','$lt','$ge','$eq','$logic_not','$logic_and'),typ
                assert all(self.ov not in wires for k,wires in io.items() if k!='Y')
                self.mul+=int(typ=='$mul')
                for w in io['Y']:
                    assert w not in self.driver
                    self.driver[w]=typ,par,io
        assert self.ov in self.ff and self.ov not in self.ff.values()
        assert 'step' in self.ctrl
        self.ctrlbits=sum(self.ctrl.values(),[])
        assert all(q in self.ff for q in self.ctrlbits+self.p['result'])
    def edge(self,state,rst,valid,x):
        cache={'1':1,'0':0,'x':None,**state}
        for k,v in [('pixel',x),('rst',rst),('in_valid',valid)]:
            wires=self.p[k]
            cache.update(zip(wires,bits(v,len(wires)),strict=True))
        def evaluate(w):
            if w in cache:return cache[w]
            kind,p,io=self.driver[w]
            def pin(k):return [evaluate(b) for b in io[k]]
            width=len(io['Y'])
            if kind=='$mux':
                s=pin('S')
                assert s in ([0],[1],[None])
                if s==[None]:
                    y=[a if a==b else None for a,b in zip(pin('A'),pin('B'),strict=True)]
                else:y=pin('B' if s==[1] else 'A')
            elif kind=='$not':
                a=pin('A')
                assert len(a)==width and all(q in (0,1,None) for q in a)
                y=[None if q is None else 1-q for q in a]
            elif kind=='$or':
                # This is a one-hot mux in the paired input correction logic.
                # Each wire is handled independently, without assuming one-hotness.
                y=[]
                for a,b in zip(pin('A'),pin('B'),strict=True):
                    if a==0:y.append(b)
                    elif b==0:y.append(a)
                    elif a==1 or b==1:y.append(1)
                    elif a==b:y.append(a)
                    elif a is None or b is None:y.append(None)
                    else:raise AssertionError("unexpected OR on two live expressions")
            else:
                signed=p['A_SIGNED']
                a=word(pin('A'),signed)
                b=0
                if kind!='$logic_not':
                    assert signed==p['B_SIGNED']
                    b=word(pin('B'),signed)
                if a is None or b is None:z=None
                elif kind in ('$add','$sub','$mul'):
                    z=arithmetic(kind,a,b)
                    if isinstance(z,tuple):assert signed
                else:
                    assert type(a)==type(b)==int and width==1
                    z=int({'$eq':a==b,'$ge':a>=b,'$lt':a<b,'$logic_and':bool(a and b),'$logic_not':not a}[kind])
                y=bits(z,width)
            cache.update(zip(io['Y'],y,strict=True))
            return cache[w]
        return {q:evaluate(d) for q,d in self.ff.items()}
    def verify(self,m,k,n,early):
        def val(st,name):return word([st[b] for b in self.ctrl[name]],False)
        unknown={q:None for q in self.ff}
        reset=self.edge(unknown,1,None,None)
        assert all(reset[q]==0 for q in self.ctrlbits+[self.ov]),'reset'
        # At a frame boundary the data state may be arbitrary.
        st={**unknown,**dict.fromkeys(self.ctrlbits,0)}
        ab=m*k+k*n
        first=ab-n if early else ab
        width=first+m*n
        for i in range(width):
            assert val(st,'step')==i
            # A stall holds each data FF, even one not observable until later.
            marker={q:('hold',q) for q in self.ff}
            for q in self.ctrlbits:marker[q]=st[q]
            stall=self.edge(marker,0,0,None)
            assert stall=={**marker,self.ov:0},('stall',i)
            st=self.edge(st,0,1,sym(i))
            assert st[self.ov]==int(i>=first),('out_valid',i+1)
            if i>=first:
                row,col=divmod(i-first,n)
                wanted=tuple(((row*k+j,m*k+j*n+col),1) for j in range(k))
                got=word([st[b] for b in self.p['result']],True)
                assert got==wanted,('coefficients',i+1,got,wanted)
        assert all(st[q]==0 for q in self.ctrlbits),'frame wrap'
        return width
def check(src,m,k,n,variant):
    with tempfile.TemporaryDirectory(dir=here) as tmp:
        d=Path(tmp)
        (d/'rtl.sv').write_text(src)
        cmd='read_verilog -sv rtl.sv; hierarchy -top stencil; proc; memory_collect; memory_map; opt_clean; check -assert; write_json model.json'
        sp.run(['yosys','-Q','-q','-p',cmd],cwd=d,check=True,stdout=sp.PIPE,stderr=sp.PIPE)
        model=json.loads((d/'model.json').read_text())
    net=Net(model['modules']['stencil'])
    width=net.verify(m,k,n,variant=='early')
    return dict(m=m,k=k,n=n,variant=variant,accepted=width,first_result=width-m*n+1,output_forms=m*n,terms=m*k*n,stall_positions=width,reset='pass',wrap='pass',rtl_multiplier_nodes=net.mul,sha256=hashlib.sha256(src.encode()).hexdigest(),yosys=model['creator'])
