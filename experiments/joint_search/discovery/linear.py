"""Fixed-weight valid FIR / 2D cross-correlation over a signed 8-bit stream."""
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))
import fir
from fir_dev import prove as verifier


def _layout(q):
    if q.get("op") == "fir":
        length, taps = fir._params(q)
        return length, taps, None, None
    if q.get("op") != "conv2d":
        raise ValueError("expected fir or conv2d")
    a, b = q["a"], q["b"]
    if not a or not b or not a[0] or not b[0]:
        raise ValueError("empty matrix")
    h, w, r, s = len(a), len(a[0]), len(b), len(b[0])
    if (h < r or w < s or any(len(row) != w for row in a)
            or any(len(row) != s for row in b)):
        raise ValueError("expected rectangular matrices with kernel fitting frame")
    # Delay j is relative to the lower-right corner, not the top-left.
    taps = [0] * ((r - 1) * w + s)
    for row, weights in enumerate(b):
        for col, weight in enumerate(weights):
            taps[(r - 1 - row) * w + s - 1 - col] = weight
    n, taps = fir._params(dict(op="fir", a=range(h * w), b=taps))
    return n, taps, w, s


def variants(q):
    _layout(q)
    return ["baseline", "csd", "fold", "tail"] + (["transpose"] if q["op"] == "fir" else [])


def _emit(shape, work, body, expr):
    n, taps, cols, kcols = shape
    pw = max(1, (n - 1).bit_length())
    out = ["module stencil(input wire clk,rst,in_valid,input wire signed [7:0] pixel,",
           "               output reg out_valid,output reg signed [31:0] result);",
           f"  reg [{pw-1}:0] pos;"]
    step = [f"        if (pos == {pw}'d{n-1}) pos <= 0; else pos <= pos + 1'b1;"]
    emit_valid = f"in_valid && (pos >= {pw}'d{len(taps)-1})"
    reset = "pos <= 0; out_valid <= 0;"
    if cols is not None:
        cw = max(1, (cols - 1).bit_length())
        out.append(f"  reg [{cw-1}:0] col;")
        reset += " col <= 0;"
        step.append(f"        if (col == {cw}'d{cols-1}) col <= 0; else col <= col + 1'b1;")
        emit_valid += f" && (col >= {cw}'d{kcols-1})"
    for j, weight in enumerate(taps):
        if j:
            out.append(f"  reg signed [7:0] d{j};")
            step.append(f"        d{j} <= " + ("pixel" if j == 1 else f"d{j-1}") + ";")
        if weight:
            src = "pixel" if not j else f"d{j}"
            out.append(f"  wire signed [{work-1}:0] x{j} = {src};")
    out.extend(body)
    out.extend([f"  wire signed [{fir._width(taps)-1}:0] y = {expr};",
                "  always @(posedge clk) begin",
                f"    if (rst) begin {reset} end",
                "    else begin", f"      out_valid <= {emit_valid};",
                "      if (in_valid) begin", *step, "        result <= y;",
                "      end", "    end", "  end", "endmodule", ""])
    return "\n".join(out)


def _groups(taps):
    groups = defaultdict(list)
    for j, c in enumerate(taps):
        if c:
            groups[abs(c)].append(("-" if c < 0 else "") + f"x{j}")
    return sorted(groups.items(), reverse=True)


def _template(shape, name):
    taps = shape[1]
    work = max(8, 1 + (128 * sum(1 << j for c in taps for _, j in fir._digits(c))).bit_length())
    body = []
    if name == "baseline":
        expr = " + ".join(f"(x{j} * ({'-' if c < 0 else ''}9'sd{abs(c)}))"
                          for j, c in enumerate(taps) if c) or "2'sd0"
    elif name == "fold":
        terms = []
        for c, members in _groups(taps):
            body.extend([f"  (* keep *) wire signed [{work-1}:0] g{c};",
                         f"  assign g{c} = {fir._tree(members)};"])
            terms.append(fir._scaled(f"g{c}", c))
        expr = fir._tree(terms)
    elif name == "tail":
        hist = fir._tree(fir._scaled(f"x{j}", c) for j, c in enumerate(taps) if j and c)
        body.extend([f"  (* keep *) wire signed [{fir._width(taps[1:])-1}:0] history;",
                     f"  assign history = {hist};"])
        expr = "history + " + fir._scaled("x0", taps[0])
    else:
        expr = fir._tree(fir._scaled(f"x{j}", c) for j, c in enumerate(taps) if c)
    return _emit(shape, work, body, expr)


def generate(q, spec):
    shape = _layout(q)
    n, taps, _, _ = shape
    cert = dict(op=q["op"], length=n, coefficients=list(taps), output_width=fir._width(taps),
                groups=[a for a, _ in _groups(taps)], spec=spec)
    if isinstance(spec, str) and spec in variants(q):
        rtl = fir.generate(q, spec) if q["op"] == "fir" else _template(shape, spec)
    elif isinstance(spec, dict):
        rtl = _derive(shape, spec, cert)
    else:
        raise ValueError("unsupported spec")
    cert["rtl_sha256"] = sha256(rtl.encode()).hexdigest()
    return rtl, cert


def _expected(q, i):
    # Independent forward-window oracle. No conversion of kernel to delayed taps.
    if q["op"] == "fir":
        b = q["b"]
        if i < len(b) - 1:
            return None
        return tuple(b[i-j] if 0 <= i-j < len(b) else 0 for j in range(len(q["a"])))
    a, b = q["a"], q["b"]
    w, r, s = len(a[0]), len(b), len(b[0])
    y, x = divmod(i, w)
    if y < r-1 or x < s-1:
        return None
    v = [0] * (len(a) * w)
    for row in range(r):
        for col in range(s):
            v[(y-r+1+row)*w + x-s+1+col] = b[row][col]
    return tuple(v)


def prove(q, rtl):
    n, _, w, _ = _layout(q)
    with TemporaryDirectory() as tmp:
        path = Path(tmp)
        (path / "top.sv").write_text(rtl)
        script = "read_verilog -sv top.sv; hierarchy -top stencil; proc; opt_clean; check -assert; write_json model.json"
        subprocess.run(["yosys", "-q", "-p", script], cwd=tmp, check=True)
        mod = json.loads((path / "model.json").read_text())["modules"]["stencil"]
    model = verifier.Model(mod)
    col = mod["netnames"]["col"]["bits"] if w is not None else []
    controls = model.pos + col
    assert all(qbit in model.regs for qbit in controls)
    unknown = dict.fromkeys(model.regs, None)
    reset = model.step(unknown, 1, None, None)
    assert all(reset[k] == 0 for k in controls + [model.ov])
    state = {**unknown, **dict.fromkeys(controls, 0)}
    count = 0
    for i in range(n):
        assert verifier.unpack([state[k] for k in model.pos], False) == i
        if w is not None:
            assert verifier.unpack([state[k] for k in col], False) == i % w
        marked = {k: state[k] if k in controls else ("hold", k) for k in model.regs}
        assert model.step(marked, 0, 0, None) == {**marked, model.ov: 0}, ("stall", i)
        state = model.step(state, 0, 1, tuple(int(i == j) for j in range(n)))
        expected = _expected(q, i)
        assert state[model.ov] == int(expected is not None), ("valid", i)
        if expected is not None:
            v = verifier.unpack([state[k] for k in model.p["result"]], True)
            if v == 0:
                v = (0,) * n
            assert v == expected, ("coefficients", i, v, expected)
            count += 1
    assert all(state[k] == 0 for k in controls)
    return dict(proved=True, outputs=count, length=n, forms=count, rtl_sha256=sha256(rtl.encode()).hexdigest())

H_VALUES = (0, 1, -1, 2, -2, 3, -3, 4, -4, 5, -5, 8, -8)


def _decode(weights, spec):
    if not isinstance(spec, dict) or ("program" in spec) == ("atoms" in spec):
        raise ValueError("provide exactly one of program or atoms")
    tree, late = spec.get("tree", 0), spec.get("late", False)
    if type(tree) is not int or tree not in (0, 1, 2) or type(late) is not bool:
        raise ValueError("tree in {0,1,2}, late boolean")
    m = len(weights)
    atoms = "atoms" in spec
    rows = spec["atoms" if atoms else "program"]
    if not isinstance(rows, list) or (atoms and len(rows) != m // 2):
        raise ValueError(f"expected a program list or {m // 2} atoms")
    residual = weights.copy()
    program = []
    for k, row in enumerate(rows):
        if (not isinstance(row, list) or len(row) != (2 if atoms else 4)
                or any(type(v) is not int for v in row)):
            raise ValueError(f"malformed row {k}")
        i, j, h, t = [2*k, 2*k+1, *row] if atoms else row
        if not (0 <= i < m and 0 <= j < m and i != j and h in H_VALUES and -128 <= t <= 128):
            raise ValueError(f"invalid row {k}: {row}")
        program.append([i, j, h, t])
        residual[i] -= t
        residual[j] -= h*t
    given = spec.get("residual", residual)
    if not isinstance(given, list) or len(given) != m:
        raise ValueError(f"expected {m} residuals")
    for k, (x, r) in enumerate(zip(given, residual, strict=True)):
        if type(x) is not int or abs(x) > 2048:
            raise ValueError(f"residual[{k}] must be an integer in [-2048,2048]")
        if x != r:
            raise ValueError(f"residual[{k}]={x}, expected {r}; reconstructed weight "
                             f"{weights[k] + x - r}, target {weights[k]}")
    return program, residual, tree, late


def _mass(n):
    return sum(1 << j for _, j in fir._digits(n))


def _derive(shape, spec, cert):
    taps = shape[1]
    weights = cert["groups"]
    program, residual, tree, late = _decode(weights, spec)
    sizes = [sum(abs(c) == a for c in taps) for a in weights]
    # Sum of unsigned expanded digit magnitudes bounds every intermediate,
    # including terms that cancel only after the final reduction.
    budget = sum(size * _mass(c) for size, c in zip(sizes, residual))
    budget += sum(_mass(t) * (sizes[i] + _mass(h) * sizes[j]) for i, j, h, t in program)
    work = max(8, 1 + (128 * budget).bit_length())
    body, nodes = [], []

    # Each term is (work-width expression, exact coefficients by delay, depth).
    def save(term, role):
        expr, form, d = term
        w = fir._width(form)
        assert w <= work
        idx = len(nodes)
        nodes.append(dict(name=f"v{idx}", role=role, width=w, depth=d, form=list(form)))
        body.extend([f"  (* keep *) wire signed [{w-1}:0] z{idx};",
                     f"  assign z{idx} = {expr};",
                     f"  wire signed [{work-1}:0] v{idx} = z{idx};"])
        return f"v{idx}", form, d

    def scale(term, c):
        expr, form, depth = term
        ds = list(fir._digits(c))
        extra = (len(ds)-1).bit_length() + int(any(s < 0 for s, _ in ds))
        return fir._scaled(expr, c), tuple(c*v for v in form), depth + extra

    def add(a, b):
        return (f"({a[0]} + {b[0]})", tuple(x+y for x, y in zip(a[1], b[1])),
                max(a[2], b[2]) + 1)

    def reduce(terms):
        terms = list(terms)
        if not terms:
            return "2'sd0", (0,)*len(taps), 0
        if tree == 0:
            while len(terms) > 1:
                terms = [add(*terms[j:j+2]) if j+1 < len(terms) else terms[j]
                         for j in range(0, len(terms), 2)]
        else:
            def rank(term):
                _, form, depth = term
                bits = fir._width(form)
                return (depth, bits) if tree == 1 else (bits, depth)
            while len(terms) > 1:
                terms.sort(key=rank)
                terms = terms[2:] + [add(*terms[:2])]
        return terms[0]

    def combine(terms):
        if late:
            hist = [a for a in terms if not a[1][0]]
            fresh = [a for a in terms if a[1][0]]
            if hist and fresh:
                return add(save(reduce(hist), "history"), reduce(fresh))
        return reduce(terms)

    groups = []
    for weight in weights:
        terms = []
        for j, c in enumerate(taps):
            if abs(c) == weight:
                s = 1 if c > 0 else -1
                terms.append((("-" if s < 0 else "") + f"x{j}",
                              tuple(s if j == k else 0 for k in range(len(taps))), int(s < 0)))
        groups.append(save(combine(terms), "group") if len(terms) > 1 else terms[0])

    products, bases = [], {}
    for i, j, h, t in program:
        if not t:
            continue
        key = i, j, h
        if h and key not in bases:
            bases[key] = save(add(groups[i], scale(groups[j], h)), "basis")
        products.append(scale(bases[key] if h else groups[i], t))
    products.extend(scale(group, c) for group, c in zip(groups, residual) if c)
    expr, form, depth = combine(products)
    assert form == taps
    cert.update(program=program, residual=residual, tree=tree, late=late, nodes=nodes,
                work_width=work, depth=depth, products=len(products), bases=len(bases),
                reconstructed=list(form))
    return _emit(shape, work, body, expr)
