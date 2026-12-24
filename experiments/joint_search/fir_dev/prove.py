"""Verify exact linear semantics of emitted FIR RTL at the Yosys coarse-cell stage.
Run with python3 -B fir_dev/prove.py. The probe is specific to this generator.
"""
from pathlib import Path
import csv,hashlib,json,subprocess,sys,tempfile
dev=Path(__file__).resolve().parent
root=dev.parent
sys.path.insert(0,str(root))
import fir
if not __debug__:raise RuntimeError('Run with assertions enabled')

def fits(v,w):
    lo=sum(min(-128*c,127*c) for c in v)
    hi=sum(max(-128*c,127*c) for c in v)
    assert -(1<<(w-1))<=lo<=hi<(1<<(w-1)),('overflow',lo,hi,w)

def pack(x,w):
    if x is None:return [None]*w
    if type(x)==int:return [(x>>i)&1 for i in range(w)]
    fits(x,w)
    return [(x,i)for i in range(w)]

def unpack(bits,signed):
    if None in bits:return None
    if all(type(b)==int for b in bits):
        return sum(b<<i for i,b in enumerate(bits))-((int(signed)*bits[-1])<<len(bits))
    assert signed
    i=0
    while bits[i]==0:i+=1
    data=bits[i:];v=data[0][0]
    width=data[-1][1]+1
    assert 1<=width<=len(data)
    assert all(b==(v,min(width-1,j)) for j,b in enumerate(data))
    fits(v,width)
    shifted=tuple(x<<i for x in v)
    fits(shifted,len(bits))
    return shifted

def arith(op,x,y,signed):
    if op=='$mul' and (x==0 or y==0):return 0
    if x is None or y is None:return None
    if type(x)==type(y)==int:
        return {'$ge':int(x>=y),'$eq':int(x==y),'$logic_not':int(not x),
                '$logic_and':int(bool(x and y)),'$add':x+y,'$neg':-x,'$mul':x*y,'$sub':x-y}[op]
    assert signed
    if op=='$neg':return tuple(-a for a in x)
    if op=='$mul':
        if type(x)==int:x,y=y,x
        assert type(y)==int
        return tuple(a*y for a in x)
    assert op in ('$add','$sub')
    if x==0:x=(0,)*len(y)
    if y==0:y=(0,)*len(x)
    assert isinstance(x,tuple) and isinstance(y,tuple)
    s=1 if op=='$add' else -1
    return tuple(a+s*b for a,b in zip(x,y,strict=True))

class Model:
    def __init__(self,mod):
        self.p={k:v['bits']for k,v in mod['ports'].items()}
        assert len(self.p['pixel'])==8 and len(self.p['result'])==32
        self.ov=self.p['out_valid'][0]
        self.pos=mod['netnames']['pos']['bits']
        self.regs={}; self.logic={}
        for cell in mod['cells'].values():
            op=cell['type']; pins=cell['connections']
            meta={k:int(v,2)for k,v in cell['parameters'].items()}
            if op=='$dff':
                assert pins['CLK']==self.p['clk'] and meta['CLK_POLARITY']==1
                self.regs.update(zip(pins['Q'],pins['D'],strict=True))
                assert self.ov not in pins['D']
            else:
                assert op in ('$mul','$add','$sub','$neg','$logic_and','$logic_not','$eq','$ge','$mux'),op
                assert all(self.ov not in pins[k] for k in pins if k!='Y')
                for q in pins['Y']:
                    assert q not in self.logic
                    self.logic[q]=op,pins,meta
        assert all(q in self.regs for q in self.pos+[self.ov]+self.p['result'])

    def step(self,state,rst,valid,pixel):
        env={'1':1,'0':0,'x':None,**state}
        for name,value in (('rst',rst),('in_valid',valid),('pixel',pixel)):
            env.update(zip(self.p[name],pack(value,len(self.p[name])),strict=True))
        def visit(w):
            if w in env:return env[w]
            op,pins,p=self.logic[w]
            pin=lambda key:[visit(t) for t in pins[key]]
            if op=='$mux':
                s=pin('S')
                if s in ([0],[1]):result=pin('A' if not s[0] else 'B')
                else:
                    assert s==[None]
                    result=[a if a==b else None for a,b in zip(pin('A'),pin('B'),strict=True)]
            else:
                s=p['A_SIGNED']; a=unpack(pin('A'),s)
                b=0
                if 'B' in pins:
                    assert p['B_SIGNED']==s
                    b=unpack(pin('B'),s)
                result=pack(arith(op,a,b,s),len(pins['Y']))
            env.update(zip(pins['Y'],result,strict=True))
            return env[w]
        return {q:visit(d)for q,d in self.regs.items()}

    def prove(self,n,b):
        pos=lambda st:unpack([st[w]for w in self.pos],False)
        arbitrary=dict.fromkeys(self.regs,None)
        reset=self.step(arbitrary,1,None,None)
        assert pos(reset)==0 and reset[self.ov]==0
        state={**arbitrary,**dict.fromkeys(self.pos,0)}
        count=0
        for i in range(n):
            assert pos(state)==i
            # Tags check literal bit holds whenever input acceptance is paused.
            marked={q:('stored',q) for q in self.regs}
            for q in self.pos:marked[q]=state[q]
            assert self.step(marked,0,0,None)=={**marked,self.ov:0}
            state=self.step(state,0,1,tuple(int(i==j)for j in range(n)))
            assert state[self.ov]==int(i>=len(b)-1),('valid',i)
            if state[self.ov]:
                v=unpack([state[q] for q in self.p['result']],True)
                expected=tuple(b[i-j] if 0<=i-j<len(b) else 0 for j in range(n))
                if v==0:v=(0,)*n
                assert v==expected,('coefficients',i,v,expected)
                count+=1
        assert pos(state)==0 and count==n-len(b)+1
        return count

def prove(task,variant,rtl=None):
    rtl=rtl or fir.generate(task,variant)
    with tempfile.TemporaryDirectory(dir=dev)as s:
        path=Path(s)
        (path/'top.sv').write_text(rtl)
        cmd='read_verilog -sv top.sv; hierarchy -top stencil; proc; opt_clean; check -assert; write_json model.json'
        subprocess.run(['yosys','-q','-p',cmd],cwd=path,check=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
        model=Model(json.loads((path/'model.json').read_text())['modules']['stencil'])
    return model.prove(len(task['a']),task['b'])
