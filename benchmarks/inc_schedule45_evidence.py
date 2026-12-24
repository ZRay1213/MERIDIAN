"""Read-only verification of the four frozen post-route stages used in the replay."""
import argparse
from pathlib import Path
from time import perf_counter

from compare45 import ROOT, js, sha, save, read, require, timing
from inc_schedule45 import ECO, OUT, PARENTS, digest
from feedback_cost45 import physical, clocks
from agentic_results45 import limits, def_area, check_connections, sha_gz
from verify_openroad45 import validate

DATA = ROOT / "results/openroad_local45"


def stage(core, tag, eco):
    p = eco/core/tag
    a = p/"audit"
    r = a/"result"
    copy = DATA/core/tag
    native = ROOT/"results/ibex_compare"/core/"native45/input"
    inp = js(a/"inputs.json")
    proof = js(p/"cec/result.json")
    post = js(p/"post.json")
    activity = js(p/"activity.json")
    trace = js(p/"commits.json")
    info = js(r/"gds-audit.json")
    drc = js(r/"final.drc.json")
    lvs = js(r/"lvs.json")
    log = read(r/"run.log")
    labels = ("audit/inputs.json", "cec/result.json", "stage-times.json", "activity.json",
              "audit/result/annotation.json", "audit/result/gds-audit.json",
              "audit/result/final.drc.json", "audit/result/lvs.json")
    for f in labels:
        require(js(p/f) == js(copy/f), f+" metadata drift")
    for f in ("run.log", "pinpoint.rpt", "workload.rpt", "annotation.rpt", "drc.log", "lvs.log"):
        require((r/f).is_file() and (copy/"audit/result"/f).is_file() and
                read(r/f) == read(copy/"audit/result"/f), f+" report drift")
    for f, h in inp.items():
        require(sha(p/"final.v" if f == "netlist" else a/"input"/f) == h, f+" input changed")
    for f in ("clock.sdc", "cells.lib", "tech.lef", "macro.mod.lef", "rcx_patterns.rules",
              "nangate.cdl", "rc.tcl"):
        require(sha(native/f) == inp[f], f+" constraint or technology drift")
    require(inp["design.def"] == sha(p/"final.def") == sha_gz(copy/"final.def.gz"), "DEF")
    require(inp["netlist"] == sha_gz(copy/"final.v.gz") == proof["mapped"] and proof["proved"]
            and proof["source"] == sha(native/"top.v"), "CEC inputs")
    require("Networks are equivalent" in read(p/"cec/cec.log"), "CEC log")
    require(sha(a/"inputs.json") == post["sta_input"], "audit manifest")
    require(trace == js(DATA/core/"contact/commits.json") and
            activity["outputs"] == len(trace) == 55, "trace mismatch")
    area, masters = def_area(p/"final.def", native/"macro.mod.lef")
    check_connections(p, masters)
    require("ROUTED 1" in log and "MERIDIAN DONE" in log and
            "[ERROR" not in log and "OPTIONAL FAILED" not in log, "routing audit")
    require(post["spef_sha256"] == sha(r/"final.spef") and "RCX-" in log, "SPEF")
    rc = js(r/"annotation.json")
    require(rc == post["rc"] and rc["passed"] and not rc["partial"] and not rc["unresolved"],
            "incomplete annotation")
    sta = timing(log)
    require(sta and all(post[k] == v for k, v in sta.items()) and
            min(sta["setup_ns"], sta["hold_ns"]) >= 0 and
            sta["setup_tns_ns"] == sta["hold_tns_ns"] == 0, "STA")
    require(not any(limits(r).values()) and not read(r/"pinpoint.rpt").strip(), "electrical limits")
    power = next(float(l.split()[4])*1000 for l in read(r/"workload.rpt").splitlines()
                 if l.startswith("Total"))
    require(power > 0 and abs(post["total_mW"]-power) < 1e-6, "power")
    require(info["def_sha"] == sha(r/"final.def") == post["def_after_fill"]
            and info["gds"] == sha(r/"final.gds") == info["drc_gds"]
            and info["cdl"] == sha(r/"final.cdl") and info["lef"] == inp["macro.mod.lef"],
            "physical inputs")
    require(drc == info["drc"] and drc["total"] == sum(drc["errors"].values()), "DRC mismatch")
    require((info["lvs_exit"] == 0) == lvs["passed"] ==
            (not any(lvs[k] for k in ("bad_masters", "missing", "opens", "shorts"))), "LVS")
    passed = not drc["total"] and lvs["passed"]
    if tag == "contact":
        for f, h in js(copy/"archive.json").items():
            require(sha(p/f) == h, "final archive drift "+f)
        row = js(copy/"final-summary.json")["result"]
        require(row["area_um2"] == area["with_taps_um2"] and
                abs(row["power_mW"]-power) < 1e-6 and
                all(row[k] == sta[k] for k in ("setup_ns", "hold_ns")) and
                row["cycles"] == activity["cycles"], "PPA mismatch")
        reuse = js(copy/"reused.json")
        require(reuse == dict(netlist=inp["netlist"], proof=sha(p/"cec/result.json"),
                              trace=sha(p/"commits.json"), pin_saif=inp["post.saif"]), "manual reuse")
    else:
        require(post == js(copy/"post.json"), "parent post")
    require(passed == (tag == "contact"), "unexpected acceptance")
    return dict(tag=tag, core=core, inputs=inp, cec=sha(p/"cec/result.json"),
                trace=sha(p/"commits.json"), activity=sha(p/"activity.json"),
                cuts=proof["compared_bits"], cycles=activity["cycles"], commits=len(trace),
                spef=post["spef_sha256"], gds=info["gds"], cdl=info["cdl"], filled_def=info["def_sha"],
                checks=dict(accept=passed, sta=sta, electrical=limits(r), rc=rc, drc=drc,
                            lvs={k: lvs[k] for k in ("passed","missing","opens","shorts","terminals")},
                            area_um2=area["with_taps_um2"], power_mW=round(power, 6)),
                openroad=log.splitlines()[0].strip(), host_s=js(p/"stage-times.json"),
                guest=clocks(r/"run.log"), physical=physical(r))


def verify(eco, out):
    t = perf_counter()
    validate(DATA)
    for core, parent in PARENTS.items():
        a, b = [stage(core, tag, eco) for tag in (parent, "contact")]
        require(all(a[k] == b[k] for k in ("trace", "cec", "activity", "cycles", "openroad")),
                "not the same logic and workload")
        diff = {k for k in a["inputs"].keys() | b["inputs"].keys()
                if a["inputs"].get(k) != b["inputs"].get(k)}
        require(diff == {"design.def"} and a["gds"] != b["gds"] and a["spef"] != b["spef"],
                "geometry-only pairing failed")
        out.mkdir(parents=True, exist_ok=True)
        save(out/(core+".json"), dict(parent=a, final=b, final_digest=digest(b)))
        print(core, parent, "rejected; contact verified", digest(b), flush=True)
    print("Read-only verification wall seconds", round(perf_counter()-t, 3), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--eco", type=Path, default=ECO)
    parser.add_argument("--out", type=Path, default=OUT/"evidence")
    args = parser.parse_args()
    verify(args.eco.resolve(), args.out.resolve())
