"""Signed int8, one scalar result per RV32 launch. No precomputed outputs in the ROM."""
from common import *
def check(v,why):
    if not v:raise ValueError(why)
def vec(v):
    check(isinstance(v,list) and 1<=len(v)<=192 and all(type(x)==int and -128<=x<=127 for x in v),'expected 1..192 signed int8 elements')
    return v
def matrix(m):
    check(type(m)==list and 1<=len(m)<=192,'bad matrix')
    n=len(vec(m[0]))
    check(all(len(vec(r))==n for r in m),'ragged matrix')
    return len(m),n
def make_image(a,b,arch='mul8'):
    def addi(rd,rs,i):return (i&4095)<<20|rs<<15|rd<<7|0x13
    code_base = 128 if arch == 'ibex' else 0
    data_a = 256 if arch == 'ibex' else 128
    data_b = 384 if arch == 'ibex' else 320
    check(len(a)==len(b) and len(a)<=data_b-data_a and data_b+len(b)<=512,
          f'{arch} vector windows would overlap or exceed 512 B')
    d=-28
    branch=(d>>12&1)<<31|(d>>5&63)<<25|29<<15|0x1000|(d>>1&15)<<8|(d>>11&1)<<7|0x63
    fw=[addi(10,0,data_a),addi(11,0,data_b),addi(12,0,96),addi(28,0,0),addi(29,0,len(a)),
        0x00050283,0x00058303,0x026283b3,0x007e0e33,addi(10,10,1),addi(11,11,1),addi(29,29,-1),
        branch,0x01c62023,0x00100073]
    img=bytearray(512)
    for k,x in enumerate(fw):img[code_base+4*k:code_base+4*k+4]=x.to_bytes(4,'little')
    for addr,v in [(data_a,a),(data_b,b)]:img[addr:addr+len(v)]=bytes(x&255 for x in v)
    return [int.from_bytes(img[i:i+4],'little') for i in range(0,512,4)]
def lower_tasks(src,arch='mul8'):
    tests=[];shapes=[]
    check(type(src)==dict and set(src)=={'tasks'} and type(src['tasks'])==list and src['tasks'],'expected tasks array')
    for idx,t in enumerate(src['tasks']):
        check(set(t)=={'op','a','b'},'task expects op,a,b only')
        op=t['op'];a=t['a'];b=t['b'];start=len(tests)
        def emit(i,j,x,y,value):
            check(len(x)==len(y) and len(x)<=192,'invalid reduction')
            check(value==sum(v*w for v,w in zip(x,y)),'lowering mismatch')
            tests.append(dict(id=len(tests),task=idx,op=op,row=i,col=j,n=len(x),a=x,b=y,words=make_image(x,y,arch),gold=value))
        if op=='dot':
            check(len(vec(a))==len(vec(b)),'dot mismatch')
            shape=[1,1];emit(0,0,a,b,sum(a[k]*b[k] for k in range(len(a))))
        elif op=='matmul':
            m,k=matrix(a);z,n=matrix(b);check(k==z,'matmul dimensions')
            shape=[m,n]
            for i in range(m):
                for j in range(n):emit(i,j,a[i],list(zip(*b))[j],sum(a[i][r]*b[r][j] for r in range(k)))
        elif op=='conv2d':
            m,n=matrix(a);h,w=matrix(b)
            check(m>=h and n>=w and h*w<=192,'valid cross-correlation bounds')
            shape=[m-h+1,n-w+1]
            for i in range(shape[0]):
                for j in range(shape[1]):
                    emit(i,j,[e for row in a[i:i+h] for e in row[j:j+w]],sum(b,[]),
                         sum(a[i+u][j+v]*b[u][v] for u in range(h) for v in range(w)))
        elif op=='fir':
            n,k=len(vec(a)),len(vec(b));check(n>=k,'fir bounds')
            shape=[1,n-k+1]
            for j in range(n-k+1):emit(0,j,a[j:j+k],b[::-1],sum(b[t]*a[j+k-1-t] for t in range(k)))
        else:raise ValueError('unsupported op '+str(op))
        shapes.append(dict(task=idx,op=op,shape=shape,first=start,count=len(tests)-start))
    return tests,shapes
def product_unit():
    return """module chip(input wire clk,resetn,issue,input wire [31:0] x,y,output wire [31:0] z,output reg done);
 wire signed [7:0] lhs=x[7:0],rhs=y[7:0];
 reg signed [15:0] product;
 always @(posedge clk) begin
    if (!resetn) begin done<=0; product<=0; end
    else begin
       done<=issue && !done;
       if(issue && !done) product<=lhs*rhs;
    end
 end
 assign z={{16{product[15]}},product};
endmodule
"""
def design(h,arch):
    from synth import synth
    link,soc=synth(h,'bin',arch)
    if arch=='mul8':
        # Only the MUL executed by signed LB/LB firmware can reach this port.
        soc=soc[:soc.index('module chip(')]+product_unit()+soc[soc.index('module system('):]
    elif arch!='ibex':raise ValueError(arch)
    return link,soc
