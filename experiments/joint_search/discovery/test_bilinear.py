"""Regression of the shear search on legacy development geometries only."""
import argparse
from itertools import product
import json
from pathlib import Path
from unittest.mock import patch

try:
    from . import bilinear
except ImportError:
    import bilinear

import mm_search
import test_mm_search as legacy


HERE = Path(__file__).resolve().parent
# K=5 comes from workload-optimizer/mat_dev/check.py's legacy smoke test.
SHAPES = [*legacy.SHAPES, (3,5,2)]


def _signed_bits(lo, hi):
    for length in range(1, 33):
        if -(2**(length-1)) <= lo <= hi < 2**(length-1):
            return length
    raise AssertionError("unexpected range")


def test_exact_pair_ranges():
    # Each expression is affine in each input separately. Its extrema over
    # the signed byte box are attained at vertices, including for negative h.
    for h in bilinear.SHEARS:
        s = dict(h=h, order=0, motion=0, tree=0, cut=0)
        _, cert = bilinear.generate(legacy.problem(2,2,2), s)
        corners = list(product((-128,127), repeat=4))
        values = [(a+h*c, d-h*b, (a+h*c)*b, c*(d-h*b)) for a,b,c,d in corners]
        actual = [*cert["transforms"], *cert["products"]]
        for j,record in enumerate(actual, start=0 if h else 2):
            lo, hi = min(row[j] for row in values), max(row[j] for row in values)
            assert (record["lo"], record["hi"], record["bits"]) == (lo, hi, _signed_bits(lo,hi))
        assert cert["sums"][0]["bits"] == 17


def test_activity_example():
    """Reproduce the documentation's arithmetic example, without a power model."""
    rows, cols = [[3,-3],[7,-7]], [[5,9],[6,10]]
    q = dict(op="matmul", a=rows, b=cols)
    for h,expected in [(0,17), (1,1), (4,22)]:
        s = dict(h=h, order=0, motion=3, tree=0, cut=3)
        _, cert = bilinear.generate(q, s)
        pairs = [((a+h*c)*b, c*(d-h*b)) for a,c in rows for b,d in zip(*cols)]
        assert [p+r for p,r in pairs] == [-3,-3,-7,-7]
        flips = 0
        for values,entry in zip(zip(*pairs),cert["products"],strict=True):
            mask = (1 << entry["bits"]) - 1
            flips += sum(((x^y)&mask).bit_count() for x,y in zip(values,values[1:]))
        assert flips == expected


def test_invalid_proposals():
    q = legacy.problem(2,2,2)
    s = dict(h=0, order=0, motion=0, tree=0, cut=0)
    for kw in [dict(h=3), dict(h=True), dict(cut=-1), dict(tree=4), dict(motion=4),
               dict(order=256), dict(order="0"), dict(unused=1)]:
        try:
            bilinear.generate(q, {**s, **kw})
        except ValueError:
            continue
        raise AssertionError(kw)


def test_bad_netlists():
    cases = [
        (2, 1, "signed [16:0] p0 =", "signed [15:0] p0 =", "width"),
        (2, 2, "y1 - scale2_y0", "y1 - y0", "coefficients"),
        (4, 4, "signed [17:0] s1 =", "signed [16:0] s1 =", "width"),
    ]
    for k,h,good,bad,reason in cases:
        q = legacy.problem(k,k,k)
        rtl, _ = bilinear.generate(q, dict(h=h, order=0, motion=0, tree=2, cut=0))
        assert rtl.count(good) == 1
        try:
            bilinear.prove(q, rtl.replace(good, bad))
        except AssertionError as exc:
            assert reason in str(exc), (reason, str(exc))
            continue
        raise AssertionError(("checker missed mutant", bad))


def specs(cross):
    for i,h in enumerate(bilinear.SHEARS):
        for cut in range(4):
            for motion in (range(4) if cross else [(i+cut)%4]):
                yield dict(h=h, motion=motion, cut=cut, tree=(i-cut+2*motion)%4,
                           order=(37*i + 51*cut + 19*motion)%256)


def verify_shape(m, k, n, cross):
    q = legacy.problem(m,k,n)
    designs = []
    for s in specs(cross):
        rtl, cert = bilinear.generate(q, s)
        assert (rtl, cert) == bilinear.generate(legacy.problem(m,k,n,-128), s)
        assert json.loads(json.dumps(cert)) == cert
        genes = [s[t] for t in ("motion","cut","order","tree")]
        base, orig = mm_search.generate(q, genes)
        assert (base == rtl) == (s["h"] == 0)
        for key in ("permutation", "cut", "accepted", "first_result", "output"):
            assert orig[key] == cert[key]
        assert len(cert["products"]) == k and len(cert["sums"]) == k-1
        assert len(cert["transforms"]) == (k//2)*2*bool(s["h"])
        proof = bilinear.prove(q,rtl)
        assert proof["accepted"] == cert["accepted"] == m*k+k*n+m*n
        assert proof["first_result"] == cert["first_result"] == m*k+k*n+1
        assert proof["rtl_multiplier_nodes"] == k
        designs.append(rtl)
    # Reuse the original integer reference and Icarus driver, with temporary
    # benches local to this test directory. No workload files are consulted.
    with patch.object(legacy, "HERE", HERE):
        count = legacy.simulate(m,k,n,designs)
    return len(designs), count


def test_shear_rtl():
    for dims in SHAPES:
        verify_shape(*dims, cross=False)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--cross", action="store_true", help="cross every motion with every cut and h")
    args = p.parse_args()
    test_exact_pair_ranges()
    test_activity_example()
    test_invalid_proposals()
    test_bad_netlists()
    print("PASS exact bit ranges, invalid proposals and 3 mutation checks", flush=True)
    total = outputs = forms = 0
    for dims in SHAPES:
        count, checked = verify_shape(*dims, args.cross)
        total += count
        outputs += checked
        forms += dims[0]*dims[2]*count
        print("PASS", dims, count, "designs", checked, "simulation outputs", flush=True)
    print("PASS", total, "designs", forms, "symbolic forms", outputs, "simulation outputs")
