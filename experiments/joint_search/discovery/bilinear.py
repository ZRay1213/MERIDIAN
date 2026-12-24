"""Compose a signed integer shear with mm_search's schedule and reduction graph."""
from pathlib import Path
import sys

_PARENT = str(Path(__file__).resolve().parents[1])
if _PARENT not in sys.path:
    sys.path.insert(0, _PARENT)

import matmul
import mm_search

SHEARS = (0, 1, -1, 2, -2, 4, -4)


def _bounds(poly):
    """Bounds on linear or bilinear polynomials after cancelling equal terms."""
    lo = hi = 0
    for monomial, c in poly.items():
        a, b = {1: (-128, 127), 2: (-16256, 16384)}[len(monomial)]
        lo += min(a*c, b*c)
        hi += max(a*c, b*c)
    return dict(lo=lo, hi=hi, bits=1 + max((-lo-1).bit_length(), hi.bit_length()))


def _plus(left, right):
    combined = left.copy()
    for term, coeff in right.items():
        combined[term] = combined.get(term, 0) + coeff
    return {term: c for term, c in combined.items() if c}


def _schedule(spec):
    keys = {"h", "motion", "cut", "order", "tree"}
    if not isinstance(spec, dict) or set(spec) != keys or any(type(x) is not int for x in spec.values()):
        raise ValueError("expected integer h, motion, cut, order and tree")
    if spec["h"] not in SHEARS:
        raise ValueError("h must be 0, ±1, ±2 or ±4")
    if not 0 <= spec["order"] <= 255 or any(not 0 <= spec[t] <= 3 for t in ("motion", "cut", "tree")):
        raise ValueError("expected order in 0..255 and motion, cut, tree in 0..3")
    return [spec[t] for t in ("motion", "cut", "order", "tree")]


def _shell(rtl, perm):
    """Keep the original input selectors, buffers and control verbatim."""
    lines = rtl.splitlines(keepends=True)
    selectors = [s for s in lines if s.startswith((" wire signed [7:0] x", " wire signed [7:0] y"))]
    expected = [f"{prefix}{j}" for j in perm for prefix in "xy"]
    if [s.split()[3] for s in selectors] != expected:
        raise ValueError("unexpected mm_search input selector format")
    start = lines.index(selectors[0])
    end = lines.index(" always @(posedge clk) begin\n")
    return "".join(lines[:start]+selectors), "".join(lines[end:])


def generate(q, spec):
    """Apply one shared shear to each adjacent ordered pair in the permutation."""
    genes = _schedule(spec)
    _, k, _ = matmul.shape(q)
    if not 2 <= k <= 6:
        raise ValueError("bilinear search supports K = 2..6")
    original, cert = mm_search.generate(q, genes)
    perm = cert["permutation"]
    h, cut = spec["h"], spec["cut"]
    pairs = [perm[i:i+2] for i in range(0, k-1, 2)]
    cert.update(spec=dict(spec), h=h, pairs=pairs, unpaired=perm[-1] if k%2 else None,
                transforms=[], products=[])
    if not h:
        cert["products"] = [dict(node=f"p{j}", lhs_bits=8, rhs_bits=8,
                                 **_bounds({(j,j): 1})) for j in perm]
        return original, cert

    prefix, suffix = _shell(original, perm)
    ops = []
    # Linear forms on A or B. A product's ordered pair (i,j) means A[i] B[j].
    x = {j: (f"x{j}", {(j,): 1}) for j in perm}
    y = {j: (f"y{j}", {(j,): 1}) for j in perm}

    def wire(name, width, expression):
        ops.append(f" wire signed [{width-1}:0] {name} = {expression};")

    def delay(name, width):
        ops.append(f" reg signed [{width-1}:0] r_{name};")
        ops.append(f" always @(posedge clk) if(in_valid && issue) r_{name} <= {name};")
        return "r_"+name

    def shear(axis, i, j, coeff):
        # Explicit widening at each doubling avoids hidden arithmetic shifts.
        source = f"{axis}{j}"
        scale = 1
        while scale < abs(coeff):
            scale *= 2
            scaled = f"scale{scale}_{axis}{j}"
            wire(scaled, _bounds({(j,): scale})["bits"], f"{source} + {source}")
            source = scaled
        name = f"u_{axis}{i}"
        poly = {(i,): 1, (j,): coeff}
        bound = _bounds(poly)
        op = "+" if coeff > 0 else "-"
        wire(name, bound["bits"], f"{axis}{i} {op} {source}")
        cert["transforms"].append(dict(node=name, base=f"{axis}{i}",
                                        other=f"{axis}{j}", coeff=coeff, **bound))
        return name, poly

    for i, j in pairs:
        x[i] = shear("x", i, j, h)
        y[j] = shear("y", j, i, -h)

    words = {}
    for j in perm:
        a, lhs = x[j]
        b, rhs = y[j]
        la, lb = _bounds(lhs)["bits"], _bounds(rhs)["bits"]
        if cut == 3:
            a, b = delay(a, la), delay(b, lb)
        p = f"p{j}"
        poly = {u+v: c*d for u,c in lhs.items() for v,d in rhs.items()}
        bound = _bounds(poly)
        wire(p, bound["bits"], f"{a} * {b}")
        cert["products"].append(dict(node=p, lhs_bits=la, rhs_bits=lb, **bound))
        words[p] = poly

    # Follow the exact existing reduction DAG, including any cut at a product
    # or a partial sum. A partial tree can contain only one half of a pair.
    def resolve(name):
        if name.startswith("r_") and name not in words:
            base = name[2:]
            words[name] = words[base]
            delay(base, _bounds(words[base])["bits"])
        return words[name]

    for node in cert["sums"]:
        a, b = node["left"], node["right"]
        poly = _plus(resolve(a), resolve(b))
        node.update(_bounds(poly))
        wire(node["node"], node["bits"], f"{a} + {b}")
        words[node["node"]] = poly
    if resolve(cert["output"]) != {(j,j): 1 for j in perm}:
        raise ValueError("reduction did not recover the dot product")
    return prefix + "\n".join(ops) + "\n" + suffix, cert


def prove(q, rtl):
    """Run the unchanged word-level checker on the concrete RTL."""
    from mat_dev.prove import check
    return check(rtl, *matmul.shape(q), "derived")
