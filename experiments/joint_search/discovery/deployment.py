"""Replay a full-width, six-column synthetic INT8 projection on routed m3 gates."""
import argparse
from ctypes import c_int32
import gzip
from hashlib import sha256
import json
from pathlib import Path
import random
import struct
import subprocess
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
DATA = HERE / "deployment"
D, K, N = 3584, 4, 6
BLOCKS = D // K
PAYLOAD = K + K*N
FRAME = PAYLOAD + N
CYCLES = FRAME * BLOCKS
MHZ = 200
W_SEED, X_SEED = 982451653, 15485863

# Inputs only. The checker below derives validity independently from the
# protocol. Only actual DUT outputs are passed back to the host accumulator.
TB = """\x60timescale 1ns/1ps
module projection;
  reg clk=0, rst=1, in_valid=0;
  reg signed [7:0] pixel=0;
  wire out_valid;
  wire signed [31:0] result;
  supply1 VDD;
  supply0 VSS;
  stencil dut(.clk(clk), .rst(rst), .in_valid(in_valid), .pixel(pixel),
              .out_valid(out_valid), .result(result), .VDD(VDD), .VSS(VSS));
  integer samples, observed, total, t=-1, x, commits=0;
  task tick(input integer expected);
    begin
      #2.5 clk=1;
      #2;
      if (out_valid !== expected[0])
        $fatal(1, "out_valid mismatch at tick %0d", t);
      if (expected) begin
        if (^result === 1'bx) $fatal(1, "unknown output at tick %0d", t);
        $fdisplay(observed, "%0d %0d", t, $signed(result));
        commits=commits+1;
      end
      #0.5 clk=0;
    end
  endtask
  initial begin
    if (!$value$plusargs("TICKS=%d", total)) $fatal(1,"missing cycle count");
    samples=$fopen("input.txt","r");
    observed=$fopen("observed.txt","w");
    if (!samples || !observed) $fatal(1, "open failed");
    tick(0);
    rst=0; in_valid=1;
    for(t=0; t<total; t=t+1) begin
      if ($fscanf(samples,"%d",x)!=1 || x < -128 || x > 127)
        $fatal(1,"input at tick %0d", t);
      pixel=x;
      tick((t%34)>=28);
    end
    if ($fscanf(samples,"%d",x)==1) $fatal(1,"trailing samples");
    in_valid=0; pixel=0; tick(0);
    $fclose(samples); $fclose(observed);
    $display("PASS ticks=%0d commits=%0d", total+2, commits);
    $finish;
  end
endmodule
"""


def random_i8(seed, n):
    rng = random.Random(seed)
    return [rng.randint(-128, 127) for _ in range(n)]


def stimulus(x, w):
    for i in range(0, D, K):
        yield from x[i:i+K]
        yield from w[i*N:(i+K)*N]
        yield from [0]*N


def simulate(netlist, cells, inputs, count):
    with TemporaryDirectory(prefix=".replay-", dir=DATA) as work:
        d = Path(work)
        (d / "projection.sv").write_text(TB)
        (d / "final.v").write_bytes(netlist)
        (d / "cells.v").write_bytes(cells)
        with (d / "input.txt").open("w") as f:
            f.writelines(f"{value}\n" for value in inputs)
        subprocess.run(["iverilog", "-g2012", "-s", "projection", "-o", "gate.vvp",
                        "projection.sv", "final.v", "cells.v"], cwd=d, check=True)
        run = subprocess.run(["vvp", "gate.vvp", f"+TICKS={count*CYCLES}"],
                             cwd=d, check=True, text=True, stdout=subprocess.PIPE)
        passed = f"PASS ticks={count*CYCLES+2} commits={count*BLOCKS*N}"
        if passed not in run.stdout.splitlines():
            raise RuntimeError(f"incomplete gate simulation: {run.stdout[:250]}")
        rows = [tuple(map(int, line.split())) for line in (d / "observed.txt").read_text().splitlines()]
        if len(rows) != count*BLOCKS*N:
            raise ValueError("incomplete gate output")
        return rows


def check_one(index, label, x, w, rows):
    # Independent full dot products use column strides and exact Python integers.
    direct = [sum(v*c for v, c in zip(x, w[j::N], strict=True)) for j in range(N)]
    accum = (c_int32*N)()
    partials = sha256()
    if len(rows) != BLOCKS*N:
        raise ValueError("wrong partial count")
    for p, (tick, result) in enumerate(rows):
        block, j = divmod(p, N)
        first = block*K
        expected = sum(x[t]*w[N*t+j] for t in range(first, first+K))
        if tick != index*CYCLES + block*FRAME + PAYLOAD+j or result != expected:
            raise ValueError(f"{label} block {block} column {j}: tick={tick}, DUT={result}, ref={expected}")
        total = accum[j] + result
        if c_int32(total).value != total:
            raise OverflowError("external accumulator overflow")
        accum[j] = total
        partials.update(struct.pack("<i", result))
    if list(accum) != direct:
        raise ValueError(f"{label} full projection mismatch")
    return dict(token=label, input_sha256=sha256(struct.pack(f"{D}b", *x)).hexdigest(),
                partials_i32le_sha256=partials.hexdigest(), gate_plus_external_i32=list(accum),
                full_matrix_reference=direct)


def replay(netlist_path, cells_path, metrics_path):
    net = netlist_path.read_bytes()
    if net.startswith(b"\x1f\x8b"):
        net = gzip.decompress(net)
    cells = cells_path.read_bytes()
    w = random_i8(W_SEED, D*N)
    tokens = [("random", random_i8(X_SEED, D)), ("alternating_extremes", [-128,127]*(D//2))]
    inputs = (z for _, x in tokens for z in stimulus(x, w))
    rows = simulate(net, cells, inputs, len(tokens))
    count = BLOCKS*N
    runs = [check_one(i, label, x, w, rows[i*count:(i+1)*count])
            for i, (label, x) in enumerate(tokens)]
    summary = {
        "scope": "synthetic INT8 projections, functional gate simulation, host INT32 reduction",
        "netlist_sha256": sha256(net).hexdigest(), "cells_sha256": sha256(cells).hexdigest(),
        "weight_seed": W_SEED, "random_token_seed": X_SEED,
        "weights_i8_sha256": sha256(struct.pack(f"{D*N}b", *w)).hexdigest(),
        "per_projection": {
            "shape": [1,D,N], "tile": [1,K,N], "tiles": BLOCKS,
            "activation_bytes": D, "weight_bytes": D*N, "dummy_ticks": BLOCKS*N,
            "partial_i32_words": count, "cycles": CYCLES, "clock_mhz": MHZ,
            "ideal_us": CYCLES/MHZ, "max_projections_per_second": round(1e6*MHZ/CYCLES,6),
        },
        "checked": {"reset_ticks": 1, "trailing_idle_ticks": 1, "out_valid_ticks": len(tokens)*CYCLES+2,
                    "partial_results": len(rows), "full_results": len(tokens)*N},
        "runs": runs
    }
    if metrics_path is not None:
        m = json.loads(metrics_path.read_text())
        if (m["net_sha"] != summary["netlist_sha256"] or not m["feasible"]
                or (m["cycles"], m["outputs"]) != (FRAME, N)
                or m.get("period_ns", 5.0) != 1000/MHZ
                or abs(m["test_energy"]-m["test_power"]*5*FRAME/N)>1e-6):
            raise ValueError("power reference does not match the gate netlist and protocol")
        summary["energy_proxy"] = {
            "source": "previous m3 post-route test activity, excludes host and memory",
            "test_power_mw": m["test_power"],
            "per_projection_nj": round(m["test_power"]*CYCLES/MHZ, 9),
        }
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--netlist", type=Path, default=DATA/"m3.v.gz", help="final.v or gzip")
    parser.add_argument("--cells", type=Path, default=HERE.parent/"verification/cells.v")
    parser.add_argument("--metrics", type=Path, help="matching m3 baseline metrics.json for a 5 ns clock")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--out", type=Path, help="write a compact JSON file")
    group.add_argument("--verify", action="store_true", help="match bundled summary including digests")
    args = parser.parse_args()
    metrics = args.metrics
    if metrics is None and args.netlist == DATA/"m3.v.gz":
        metrics = DATA/"metrics.json"
    summary = replay(args.netlist, args.cells, metrics)
    if args.verify and summary != json.loads((DATA / "summary.json").read_text()):
        raise SystemExit("summary mismatch")
    text = json.dumps(summary, indent=2)+"\n"
    if args.out:
        args.out.write_text(text)
    print(text, end="")


if __name__ == "__main__":
    main()
