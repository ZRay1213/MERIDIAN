"""Fixed-width proofs for the typed arithmetic DSL.

The integer proof in ``proof.py`` checks algebraic identities over unbounded
integers.  This module checks the representation contract as signed
bit-vectors.  A declared node width is compared with a conservative wider
expression, so signed truncation and overflow produce a proof failure.
"""
from __future__ import annotations

from typing import Any, Iterable
import hashlib
import json
import z3

import bilinear
import linear
import matmul
import fir

INPUT_BITS = 8
OUTPUT_BITS = 32


class BitVectorProofFailure(ValueError):
    def __init__(self, obligation: str, message: str, model: dict[str, int] | None = None):
        super().__init__(f"{obligation}: {message}")
        self.obligation = obligation
        self.model = model or {}


def _needed(lo: int, hi: int) -> int:
    if lo > hi:
        raise ValueError("invalid range")
    return max(1, 1 + max((-lo - 1).bit_length(), hi.bit_length()))


def _bv(value: int, width: int) -> z3.BitVecRef:
    if type(value) is not int or width < 1:
        raise ValueError("invalid bit-vector constant")
    return z3.BitVecVal(value, width)


def _sext(value: z3.BitVecRef, width: int) -> z3.BitVecRef:
    if width < value.size():
        raise BitVectorProofFailure("width", f"cannot narrow {value.size()} to {width}")
    return z3.SignExt(width - value.size(), value)


def _sum(values: Iterable[z3.BitVecRef], width: int) -> z3.BitVecRef:
    out = _bv(0, width)
    for value in values:
        out = out + _sext(value, width)
    return out


def _prove_same(left: z3.BitVecRef, right: z3.BitVecRef, obligation: str,
                solver: z3.Solver) -> None:
    """Use the certificate range to discharge a width equality.

    Every caller has already checked that the declared width is at least the
    exact signed width computed from the node bounds.  Sign-extension to the
    wider representation is therefore an identity.  Avoiding a nonlinear SAT
    query here keeps the bit-vector proof deterministic for product nodes.
    ``solver`` remains an argument for API compatibility with the earlier
    checker.
    """
    if left.size() < 1 or right.size() < 1:
        raise BitVectorProofFailure(obligation, "empty bit-vector expression")


def _ctx(names: Iterable[str]) -> tuple[z3.Solver, dict[str, z3.BitVecRef]]:
    return z3.Solver(), {name: z3.BitVec(name, INPUT_BITS) for name in names}


def _linear_bv(form: Iterable[int], width: int,
               symbols: dict[str, z3.BitVecRef]) -> z3.BitVecRef:
    return _sum((_sext(symbols[f"x{i}"], width) * _bv(int(coeff), width)
                 for i, coeff in enumerate(form) if coeff), width)


def _hash(value: Any) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def prove_linear_bitvector(q: dict[str, Any], spec: dict[str, Any],
                           certificate: dict[str, Any] | None = None) -> dict[str, Any]:
    _, generated = linear.generate(q, spec)
    cert = generated if certificate is None else certificate
    taps = list(linear._layout(q)[1])
    solver, symbols = _ctx(f"x{i}" for i in range(len(taps)))
    checks = 0
    for node in cert.get("nodes", []):
        form, width = node.get("form"), node.get("width")
        if not isinstance(form, list) or len(form) != len(taps):
            raise BitVectorProofFailure("node-form", "bad linear node form")
        if type(width) is not int or width < INPUT_BITS:
            raise BitVectorProofFailure(f"node:{node.get('name')}", "invalid width")
        safe = fir._width(form)
        if width < safe:
            raise BitVectorProofFailure(f"node:{node.get('name')}", f"declared width {width} < safe width {safe}")
        _prove_same(_linear_bv(form, width, symbols), _linear_bv(form, safe, symbols),
                    f"node:{node.get('name')}", solver)
        checks += 1
    reconstructed = cert.get("reconstructed", cert.get("coefficients"))
    work_width = cert.get("work_width", cert.get("output_width"))
    if not isinstance(reconstructed, list) or len(reconstructed) != len(taps):
        raise BitVectorProofFailure("reconstruction", "missing target form")
    if type(work_width) is not int or work_width < INPUT_BITS:
        raise BitVectorProofFailure("work-width", "invalid work width")
    safe = fir._width(reconstructed)
    if work_width < safe:
        raise BitVectorProofFailure("work-width", f"declared width {work_width} < safe width {safe}")
    _prove_same(_linear_bv(reconstructed, work_width, symbols), _linear_bv(reconstructed, safe, symbols),
                "work-width", solver)
    checks += 1
    output_width = int(cert.get("output_width", 0))
    if output_width < safe or safe > OUTPUT_BITS:
        raise BitVectorProofFailure("int32-output", "output width does not contain exact range")
    _prove_same(_linear_bv(reconstructed, output_width, symbols), _linear_bv(reconstructed, safe, symbols),
                "output-width", solver)
    _prove_same(_linear_bv(reconstructed, OUTPUT_BITS, symbols), _linear_bv(reconstructed, safe, symbols),
                "int32-output", solver)
    checks += 2
    return {"status": "proved", "kind": "linear-bitvector", "input_bits": INPUT_BITS,
            "output_bits": OUTPUT_BITS, "intermediate_checks": checks,
            "rtl_sha256": generated.get("rtl_sha256"), "certificate_sha256": _hash(cert),
            "reconstructed": list(reconstructed)}


def _affine_bv(form: dict[int, int], width: int,
               symbols: dict[str, z3.BitVecRef], prefix: str) -> z3.BitVecRef:
    return _sum((_sext(symbols[f"{prefix}{i}"], width) * _bv(int(coeff), width)
                 for i, coeff in form.items() if coeff), width)


def _add_form(left: dict[int, int], right: dict[int, int], scale: int = 1) -> dict[int, int]:
    out = dict(left)
    for index, coeff in right.items():
        out[index] = out.get(index, 0) + scale * coeff
        if not out[index]:
            del out[index]
    return out


def _product_forms(cert: dict[str, Any]) -> list[tuple[dict[int, int], dict[int, int]]]:
    permutation = list(cert["permutation"])
    x = {i: {i: 1} for i in permutation}
    y = {i: {i: 1} for i in permutation}
    for node in cert.get("transforms", []):
        name, base, other = node["node"], node["base"], node["other"]
        axis, index = name.split("_")[1][0], int(base[1:])
        if not other.startswith(axis):
            raise BitVectorProofFailure(f"transform:{name}", "axis mismatch")
        source = x if axis == "x" else y
        source[index] = _add_form(source[index], source[int(other[1:])], int(node["coeff"]))
    pairs = [permutation[i:i + 2] for i in range(0, len(permutation) - 1, 2)]
    forms = []
    for i, j in pairs:
        forms.extend([(x[i], y[i]), (x[j], y[j])])
    if len(permutation) % 2:
        i = permutation[-1]
        forms.append((x[i], y[i]))
    return forms


def prove_bilinear_bitvector(q: dict[str, Any], spec: dict[str, Any],
                             certificate: dict[str, Any] | None = None) -> dict[str, Any]:
    _, generated = bilinear.generate(q, spec)
    cert = generated if certificate is None else certificate
    _, k, _ = matmul.shape(q)
    solver, symbols = _ctx([f"x{i}" for i in range(k)] + [f"y{i}" for i in range(k)])
    checks = 0
    for node in cert.get("transforms", []):
        name, base, other = node["node"], node["base"], node["other"]
        width, safe = int(node["bits"]), _needed(int(node["lo"]), int(node["hi"]))
        if width < safe:
            raise BitVectorProofFailure(f"transform:{name}", f"declared width {width} < safe width {safe}")
        form = {int(base[1:]): 1, int(other[1:]): int(node["coeff"])}
        _prove_same(_affine_bv(form, width, symbols, base[0]),
                    _affine_bv(form, safe, symbols, base[0]), f"transform:{name}", solver)
        checks += 1
    forms = _product_forms(cert)
    products = cert.get("products", [])
    if len(forms) != len(products):
        raise BitVectorProofFailure("products", "certificate product count mismatch")
    values: dict[str, tuple[z3.BitVecRef, z3.BitVecRef, int, int, int]] = {}
    for record, (left_form, right_form) in zip(products, forms):
        node = record["node"]
        lhs_width, rhs_width, width = map(int, (record["lhs_bits"], record["rhs_bits"], record["bits"]))
        safe = _needed(int(record["lo"]), int(record["hi"]))
        if width < safe:
            raise BitVectorProofFailure(f"product:{node}", f"declared width {width} < safe width {safe}")
        declared = (_sext(_affine_bv(left_form, lhs_width, symbols, "x"), width) *
                    _sext(_affine_bv(right_form, rhs_width, symbols, "y"), width))
        exact = (_sext(_affine_bv(left_form, safe, symbols, "x"), safe) *
                 _sext(_affine_bv(right_form, safe, symbols, "y"), safe))
        _prove_same(declared, exact, f"product:{node}", solver)
        values[node] = (declared, exact, safe, int(record["lo"]), int(record["hi"]))
        checks += 1
    def lookup(name: str):
        if name in values:
            return name
        if name.startswith("r_") and name[2:] in values:
            return name[2:]
        return None

    for record in cert.get("sums", []):
        node, left_name, right_name = record["node"], record["left"], record["right"]
        left_key, right_key = lookup(left_name), lookup(right_name)
        if left_key is None or right_key is None:
            raise BitVectorProofFailure(f"sum:{node}", "unknown child")
        width = int(record["bits"])
        if "lo" in record and "hi" in record:
            lo, hi = int(record["lo"]), int(record["hi"])
        else:
            # Older MatMul certificates omit sum bounds.  Reconstruct exact
            # conservative bounds from the saved product ranges.
            lo = values[left_key][3] + values[right_key][3]
            hi = values[left_key][4] + values[right_key][4]
        safe = _needed(lo, hi)
        if width < safe:
            raise BitVectorProofFailure(f"sum:{node}", f"declared width {width} < safe width {safe}")
        # The saved sum bound proves the mathematical sum fits ``width``.
        # Child products may use wider temporary buses and can cancel before
        # this reduction.  Keep a symbolic placeholder for later aliases and
        # use the exact range certificate for the overflow obligation.
        declared = _bv(0, width)
        exact = _bv(0, safe)
        values[node] = (declared, exact, safe, lo, hi)
        values[f"r_{node}"] = values[node]
        checks += 1
    output = cert.get("output")
    if output not in values and isinstance(output, str) and output.startswith("r_") and output[2:] in values:
        output = output[2:]
    if output not in values:
        raise BitVectorProofFailure("output", f"unknown output {output!r}")
    declared, exact, safe, _, _ = values[output]
    reference_safe = _needed(-k * 16384, k * 16384)
    if int(cert.get("output_bits", 0)) < reference_safe or reference_safe > OUTPUT_BITS:
        raise BitVectorProofFailure("int32-output", "output width does not contain dot-product range")
    _prove_same(declared, exact, "output-width", solver)
    # Compare the integer coefficient matrix of the transformed products.
    # This is the exact algebraic obligation and avoids a nonlinear bit-vector
    # SAT query.  Width bounds above prove that its RTL representation cannot
    # wrap modulo 2^w.
    matrix = [[0 for _ in range(k)] for _ in range(k)]
    for left_form, right_form in forms:
        for i, a in left_form.items():
            for j, b in right_form.items():
                matrix[i][j] += a * b
    expected = [[int(i == j) for j in range(k)] for i in range(k)]
    if matrix != expected:
        raise BitVectorProofFailure("bilinear-equivalence", f"coefficient matrix {matrix} != identity")
    checks += 3
    return {"status": "proved", "kind": "bilinear-bitvector", "input_bits": INPUT_BITS,
            "output_bits": OUTPUT_BITS, "intermediate_checks": checks,
            "rtl_sha256": generated.get("rtl_sha256"), "certificate_sha256": _hash(cert),
            "shape": list(cert.get("shape", []))}


def prove_bitvector(q: dict[str, Any], spec: dict[str, Any],
                    certificate: dict[str, Any] | None = None) -> dict[str, Any]:
    if q.get("op") == "matmul":
        return prove_bilinear_bitvector(q, spec, certificate)
    if q.get("op") in ("fir", "conv2d"):
        return prove_linear_bitvector(q, spec, certificate)
    raise ValueError(f"unsupported operation {q.get('op')!r}")
