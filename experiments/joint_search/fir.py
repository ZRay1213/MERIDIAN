"""Exact, valid, streaming INT8 FIR generators. Tap zero multiplies this cycle's sample."""
from collections import defaultdict

def _params(task):
    if task.get("op") != "fir":
        raise ValueError("expected op fir")
    length, b = len(task["a"]), tuple(task["b"])
    if not 1 <= len(b) <= length:
        raise ValueError("FIR expects 1 <= taps <= frame length")
    if any(type(c) is not int or not -128 <= c <= 127 for c in b):
        raise ValueError("FIR taps must be signed INT8")
    if _width(b) > 32:
        raise ValueError("FIR range exceeds INT32")
    return length, b

def _width(taps):
    # Tight signed range for independent input samples.
    low=sum(min(-128*c,127*c) for c in taps)
    high=sum(max(-128*c,127*c) for c in taps)
    return max(2, 1+max(high.bit_length(),(~low).bit_length()))

def _digits(c):
    s, n, j = (-1 if c < 0 else 1), abs(c), 0
    while n:
        d = 0 if n%2 == 0 else 2 - n%4
        if d: yield s*d, j
        n, j = (n-d)//2, j+1

def _tree(parts):
    parts=list(parts)
    if not parts: return "2'sd0"
    while len(parts)>1:
        parts=[f"({parts[i]} + {parts[i+1]})" if i+1<len(parts) else parts[i]
               for i in range(0,len(parts),2)]
    return parts[0]

def _scaled(x, c):
    return _tree(f"{'-' if s < 0 else ''}({x} <<< {j})" for s,j in _digits(c))

def variants(task):
    _, b=_params(task)
    m=[abs(c) for c in b if c]
    out=["baseline","csd"]
    if len(m)>len(set(m)): out.append("fold")
    if len(b)>1: out.append("transpose")
    if len(m)>2 and b[0]: out.append("tail")
    return out

def generate(task, variant="baseline"):
    length,b=_params(task)
    if variant not in {"baseline","csd","fold","transpose","tail"}:
        raise ValueError("unknown FIR implementation")
    pos_w=max(1,(length-1).bit_length())
    k=len(b)
    work=max(8,1+(128*sum(1<<j for c in b for _,j in _digits(c))).bit_length())
    y_w=_width(b)
    emit=[f"""// FIR {variant}  L={length} K={k}  b={list(b)}
module stencil(input wire clk,rst,in_valid,input wire signed [7:0] pixel,
               output reg out_valid,output reg signed [31:0] result);
  reg [{pos_w-1}:0] pos;
  wire signed [{work-1}:0] x0=pixel;"""]
    update=[]
    if variant=="transpose":
        # Only the fresh sample is transformed. Share each signed power of two.
        ys=[]
        for j,c in enumerate(b):
            w=_width(b[j:])
            if j:
                emit.append(f"  reg signed [{w-1}:0] s{j};")
                update.append(f"      s{j} <= z{j};")
            tail=f" + s{j+1}" if j+1<k else ""
            ys.append(f"  wire signed [{w-1}:0] z{j}={_scaled('x0',c)}{tail};")
        emit.extend(ys)
        expr="z0"
    else:
        for j in range(1,k):
            emit.append(f"  reg signed [7:0] d{j};")
            emit.append(f"  wire signed [{work-1}:0] x{j}=d{j};")
            update.append(f"      d{j} <= "+(f"d{j-1}" if j>1 else "pixel")+";")
        if variant=="baseline":
            expr=" + ".join(f"(x{j} * ({'-' if c<0 else ''}9'sd{abs(c)}))" for j,c in enumerate(b))
        elif variant=="fold":
            groups=defaultdict(list)
            for j,c in enumerate(b):
                if c:groups[abs(c)].append(("-" if c<0 else "")+f"x{j}")
            products=[]
            for c,members in groups.items():
                emit.append(f"  (* keep *) wire signed [{work-1}:0] g{c};")
                emit.append(f"  assign g{c}={_tree(members)};")
                products.append(_scaled(f"g{c}",c))
            expr=_tree(products)
        elif variant=="tail":
            prior=_tree(_scaled(f"x{j}",b[j]) for j in range(1,k) if b[j])
            emit.extend([f"  (* keep *) wire signed [{_width(b[1:])-1}:0] history;",
                         f"  assign history={prior};"])
            expr=f"history + {_scaled('x0',b[0])}"
        else:
            expr=_tree(_scaled(f"x{j}",c) for j,c in enumerate(b) if c)
    emit.append(f"""  wire signed [{y_w-1}:0] y={expr};
  always @(posedge clk) begin
    if (rst) begin pos <= 0; out_valid <= 0; end
    else begin
      out_valid <= in_valid && (pos >= {pos_w}'d{k-1});
      if (in_valid) begin
        if (pos == {pos_w}'d{length-1}) pos <= 0;
        else pos <= pos + 1'b1;
      end
    end
    if (in_valid) begin""")
    emit.extend(update)
    emit.extend(["      result <= y;","    end","  end","endmodule",""])
    return "\n".join(emit)
