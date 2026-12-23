"""Run the same discovered-memory workload through PicoRV32 and Ibex.

The two runs share the input workload and the learned A memory model.  Each
backend gets an independent result directory for RTL, mapping, and fabric proof.
"""
from __future__ import annotations

import json
import argparse
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "phys"))

from certify import combinational  # noqa: E402
from common import dump  # noqa: E402
from stages import prepare  # noqa: E402
from route45 import mapping45
from prove_fabric45 import prove


def run_one(label: str, arch: str, until: str, dest: Path, transform=None) -> dict:
    out = dest / label
    out.mkdir(parents=True, exist_ok=False)
    source = ROOT / "benchmarks" / "generated" / "machsuite_compatible.json"
    started = time.time()
    key = prepare(out, source, "A", arch, transform)
    record = {
        "label": label,
        "arch": arch,
        "input": str(source.relative_to(ROOT)),
        "key": key,
        "tasks": len(json.loads((out / "outputs.json").read_text())),
        "outputs": len(json.loads((out / "flow" / "results" / key / "batch.json").read_text())),
        "rtl": "PASS",
    }
    if until in {"mapping", "logic"}:
        record["mapping"] = mapping45(out)
    if until == "logic":
        record["formal"] = combinational(out)[0]
        dump(out / "proof" / key / "result.json", record["formal"])
        prove(out)
        record["fabric_bmc"] = json.loads((out / "proof/read_write_read/result.json").read_text())
    record["elapsed_s"] = round(time.time() - started, 3)
    dump(out / "comparison-status.json", record)
    return record


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("until", choices=["rtl", "mapping", "logic"], nargs="?", default="rtl")
    parser.add_argument("--out", type=Path, default=ROOT / "results" / "ibex_compare")
    args = parser.parse_args()
    dest = args.out.resolve()
    if dest.exists() and any(dest.iterdir()):
        parser.error("Refusing to overwrite existing runs and route checkpoints. Use --out with a fresh directory.")
    rows = [run_one("picorv32", "mul8", args.until, dest), run_one("ibex", "ibex", args.until, dest)]
    dump(dest / "summary.json", {"until": args.until, "runs": rows})
    print(json.dumps(rows, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
