"""Bounded sequential equivalence for two ``stencil`` RTL modules.

The check compares reset, input-valid stalls, output-valid timing, and result
bits over a configurable number of clock steps.  Yosys lowers both RTLs to a
single public-output miter and its SAT engine searches every unconstrained input
sequence.  Initial registers are fixed to reset values for this smoke-level
proof.  A full unbounded proof still needs an inductive invariant for designs
with arbitrary frame lengths.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import tempfile
from pathlib import Path
from typing import Any


MODULE_RE = re.compile(r"(\bmodule\s+)([A-Za-z_$][A-Za-z0-9_$]*)")


def _rename_stencil(rtl: str, name: str) -> str:
    match = MODULE_RE.search(rtl)
    if match is None or match.group(2) != "stencil":
        raise ValueError("RTL must contain a top module named stencil")
    return rtl[:match.start(2)] + name + rtl[match.end(2):]


def _miter() -> str:
    # Compare only the public stream contract. Internal register names and
    # arithmetic DAGs may differ, which is the purpose of this check.
    return """module equiv(
  input wire clk, rst, in_valid,
  input wire signed [7:0] pixel,
  output wire ok
);
  wire ov_ref, ov_cand;
  wire signed [31:0] result_ref, result_cand;
  ref ref_i(.clk(clk), .rst(rst), .in_valid(in_valid), .pixel(pixel),
            .out_valid(ov_ref), .result(result_ref));
  cand cand_i(.clk(clk), .rst(rst), .in_valid(in_valid), .pixel(pixel),
              .out_valid(ov_cand), .result(result_cand));
  assign ok = (ov_ref == ov_cand) && (result_ref == result_cand);
endmodule
"""


def _script(steps: int) -> str:
    if steps < 1:
        raise ValueError("steps must be positive")
    # The explicit public-output miter leaves internal state names free to
    # change. Both machines receive the same unconstrained stream every step.
    return f"""\
read_verilog -sv ref.sv cand.sv miter.sv
proc
memory_map
opt_clean
hierarchy -top equiv
flatten
opt_clean
sat -seq {steps} -set-init-zero -set-def-inputs -prove ok 1 -verify
"""


def run(reference: str, candidate: str, *, steps: int = 5,
        timeout: float = 120.0, workdir: Path | None = None) -> dict[str, Any]:
    """Run the Yosys sequential miter and return a serializable certificate.

    ``passed`` means the bounded SAT query proved all assertions for every
    input sequence of length ``steps``.  A failing query returns ``passed``
    false and retains Yosys' counterexample text for diagnosis.
    """
    ref = _rename_stencil(reference, "ref")
    cand = _rename_stencil(candidate, "cand")
    owned = workdir is None
    tmp = tempfile.TemporaryDirectory(prefix="meridian-seq-") if owned else None
    root = Path(tmp.name if tmp else workdir)
    root.mkdir(parents=True, exist_ok=True)
    (root / "ref.sv").write_text(ref)
    (root / "cand.sv").write_text(cand)
    (root / "miter.sv").write_text(_miter())
    (root / "equiv.ys").write_text(_script(steps))
    try:
        proc = subprocess.run(
            ["yosys", "-s", "equiv.ys"], cwd=root,
            text=True, capture_output=True, timeout=timeout,
        )
        output = (proc.stdout + proc.stderr).strip()
        passed = proc.returncode == 0
        return {
            "tool": "yosys-sat",
            "mode": "bounded-sequential-equivalence",
            "steps": steps,
            "initial_state": "zero",
            "inputs": "unconstrained each step",
            "passed": passed,
            "returncode": proc.returncode,
            "output": output[-4000:],
        }
    except subprocess.TimeoutExpired as exc:
        return {
            "tool": "yosys-sat",
            "mode": "bounded-sequential-equivalence",
            "steps": steps,
            "initial_state": "zero",
            "inputs": "unconstrained each step",
            "passed": False,
            "returncode": None,
            "timeout_seconds": timeout,
            "output": str(exc),
        }
    finally:
        if tmp is not None:
            tmp.cleanup()


def compare(reference: str, candidate: str, *, steps: int = 5,
            timeout: float = 120.0) -> dict[str, Any]:
    """Alias with a name that reads naturally from tests and callers."""
    return run(reference, candidate, steps=steps, timeout=timeout)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference", type=Path)
    parser.add_argument("candidate", type=Path)
    parser.add_argument("--steps", type=int, default=5)
    parser.add_argument("--timeout", type=float, default=120.0)
    parser.add_argument("--certificate", type=Path)
    args = parser.parse_args()
    cert = run(args.reference.read_text(), args.candidate.read_text(),
               steps=args.steps, timeout=args.timeout)
    text = json.dumps(cert, ensure_ascii=False, indent=2)
    print(text)
    if args.certificate:
        args.certificate.write_text(text + "\n")
    return 0 if cert["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
