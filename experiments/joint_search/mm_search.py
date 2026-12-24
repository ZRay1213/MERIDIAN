"""Compose signed INT8 MatMul address schedules, cuts and reduction trees."""
from matmul import shape, _w, _sw, _choose


def _unrank(k, rank):
    """Small Lehmer rank modulo k! without materializing factorials."""
    digits = []
    for radix in range(1, k + 1):
        rank, d = divmod(rank, radix)
        digits.append(d)
        if not rank:
            break
    left = list(range(k - len(digits), k))
    return list(range(k - len(digits))) + [left.pop(i) for i in reversed(digits)]


def generate(q, genes):
    if len(genes) != 4 or any(type(x) is not int or not 0 <= x <= 255 for x in genes):
        raise ValueError("expected four unsigned byte genes")
    address, pipe, order, tree = genes
    m, k, n = shape(q)
    ra, rb = bool(address & 1), bool(address & 2)
    shift = bool(address & 4)
    cut = pipe % 4
    group = 2 + (pipe // 4) % max(1, k - 1)
    perm = _unrank(k, order)
    la, ab = m*k, m*k+k*n
    length = ab+m*n
    lead = int(cut != 0)
    lines = [f"""module stencil(
 input wire clk, rst, in_valid,
 input wire signed [7:0] pixel,
 output reg out_valid,
 output reg signed [31:0] result
);
 reg [{_w(length)-1}:0] step;
 reg [{_w(m)-1}:0] row;
 reg [{_w(n)-1}:0] col;
 wire emit = step >= {ab};
 wire issue = (step >= {ab-lead}) && (step < {length-lead});
 reg signed [7:0] a[0:{la-1}];
 reg signed [7:0] b[0:{k*n-1}];"""]
    add = lines.append

    def delay(name, width):
        add(f" reg signed [{width-1}:0] r_{name};")
        add(f" always @(posedge clk) if(in_valid && issue) r_{name} <= {name};")
        return "r_" + name

    terms = []
    for j in perm:
        x = f"a[{j}]" if ra else _choose("row", [f"a[{i*k+j}]" for i in range(m)])
        base = j*n
        y = (f"b[{base+lead%n}]" if rb else
             _choose("col", [f"b[{base+i}]" for i in range(n)]))
        # B rotates on emit, one beat after the first lookahead issue.
        # Before the final shift the desired first column is one slot further.
        if lead:
            first = ("pixel" if base == k*n-1 else f"b[{base+int(shift)}]")
            if (rb or shift or first == "pixel") and first != y:
                y = f"(step=={ab-1}) ? {first} : {y}"
        lhs, rhs, prod = f"x{j}", f"y{j}", f"p{j}"
        add(f" wire signed [7:0] {lhs} = {x};")
        add(f" wire signed [7:0] {rhs} = {y};")
        if cut == 3:
            lhs, rhs = delay(lhs, 8), delay(rhs, 8)
        add(f" wire signed [15:0] {prod} = {lhs} * {rhs};")
        terms.append((delay(prod, 16) if cut == 1 else prod, 1))

    nodes = []
    def reduce_tree(xs):
        if len(xs) == 1:
            return xs[0]
        a = len(xs)
        split = (a//2, a-1, 1, 1 + (tree//8) % (a-1))[tree % 4]
        x, nx = reduce_tree(xs[:split])
        y, ny = reduce_tree(xs[split:])
        name = f"s{len(nodes)}"
        width = _sw(nx+ny)
        nodes.append(dict(node=name, left=x, right=y, bits=width))
        attr = "(* keep *) " if tree & 4 else ""
        add(f" {attr}wire signed [{width-1}:0] {name} = {x} + {y};")
        return name, nx+ny

    if cut == 2:
        groups = []
        for i in range(0, k, group):
            name, count = reduce_tree(terms[i:i+group])
            groups.append((delay(name, _sw(count)), count))
        terms = groups
    output, _ = reduce_tree(terms)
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
       if(emit) result<={output};""")
    for bank, start, size in (("a", 0, la), ("b", la, k*n)):
        if shift:
            add(f"       if((step>={start}) && (step<{start+size})) begin")
            for i in range(size-1):
                add(f"         {bank}[{i}]<={bank}[{i+1}];")
            add(f"         {bank}[{size-1}]<=pixel;")
            add("       end")
        else:
            for i in range(size):
                add(f"       if(step=={start+i}) {bank}[{i}]<=pixel;")
    if ra:
        add(f"       if(issue && (col=={n-1})) begin")
        for i in range(la):
            add(f"         a[{i}]<=a[{(i+k)%la}];")
        add("       end")
    if rb:
        add("       if(emit) begin")
        for i in range(k*n):
            add(f"         b[{i}]<=b[{i//n*n+(i+1)%n}];")
        add("       end")
    add("     end\n   end\n end\nendmodule\n")
    cert = dict(genes=list(genes), shape=[m,k,n], rotate_a=ra, rotate_b=rb,
                shift_load=shift, permutation=perm, first_result=ab+1, accepted=length,
                cut=("none", "products", "groups", "operands")[cut],
                group_size=min(group,k) if cut==2 else None, keep=bool(tree & 4),
                sums=nodes, output=output, output_bits=_sw(k))
    return "\n".join(lines), cert
