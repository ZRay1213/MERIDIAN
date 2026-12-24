"""Self-contained checks on the six original MatMul development shapes."""
import argparse
from collections import Counter
import itertools
import json
from pathlib import Path
import random
import subprocess as sp
import tempfile

import matmul
import mm_search
from mat_dev.prove import check


HERE = Path(__file__).resolve().parent
# Geometry of mm2, mm3, mm4, mm423, mm535 and mm6 in workload-optimizer.
SHAPES = [(2,2,2), (3,3,3), (4,4,4), (4,2,3), (5,3,5), (6,6,6)]


def problem(m, k, n, value=0):
    return dict(op="matmul", a=[[value]*k]*m, b=[[value]*n]*k)


def genes_to_check(full):
    for a in range(8):
        for c in range(4):
            if full or c == a % 4:
                yield [a, c + 4*(a//2), (31*a+7*c)%256, (11*a+c)%256]


def stimuli(m, k, n):
    """Check back-to-back frames, arbitrary dummy data and reset in flight."""
    rng = random.Random((m*257+k)*257+n)
    def byte():
        return rng.randint(-128, 127)
    yield 1, 0, 0, 0, 0
    extrema = [(-128,-128), (-128,127), (127,-128), (127,127), (0,0)]
    for r in range(24):
        av, bv = extrema[r] if r < len(extrema) else (None, None)
        a = [byte() if av is None else av for _ in range(m*k)]
        b = [byte() if bv is None else bv for _ in range(k*n)]
        c = [sum(x*y for x,y in zip(a[i*k:(i+1)*k], b[j::n], strict=True))
             for i in range(m) for j in range(n)]
        inputs = a+b+[byte() if r >= 12 else 0 for _ in c]
        expected = [None]*(m*k+k*n) + c
        ticks = [(0, 1, x, int(y is not None), y or 0)
                 for x,y in zip(inputs, expected, strict=True)]
        if r >= 12:
            stop = (m*k-1, m*k, m*k+k*n-1, m*k+k*n,
                    m*k+k*n+1, len(inputs)-1)[(r-12)%6]
            yield from ticks[:stop]
            yield 1, (r//6)%2, byte(), 0, 0
        for t in ticks:
            if r >= 6:
                for _ in range(rng.choice([0,0,1,3])):
                    yield 0, 0, byte(), 0, 0
            yield t


def simulate(m, k, n, designs):
    # Each instance receives the same independent live values and reset pattern.
    clocks = list(stimuli(m, k, n))
    sv, instances, checks = [], [], []
    for i, rtl in enumerate(designs):
        sv.append(rtl.replace("module stencil(", f"module d{i}(", 1))
        instances.append(f"""wire v{i};
wire signed [31:0] z{i};
d{i} dut{i}(clk,rst,in_valid,pixel,v{i},z{i});""")
        checks.append(f"""if(v{i}!==o[0] || (o && z{i}!==y))
    $fatal(1,"variant {i}, tick %0d expected %d %d got %d %d",t,o,y,v{i},z{i});""")
    sv.append("""module tb;
reg clk=0,rst=0,in_valid=0;
reg signed [7:0] pixel=0;
integer fd,s,t=0,r,v,p,o,y;
""" + "\n".join(instances) + """
initial begin
 fd=$fopen("stimuli","r");
 while(!$feof(fd)) begin
   s=$fscanf(fd,"%d %d %d %d %d\\n",r,v,p,o,y);
   if(s!=5)$fatal;
   rst=r; in_valid=v; pixel=p;
   #5; clk=1; #1;
""" + "\n".join(checks) + f"""
   #4; clk=0; t=t+1;
 end
 if(t!={len(clocks)}) $fatal;
 $display("PASS");
 $finish;
end
endmodule""")
    with tempfile.TemporaryDirectory(dir=HERE) as temp:
        d = Path(temp)
        (d/"all.sv").write_text("\n".join(sv))
        (d/"stimuli").write_text("".join("%d %d %d %d %d\n" % x for x in clocks))
        sp.run(["iverilog","-g2012","-s","tb","-o","sim","all.sv"],cwd=d,check=True)
        sim = sp.run(["vvp","sim"],cwd=d,text=True,stdout=sp.PIPE)
        assert sim.returncode == 0 and "PASS" in sim.stdout, sim.stdout
    return len(designs)*sum(x[3] for x in clocks)



def net_signature(mod):
    """Name-independent invariant of the word-level circuit, before mapping."""
    def kind(cell):
        return cell["type"], tuple(sorted(cell["parameters"].items()))
    drivers = {bit: ("input", port, i) for port,v in mod["ports"].items()
               if v["direction"]=="input" for i,bit in enumerate(v["bits"])}
    for cell in mod["cells"].values():
        for port,direction in cell["port_directions"].items():
            if direction=="output":
                for i,bit in enumerate(cell["connections"][port]):
                    drivers[bit] = (kind(cell), port, i)
    stats = Counter()
    for cell in mod["cells"].values():
        fanin = tuple((port, tuple(drivers.get(bit, bit) for bit in cell["connections"][port]))
                      for port,direction in sorted(cell["port_directions"].items())
                      if direction=="input")
        stats[kind(cell), fanin] += 1
    return frozenset(stats.items())


def diversity(m, k, n):
    task = problem(m,k,n)
    with tempfile.TemporaryDirectory(dir=HERE) as tmp:
        d = Path(tmp)
        rtl = []
        for i,g in enumerate(genes_to_check(True)):
            src, _ = mm_search.generate(task,g)
            rtl.append(src.replace("module stencil(", f"module design{i}(", 1))
        (d/"rtl.sv").write_text("\n".join(rtl))
        cmd = ("read_verilog -sv rtl.sv; proc; memory_collect; memory_map; "
               "opt_clean; check -assert; write_json net.json")
        sp.run(["yosys","-Q","-q","-p",cmd], cwd=d, check=True,
               stdout=sp.PIPE,stderr=sp.PIPE)
        mods = json.loads((d/"net.json").read_text())["modules"]
    assert len(mods) == len(rtl)
    return len({net_signature(v) for v in mods.values()})


def test_composition():
    for _, k, _ in SHAPES:
        expected = list(itertools.islice(itertools.permutations(range(k)), 256))
        for rank in range(256):
            assert mm_search._unrank(k, rank) == list(expected[rank%len(expected)])
    for invalid in [[1,2,3], [-1,2,3,4], [1,2,3,256], [0,"0",0,0]]:
        try:
            mm_search.generate(problem(2,2,2), invalid)
        except ValueError:
            continue
        raise AssertionError(invalid)
    # Negative control, miswire a multiplier and require a coefficient failure.
    rtl = mm_search.generate(problem(2,2,2), [0]*4)[0]
    try:
        check(rtl.replace("x0 * y0", "x0 * y1"), 2,2,2, "derived")
    except AssertionError as exc:
        assert "coefficients" in str(exc)
    else:
        raise AssertionError("missed a non-equivalent multiplier")


def verify_shape(m, k, n, full):
    task = problem(m,k,n)
    designs = []
    for genes in genes_to_check(full):
        rtl, cert = mm_search.generate(task, genes)
        assert (rtl,cert) == mm_search.generate(problem(m,k,n,-128), genes)
        assert json.loads(json.dumps(cert)) == cert
        proof = check(rtl, *matmul.shape(task), "derived")
        assert proof["accepted"] == cert["accepted"] == m*k+k*n+m*n
        assert proof["first_result"] == cert["first_result"] == m*k+k*n+1
        assert proof["rtl_multiplier_nodes"] == k
        assert len(cert["sums"]) == k-1
        designs.append(rtl)
    return len(designs), simulate(m,k,n,designs)


def test_composed_matmul():
    for shape in SHAPES:
        verify_shape(*shape, False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--full", action="store_true", help="cross 8 address and 4 cut choices")
    parser.add_argument("--diversity", action="store_true", help="report word-level structural diversity only")
    args = parser.parse_args()
    if args.diversity:
        for dims in SHAPES:
            print(dims, diversity(*dims), "distinct cell/fanin signatures out of 32", flush=True)
        raise SystemExit
    test_composition()
    total = outputs = forms = 0
    for dims in SHAPES:
        count, checked = verify_shape(*dims, args.full)
        total += count
        outputs += checked
        forms += dims[0]*dims[2]*count
        print("PASS", dims, count, "designs", checked, "output checks", flush=True)
    print("PASS", total, "designs", forms, "symbolic forms", outputs, "output checks")
