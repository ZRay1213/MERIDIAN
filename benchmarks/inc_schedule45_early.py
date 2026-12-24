"""Test raw (unfilled) DEF before spending an OpenROAD audit on an ECO.

The first decision only needs the design, previously proved logic and layout
libraries. Historical reports are loaded solely by the subsequent scoring step.
"""
import argparse
import gzip
from pathlib import Path
import shutil
import subprocess
import sys
from time import perf_counter

from compare45 import ROOT, read, save, js, sha, require
from inc_local45 import nets, screen, reference_marks, db
from inc_schedule45 import Scheduler, Task, ECO, WORK, OUT, PARENTS

PD = ROOT/"phys/pd"


def trial(core, candidate, out, work):
    design = ROOT/"results/ibex_compare"/core/"native45/input"
    original = ROOT/"results/openroad_local45"/core/"original/final.def.gz"
    tag = candidate.name
    sources = dict(def_input=candidate/"final.def", netlist=candidate/"final.v",
                   proof=candidate/"cec/result.json", golden=design/"top.v",
                   macro=design/"macro.mod.lef", original_def_gz=original,
                   cells=PD/"NangateOpenCellLibrary.gds", tech=PD/"NangateOpenCellLibrary.tech.lef",
                   lyt=PD/"FreePDK45.lyt", stream=ROOT/"phys/stream.py", merge=PD/"def2stream.py",
                   local=ROOT/"benchmarks/inc_local45.py", tree=ROOT/"benchmarks/eco_tree45.py",
                   sdc=design/"clock.sdc", adapter=Path(__file__))
    result = {}

    def action(d):
        t0 = perf_counter()
        p = d/tag
        r = p/"audit/result"
        r.mkdir(parents=True)
        (p/"cec").mkdir()
        for source, target in [("def_input", p/"final.def"), ("netlist", p/"final.v"),
                               ("golden", d/"gold.v"), ("proof", p/"cec/result.json")]:
            shutil.copyfile(sources[source], target)
        save(p/"audit/inputs.json", {"design.def": sha(p/"final.def"), "netlist": sha(p/"final.v")})
        with gzip.open(original, "rt") as src:
            base = nets(src.read())
        t1 = perf_counter()
        with (p/"merge.log").open("wb") as log:
            subprocess.run([sys.executable, sources["stream"], p, "final.def",
                            "--macro-lef", sources["macro"]], stdout=log, stderr=subprocess.STDOUT,
                           check=True, timeout=180)
        require("No orphan cells" in read(p/"merge.log") and
                "dummy macro" not in read(p/"merge.log").lower(), "unresolved master")
        (p/"final.gds").replace(r/"final.gds")
        t2 = perf_counter()
        record = screen(base, p)
        result.update(record, prepare_s=t1-t0, stream_s=t2-t1, screen_s=perf_counter()-t2)
        save(d/"decision.json", result)
        return [d/"decision.json"]

    task = Task(tag, "unfilled-def-stream+local",
                sources, dict(core=core, klayout=db.__version__, fill=False), action)
    dispatch = Scheduler(work, workers=1).run([task])
    require(dispatch["ok"], str(dispatch["events"]))
    data = dict(core=core, raw_def=True, requires_full_for_acceptance=True,
                elapsed_s=dispatch["elapsed_s"], dispatch=dispatch, **result)
    out.mkdir(parents=True, exist_ok=True)
    save(out/(tag+".json"), data)
    print(core, tag, "raw DEF", data["status"], data["elapsed_s"], "s", flush=True)
    return data


def score(eco, core, out):
    scores = {}
    for tag in (PARENTS[core], "contact"):
        p = eco/core/tag
        r = p/"audit/result"
        verdict = js(out/(tag+".json"))
        require(verdict["sha256"]["def"] == sha(p/"final.def") and
                verdict["sha256"]["v"] == sha(p/"final.v"), "candidate changed")
        audit = js(r/"gds-audit.json")
        drc = js(r/"final.drc.json")
        lvs = js(r/"lvs.json")
        require(audit["gds"] == sha(r/"final.gds") == audit["drc_gds"]
                and audit["def_sha"] == sha(r/"final.def") and drc == audit["drc"], "full GDS")
        expected = reference_marks(r/"final.lyrdb")
        coords = {k: [(c, tuple(loc)) for c, loc in values] for k, values in verdict["marks"].items()}
        pairs = sorted(sorted(x) for x in lvs["sample"]["shorts"])
        scores[tag] = dict(decision_match=(verdict["status"] == "reject") ==
                           (drc["total"] > 0 or not lvs["passed"]), filled_gds=audit["gds"],
                           counts_match=verdict["drc"] == drc["errors"],
                           coordinates_match=coords == expected,
                           shorts_match=len(pairs) == lvs["shorts"] and pairs == verdict["shorts"],
                           gaps_match=not (lvs["opens"] or lvs["missing"] or verdict["gaps"]))
    save(out/"score.json", scores)
    print(core, scores, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--eco", type=Path, default=ECO)
    parser.add_argument("--work", type=Path, default=WORK)
    parser.add_argument("--out", type=Path, default=OUT/"early")
    parser.add_argument("--core", choices=PARENTS, nargs="+", default=list(PARENTS))
    parser.add_argument("--tag", help="screen a new candidate with an existing cut proof; skip scoring")
    parser.add_argument("--score-only", action="store_true")
    args = parser.parse_args()
    require(not (args.tag and args.score_only), "single candidate cannot be scored")
    for c in args.core:
        dest = args.out.resolve()/c
        if not args.score_only:
            for stage in ([args.tag] if args.tag else [PARENTS[c], "contact"]):
                trial(c, args.eco.resolve()/c/stage, dest, args.work.resolve())
        if not args.tag:
            score(args.eco.resolve(), c, dest)
