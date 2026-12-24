"""Restore logic and prefilter inputs from tracked records, without original VM files.

Checks archived full validation and reported metrics. No synthetic full reports
are constructed. This does not recreate the failed parents' large SPEFs.
"""
import argparse
import gzip
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory

from compare45 import ROOT, js, read, sha, require
from inc_local45 import restore, verify
from inc_schedule45 import OUT, PARENTS, WORK
from inc_schedule45_ablate import measurements, table
from inc_schedule45_evidence import DATA, validate


def build(work):
    validate(DATA)
    for core, tag in PARENTS.items():
        restore(core, work)
        verify(core, work)
        orig = DATA/core/"contact"
        bundle = js(OUT/"evidence"/(core+".json"))
        for stage_name, label in [("parent", tag), ("final", "contact")]:
            st = bundle[stage_name]
            archived = DATA/core/label
            d = work/core/label
            results = d/"audit/result"
            inp = js(d/"audit/inputs.json")
            checks = st["checks"]
            require(st["core"] == core and st["tag"] == label and st["inputs"] == inp, "manifest")
            require(sha(d/"final.def") == inp["design.def"] and sha(d/"final.v") == inp["netlist"]
                    and sha(d/"cec/result.json") == st["cec"], "logic pair")
            require(sha(results/"final.gds") == st["gds"] and sha(results/"final.def") == st["filled_def"]
                    and sha(results/"final.cdl") == st["cdl"], "physical provenance")
            require(js(results/"final.drc.json") == checks["drc"] and
                    all(js(results/"lvs.json")[k] == v for k, v in checks["lvs"].items()), "full results")
            require(js(archived/"stage-times.json") == st["host_s"], "time drift")
            require(st["openroad"] == read(archived/"audit/result/run.log").splitlines()[0].strip(),
                    "tool version drift")
            if label == "contact":
                require(js(orig/"archive.json")["audit/result/final.spef"] == st["spef"], "full SPEF")
            else:
                require(js(archived/"post.json")["spef_sha256"] == st["spef"], "parent SPEF manifest")
            shutil.copyfile(archived/"activity.json", d/"activity.json")
            # The archive intentionally carries one copy of this unchanged trace.
            shutil.copyfile(orig/"commits.json", d/"commits.json")
            target = d/"audit/input"
            target.mkdir(exist_ok=True)
            with gzip.open(orig/"audit/input/post.saif.gz", "rb") as src:
                with (target/"post.saif").open("wb") as dst:
                    shutil.copyfileobj(src, dst)
            require(st["activity"] == sha(d/"activity.json") and st["trace"] == sha(d/"commits.json")
                    and inp["post.saif"] == sha(target/"post.saif"), "trace reuse")
            fixed = ROOT/"results/ibex_compare"/core/"native45/input"
            for f in ("macro.mod.lef", "clock.sdc", "cells.lib", "rcx_patterns.rules", "tech.lef"):
                require(sha(fixed/f) == inp[f], "rule drift "+f)
                shutil.copyfile(fixed/f, target/f)
        rows = table(measurements(core, OUT))
        saved = js(OUT/"summary.json")["serial_replay"]
        require(rows == [row for row in saved if row["core"] == core], "ablation mismatch")
        print(core, "tracked records and replay checked", flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, help="new directory for logic, stream and early replay inputs")
    args = p.parse_args()
    if args.out:
        args.out.mkdir(parents=True)
        build(args.out.resolve())
    else:
        WORK.mkdir(exist_ok=True, parents=True)
        with TemporaryDirectory(dir=WORK) as tmp:
            build(Path(tmp))
