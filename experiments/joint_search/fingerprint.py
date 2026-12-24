"""Exact structural fingerprints for this lab's flat, named-pin Yosys netlists.

Ports are anchored by direction, bit, range and name. Cell types and pin names
label a bipartite multigraph of cells and signal bits. Internal names, module
names, declaration order, instance order and pin order do not label the graph.
Unused wire *declarations* are ignored. Unused cells, disconnected logic and
sequential feedback remain part of the graph.

Input must be a pre-elaborated mapped netlist.
It accepts simple scalar pin connections, bit selects, one-bit constants and
scalar assigns. Unsupported syntax, including hierarchy, parameters, slices,
concatenation and behavioral statements, raises ValueError. Use on valid,
already flattened files with the same standard-cell library. The digest covers
mapped structure only. Verify arithmetic equivalence, placement and timing
separately. Commutative pin
swaps and explicit buffers remain distinct. SHA-256 collisions are possible.
Canonical search stops with ValueError beyond 20,000 branches or depth 100.
Run python3 -B fingerprint.py for built-in tests, optionally followed by one
or more mapped.v paths to check invariance under alpha renaming and reordering.
"""
import hashlib
import json
from pathlib import Path
import re

_TOKEN = re.compile(r"\\\S+|//[^\n]*|/\*.*?\*/|[a-zA-Z_$][a-zA-Z0-9_$]*|1'[bBdDhH][01xXzZ]|\d+|\S", re.S)
_PORT = {"input", "output", "inout"}


def _parse(text):
    tokens = [s for s in _TOKEN.findall(text) if not s.startswith(("//", "/*"))]
    tokens.reverse()
    widths, ports, cells = {}, {}, []

    def take():
        if not tokens:
            raise ValueError("unexpected end of mapped netlist")
        return tokens.pop()

    def accept(s):
        if tokens and tokens[-1] == s:
            tokens.pop()
            return True
        return False

    def need(s):
        if not accept(s):
            raise ValueError(f"expected {s!r}, got {tokens[-1:]!r}")

    def name():
        t = take()
        if t.startswith("\\"):
            return t[1:]
        if t[0].isalpha() or t[0] in "_$":
            return t
        raise ValueError(f"expected name, got {t!r}")

    def declaration(kind):
        if kind != "wire":
            accept("wire")
        signed = accept("signed")
        width = ()
        if accept("["):
            hi = int(take())
            need(":")
            width = (hi, int(take()))
            need("]")
        return kind, signed, width

    def declare(n, info):
        kind, signed, width = info
        if widths.setdefault(n, width) != width:
            raise ValueError(f"inconsistent ranges for {n}")
        if kind != "wire":
            if n in ports:
                raise ValueError(f"duplicate port {n}")
            ports[n] = (kind, signed, width)

    def ref():
        if tokens and tokens[-1] == ")":
            return None
        if tokens[-1].startswith("1'"):
            return take()[-1].lower()
        n = name()
        bit = None
        if accept("["):
            bit = int(take())
            need("]")
        return (n, bit)

    need("module")
    name()
    need("(")
    header = set()
    info = None
    if not accept(")"):
        while True:
            if tokens[-1] in _PORT:
                info = declaration(take())
            n = name()
            if n in header:
                raise ValueError(f"duplicate header port {n}")
            header.add(n)
            if info:
                declare(n, info)
            if not accept(","):
                break
        need(")")
    need(";")
    while not accept("endmodule"):
        kind = name()
        if kind in _PORT or kind == "wire":
            info = declaration(kind)
            declare(name(), info)
            while accept(","):
                declare(name(), info)
        elif kind == "assign":
            lhs = ref()
            need("=")
            cells.append((("assign",), {"lhs": lhs, "rhs": ref()}))
        else:
            name()
            need("(")
            pins = {}
            if not accept(")"):
                while True:
                    need(".")
                    pin = name()
                    if pin in pins:
                        raise ValueError(f"duplicate pin {pin}")
                    need("(")
                    pins[pin] = ref()
                    need(")")
                    if not accept(","):
                        break
                need(")")
            cells.append((("cell", kind), pins))
        need(";")
    if tokens or header != set(ports):
        raise ValueError("expected one flat module with declared ports")
    return ports, widths, cells


def _canonical(text):
    ports, widths, cells = _parse(text)
    labels, edges, nets = [], [], {}

    def node(label):
        labels.append(label)
        edges.append([])
        return len(labels) - 1

    for n, (kind, signed, width) in ports.items():
        bits = range(min(width), max(width)+1) if width else (None,)
        for bit in bits:
            nets[n, bit] = node(("port", n, kind, signed, width, bit))
    for label, pins in cells:
        u = node(label)
        for pin, signal in pins.items():
            if signal is None:
                v = node(("open",))
            else:
                if signal not in nets:
                    if isinstance(signal, str):
                        nets[signal] = node(("constant", signal))
                    else:
                        n, bit = signal
                        width = widths.get(n, ())
                        if (bit is None) != (not width) or (width and not min(width) <= bit <= max(width)):
                            raise ValueError(f"expected scalar or in-range bit, got {signal}")
                        nets[signal] = node(("wire",))
                v = nets[signal]
            edges[u].append((pin, v))
            edges[v].append((pin, u))

    # Port bits and constants are uniquely named roots. At each visited node,
    # every unique (pin, neighbor label) edge determines its endpoint even
    # through cycles. Repeated pins on a shared net need no arbitrary tie break.
    roots = sorted((v for v in nets.values() if labels[v][0] != "wire"), key=labels.__getitem__)
    rank = {}
    budget = 20000

    def record(u):
        return labels[u], tuple(sorted((p, rank[v]) for p, v in edges[u] if v in rank))

    def visit(vertices, queue, depth=0):
        nonlocal budget
        budget -= 1
        if budget < 0 or depth > 100:
            raise ValueError("netlist too symmetric for canonical search budget")
        for u in queue:
            rank[u] = len(rank)
        for u in queue:
            single = {}
            for pin, v in edges[u]:
                if v not in rank:
                    key = (pin, labels[v])
                    single[key] = v if key not in single else None
            for key in sorted(single):
                v = single[key]
                if v is not None and v not in rank:
                    rank[v] = len(rank)
                    queue.append(v)

        # Partition what is left after removing ranked vertices. Each component
        # includes edges back to its ranked boundary. Try every tied root and
        # store the least complete representation, not just a color histogram.
        rest = vertices.difference(queue)
        components = []
        while rest:
            component = [rest.pop()]
            for u in component:
                for _, v in edges[u]:
                    if v in rest:
                        rest.remove(v)
                        component.append(v)
            choice = min(map(record, component))
            group = set(component)
            components.append(min(visit(group, [u], depth+1) for u in component if record(u) == choice))
        result = tuple(map(record, queue)), tuple(sorted(components))
        for u in queue:
            del rank[u]
        return result

    return visit(set(range(len(labels))), roots)


def fingerprint(path: Path) -> str:
    """Return a SHA-256 hex digest, raising ValueError on unsupported netlists."""
    try:
        graph = _canonical(Path(path).read_text())
    except IndexError as exc:
        raise ValueError(f"incomplete netlist {path}") from exc
    payload = json.dumps(graph, separators=(",", ":")).encode()
    return hashlib.sha256(payload).hexdigest()


def _test(paths):
    """Run in-memory checks without changing any mapped netlist."""
    original = """module top(clk, d, y);
      input clk;
      input [1:0] d;
      output y;
      wire y;
      wire a, b;
      DFF_X1 ff (.D(a),.CK(clk),.Q(b),.QN());
      MUX2_X1 mux (.A(d[0]),.B(b),.S(d[1]),.Z(a));
      BUF_X1 buf1 (.A(b),.Z(y));
    endmodule"""
    shuffled = r"""// changed the module, internal names and declaration order
    module renamed(output y, input [1:0] d, input clk);
      wire \alias[1][3] ;
      wire p;
      BUF_X1 tmp (.Z(y),.A(p));
      /* arbitrary ; code */ MUX2_X1 two (.Z(\alias[1][3] ),.S(d[1]),.B(p),.A(d[0]));
      DFF_X1 one (.CK(clk),.QN(),.Q(p),.D(\alias[1][3] ));
    endmodule"""
    base = _canonical(original)
    assert base == _canonical(shuffled)
    for before, after in [
        ("DFF_X1", "DFF_X2"), ("d[0]", "d[1]"), ("[1:0]", "[0:1]"),
        ("output y", "input y"), ("clk", "clock"), (".CK(clk)", ".CK(b)"),
        (".D(a),.CK(clk)", ".CK(a),.D(clk)"), (".QN()", ".QN(c)"),
        (".B(b)", ".B(a)"), (".A(d[0]),.B(b)", ".A(b),.B(d[0])"),
        ("endmodule", "INV_X1 spare(.A(y),.ZN(n)); endmodule"),
    ]:
        assert base != _canonical(original.replace(before, after)), before

    def rings(successors):
        return ("module feedback(); wire a,b,c,d; " +
                "".join(f"INV_X1 i{x} (.A({x}),.ZN({y}));" for x,y in zip("abcd", successors)) +
                " endmodule")

    # All vertices in each of these 2-regular graphs have the same local
    # neighborhoods. A four-cell ring must differ from two two-cell rings.
    assert _canonical(rings("bcda")) == _canonical(rings("dabc"))
    assert _canonical(rings("bcda")) != _canonical(rings("badc"))
    # Check all four-cell, one-input-per-cell wiring patterns against brute
    # force simultaneous cell and signal renaming, including self feedback.
    from itertools import permutations, product
    classes, graphs = {}, {}
    for wiring in product(range(4), repeat=4):
        variants = []
        for perm in permutations(range(4)):
            alt = [None] * 4
            for i, neighbor in enumerate(wiring):
                alt[perm[i]] = perm[neighbor]
            variants.append(tuple(alt))
        key = min(variants)
        graph = _canonical(rings("".join("abcd"[v] for v in wiring)))
        assert classes.setdefault(key, graph) == graph
        assert graphs.setdefault(graph, key) == key
    assert len(classes) == len(graphs) == 19

    one = "module tie(output y); assign y = 1'b1; endmodule"
    assert _canonical(one) != _canonical(one.replace("1'b1", "1'b0"))
    for text in [original+original, original.replace("d[0]", "d[2]"),
                 original.replace(".CK(clk)", ".D(clk)"), one.replace("1'b1", "a ^ b")]:
        try:
            _canonical(text)
        except ValueError:
            pass
        else:
            raise AssertionError("unsupported netlist was silently accepted")
    print("PASS synthetic graph checks")
    hashes = set()
    for path in paths:
        path = Path(path)
        text = path.read_text()
        # Real laboratory files use a non-ANSI header, one semicolon per
        # declaration or cell instance and no escaped semicolons.
        body = text.split(";")
        permuted = ";".join([body[0], *reversed(body[1:-1]), body[-1]])
        permuted = re.sub(r"\b_(\d+)_\b", r"renamed_\1", permuted)
        permuted = re.sub(r"\\(\S+)", r"\\renamed_\1", permuted)
        assert _canonical(text) == _canonical(permuted), path
        hashes.add(fingerprint(path))
    if paths:
        print(f"PASS {len(paths)} mapped files, {len(hashes)} unique fingerprints")


if __name__ == "__main__":
    import sys
    _test(sys.argv[1:])
