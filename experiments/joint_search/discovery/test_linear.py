"""Regression on six original FIR tasks and the public 6x6 box + center stencil."""
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

if __package__:
    from . import linear
else:
    import linear


ROOT = Path(__file__).resolve().parents[1]
TAGS = ("fir3", "fir6", "fir6b", "fir6edge", "fir8", "fir16")
# physical-five/data/examples.json, blind_random_s17, task 9.
STENCIL = dict(op="conv2d", a=[
    [96, 70, -50, -55, -44, 34], [124, 16, 80, -95, -8, -42],
    [-51, -8, 90, 36, 98, -63], [19, -4, 125, 0, -31, 62],
    [-125, -66, 43, 124, -89, 92], [-84, 65, -4, -41, -92, 23]],
    b=[[1, 1, 1], [1, 2, 1], [1, 1, 1]])


def old(tag):
    return json.loads((ROOT / "workloads" / f"{tag}.json").read_text())


def specs(q):
    yield from linear.variants(q)
    weights = q["b"] if q["op"] == "fir" else sum(q["b"], [])
    magnitudes = sorted({abs(c) for c in weights if c}, reverse=True)
    m = len(magnitudes)
    yield dict(atoms=[[0, 0] for _ in range(m//2)], tree=0, late=False)
    yield dict(atoms=[[-3, -8] for _ in range(m//2)], tree=1, late=True)
    yield dict(atoms=[[5, 127] for _ in range(m//2)], tree=2, late=False)
    yield dict(program=[], residual=magnitudes, tree=1, late=False)
    yield dict(program=[[0, m-1, -3, 8], [1, 0, 5, -11], [0, m-1, -3, 7]],
               tree=2, late=True)
    signed = [[m-1, 0, -8, -128], [0, m-1, 8, 128]]
    residual = [x for x in magnitudes]
    residual[-1] -= 896
    residual[0] -= 1152
    yield dict(program=signed, residual=residual, tree=0, late=True)


def golden(q, seq):
    b = q["b"]
    if q["op"] == "fir":
        return {t: sum(seq[t-i]*c for i, c in enumerate(b)) for t in range(len(b)-1, len(seq))}
    h, w, r, s = len(q["a"]), len(q["a"][0]), len(b), len(b[0])
    result = {}
    for y in range(h-r+1):
        for x in range(w-s+1):
            result[(y+r-1)*w + x+s-1] = sum(
                seq[(y+i)*w + x+j]*b[i][j] for i in range(r) for j in range(s))
    return result


def vectors(q):
    a = q["a"] if q["op"] == "fir" else sum(q["a"], [])
    n = len(a)
    events = [(1, 0, 0, 0, 0)]

    def frame(seq, stop=n, stall=False):
        out = golden(q, seq)
        for i, x in enumerate(seq[:stop]):
            if stall and i % 3 == 1:
                events.extend([(0, 0, -128, 0, 0), (0, 0, 127, 0, 0)])
            events.append((0, 1, x, int(i in out), out.get(i, 0)))

    frame(a)
    frame(a, stall=True)
    frame(a, stop=n-1)
    events.append((1, 1, 127, 0, 0))
    frame([-128]*n)
    frame([127]*n)
    frame([-128 if i % 2 else 127 for i in range(n)])
    return events


def simulate(rtl, events):
    with TemporaryDirectory() as tmp:
        path = Path(tmp)
        (path / "input.sv").write_text(rtl)
        (path / "vectors.txt").write_text("".join("%d %d %d %d %d\n" % v for v in events))
        subprocess.run(["iverilog", "-g2012", "-s", "tb", "-o", "sim",
                        ROOT / "verification/tb.sv", "input.sv"], cwd=tmp, check=True)
        stdout = subprocess.check_output(["vvp", "sim", "+VECTORS=vectors.txt"], cwd=tmp, text=True)
        valid = sum(v[3] for v in events)
        assert f"PASS ticks={len(events)} valid={valid}" in stdout
    return len(events), valid


def regress():
    runs = forms = ticks = outputs = 0
    for tag in (*TAGS, "stencil6"):
        q = STENCIL if tag == "stencil6" else old(tag)
        events = vectors(q)
        if tag == "stencil6":
            original = [(15, 383), (16, 164), (17, -43), (18, -147),
                        (21, 383), (22, 330), (23, 331), (24, 55),
                        (27, 19), (28, 465), (29, 396), (30, 198),
                        (33, -97), (34, 285), (35, 159), (36, -41)]
            assert [(i, v[4]) for i, v in enumerate(events[:37]) if v[3]] == original
        for spec in specs(q):
            rtl, cert = linear.generate(q, spec)
            zero = [[0]*len(row) for row in q["a"]] if q is STENCIL else [0]*len(q["a"])
            assert linear.generate({**q, "a": zero}, spec)[0] == rtl
            report = linear.prove(q, rtl)
            assert report["rtl_sha256"] == cert["rtl_sha256"]
            assert report["proved"] and report["outputs"] == len(golden(q, [0]*cert["length"]))
            if isinstance(spec, dict):
                assert cert["reconstructed"] == cert["coefficients"]
                t = cert["residual"].copy()
                for i, j, h, c in cert["program"]:
                    t[i] += c
                    t[j] += h*c
                assert t == cert["groups"]
            nt, nv = simulate(rtl, events)
            runs += 1
            forms += report["forms"]
            ticks += nt
            outputs += nv
        print(tag, "passed")
    print(f"designs={runs} forms={forms} ticks={ticks} outputs={outputs}")


def test_reject():
    q = STENCIL
    for spec in [
        dict(program=[[0, 0, 1, 1]]), dict(program=[[0, 2, 1, 1]]),
        dict(program=[[0, 1, 7, 0]]), dict(program=[[0, 1, 1, -129]]),
        dict(program=[[False, 1, 0, 0]]), dict(program=[], residual=[2, 0]),
        dict(program=[[0, 1, -8, 128]]*2), dict(atoms=[]), dict(program=[], atoms=[]),
        dict(program=[], tree=True), dict(program=[], late=1),
    ]:
        try:
            linear.generate(q, spec)
        except ValueError:
            continue
        raise AssertionError(spec)
    rtl = linear.generate(q, "baseline")[0]
    for src, tgt in [("9'sd2", "9'sd1"), ("col >= 3'd2", "col >= 3'd1"),
                     ("if (in_valid)", "if (1'b1)")]:
        assert src in rtl
        try:
            linear.prove(q, rtl.replace(src, tgt))
        except AssertionError:
            continue
        raise AssertionError(f"missed mutation {src}")


def test_linear():
    regress()


if __name__ == "__main__":
    test_reject()
    regress()
