"""Shape-specialized, dual-dynamic INT8 matrix multiplication RTL.

A frame accepts A by row, B by row, then one dummy per output by row.
Only the shape is compiled. Every signed byte comes from the live input.
"""
def shape(task):
    if task.get("op") != "matmul":
        raise ValueError("op must be matmul")
    a,b=task["a"],task["b"]
    if not a or not b or not a[0] or not b[0]:
        raise ValueError("empty matrix")
    m,k,n=len(a),len(b),len(b[0])
    if any(len(r)!=k for r in a) or any(len(r)!=n for r in b):
        raise ValueError("incompatible matrix dimensions")
    if 16384*k>=2**31:
        raise ValueError("possible signed INT32 overflow")
    return m,k,n

def variants(task):
    shape(task)
    return ["baseline","balanced","rotate","precompute"]

def _w(count):
    return max(1,(count-1).bit_length())

def _sw(terms):
    return 1+(16384*terms).bit_length()

def _choose(idx,choices):
    return "".join(f"({idx}=={j}) ? {v} : " for j,v in enumerate(choices[:-1]))+choices[-1]

def _winograd(lines,m,k,n):
    """Emit exact pair products. First 9x9 multiplier doubles as the load-time correction unit."""
    add=lines.append
    if k<4 or k%2:
        raise ValueError("winograd requires even K >= 4")
    r=k//2
    # The column correction is updated at every column of every odd B row.
    # The row correction is updated at every odd A column.
    ops=[]
    for i in range(m):
        for j in range(r):
            t=i*k+2*j+1
            ops.append((t,f"a[{t-1}]",f"ra[{i}]",j))
    for j in range(r):
        for i in range(n):
            t=(2*j+1)*n+i
            ops.append((m*k+t,f"b[{t-n}]",f"cb[{i}]",j))
    w=_sw(r)
    add(f" reg signed [{w-1}:0] ra[0:{m-1}], cb[0:{n-1}];")
    def pick(pairs):
        # Mutually exclusive per-step choices expressed as one-hot gates.
        return " | ".join(f"((step=={t}) ? {value} : 0)" for t,value in pairs)
    add(" wire signed [7:0] old = "+pick((t,u) for t,u,_,_ in ops)+";")
    add(f" wire signed [{w-1}:0] prevsum = "+pick((t,c) for t,_,c,j in ops if j)+";")
    add(f" wire signed [{w-1}:0] rowfix = "+_choose("row",[f"ra[{i}]" for i in range(m)])+";")
    add(f" wire signed [{w-1}:0] colfix = "+_choose("col",[f"cb[{i}]" for i in range(n)])+";")
    for j in range(k):
        x=_choose("row",[f"a[{i*k+j}]" for i in range(m)])
        y=_choose("col",[f"b[{j*n+i}]" for i in range(n)])
        add(f" wire signed [7:0] ax{j} = {x};")
        add(f" wire signed [7:0] by{j} = {y};")
    for j in range(r):
        p,q=2*j,2*j+1
        add(f" wire signed [8:0] u{j} = ax{p}+by{q};")
        add(f" wire signed [8:0] v{j} = ax{q}+by{p};")
        if j==0:
            add(" wire signed [8:0] u = emit ? u0 : old;")
            add(" wire signed [8:0] v = emit ? v0 : pixel;")
            add(" wire signed [17:0] pair0 = u * v;")
        else:
            add(f" wire signed [17:0] pair{j} = u{j} * v{j};")
    add(f" wire signed [{w-1}:0] newfix = prevsum + pair0;")
    add(" always @(posedge clk) if (in_valid) begin")
    for t,_,c,_ in ops:
        add(f"   if(step=={t}) {c}<=newfix;")
    add(" end")
    # Allocate enough room even before cancellation.
    width=1+(r*(65536+32768)).bit_length()
    add(f" wire signed [{width-1}:0] answer = "+" + ".join(f"pair{i}" for i in range(r))+" - rowfix - colfix;")
    return "answer"

def generate(task,variant):
    if variant not in variants(task) and variant not in ("early","winograd"):
        raise ValueError(f"unknown matmul variant {variant!r}")
    m,k,n=shape(task)
    la=m*k
    ab=la+k*n
    immediate=variant=="early"
    first=ab-n if immediate else ab
    length=first+m*n
    rotate=variant=="rotate"
    early=variant=="precompute"
    lines=[f"""// M={m}, K={k}, N={n}. Architecture: {variant}. Both operands are dynamic.
module stencil(
 input wire clk, rst, in_valid,
 input wire signed [7:0] pixel,
 output reg out_valid,
 output reg signed [31:0] result
);
 reg [{_w(length)-1}:0] step;
 reg [{_w(m)-1}:0] row;
 reg [{_w(n)-1}:0] col;
 wire emit = step >= {first};
 wire issue = (step >= {first-int(early)}) && (step < {length-int(early)});
 reg signed [7:0] a[0:{la-1}];
 reg signed [7:0] b[0:{k*n-1}];"""]
    add=lines.append
    if variant=='winograd':
        final=_winograd(lines,m,k,n)
    else:
        operands=[]
        for j in range(k):
            x=f"a[{j}]" if rotate else _choose("row",[f"a[{i*k+j}]" for i in range(m)])
            y=f"b[{j*n}]" if rotate else _choose("col",[f"b[{j*n+i}]" for i in range(n)])
            if immediate and j==k-1:
                y=f"(step<{ab}) ? pixel : {y}"
            if early and n==1 and j==k-1:
                y=f"(step=={ab-1}) ? pixel : {y}"
            add(f" wire signed [7:0] lhs{j} = {x};")
            add(f" wire signed [7:0] rhs{j} = {y};")
            add(f" wire signed [15:0] prod{j} = lhs{j} * rhs{j};")
            if early:
                add(f" reg signed [15:0] p{j};")
                add(f" always @(posedge clk) if(in_valid && issue) p{j} <= prod{j};")
            operands.append((f"p{j}" if early else f"prod{j}",1))
        if variant=="baseline":
            add(" wire signed [31:0] dot = "+" + ".join(x[0] for x in operands)+";")
            final="dot"
        else:
            opid=0
            while len(operands)>1:
                layer=[]
                for j in range(0,len(operands)-1,2):
                    (u,cu),(v,cv)=operands[j:j+2]
                    node=f"sum{opid}"
                    add(f" wire signed [{_sw(cu+cv)-1}:0] {node} = {u} + {v};")
                    layer.append((node,cu+cv))
                    opid+=1
                if len(operands)%2:layer.append(operands[-1])
                operands=layer
            final=operands[0][0]
    add(f""" always @(posedge clk) begin
   if(rst) begin
     step<=0; row<=0; col<=0; out_valid<=0;
   end else begin
     out_valid<=in_valid && emit;
     if(in_valid) begin
       if(step=={length-1}) step<=0;
       else step<=step+1'b1;
       if(issue) begin
         if(col=={n-1}) begin
           col<=0;
           if(row=={m-1}) row<=0;
           else row<=row+1'b1;
         end else col<=col+1'b1;
       end
     end
   end
 end
 always @(posedge clk) if(in_valid && emit) result<={final};
 always @(posedge clk) if(in_valid) begin""")
    for idx in range(la): add(f"   if(step=={idx}) a[{idx}]<=pixel;")
    for idx in range(k*n): add(f"   if(step=={la+idx}) b[{idx}]<=pixel;")
    if rotate:
        if m>1:
            add(f"   if(emit && col=={n-1}) begin")
            for idx in range(la-k):add(f"     a[{idx}]<=a[{idx+k}];")
            add("   end")
        if n>1:
            add("   if(emit) begin")
            for j in range(k):
                for c in range(n):add(f"     b[{j*n+c}]<=b[{j*n+(c+1)%n}];")
            add("   end")
    add(" end\nendmodule")
    return "\n".join(lines)+"\n"
