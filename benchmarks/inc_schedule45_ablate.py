"""Factorial ablation for one failing and one passing proposal per core.

Measured components and replayed critical paths are deliberately separate.
Timing covers validation only. No routing search or speculative parallelism.
"""
import csv
from itertools import product
from pathlib import Path
import argparse

from compare45 import js, save, require
from inc_schedule45 import digest, OUT, PARENTS


def pct(base, new):
    return round(100*(base-new)/base, 3)


def logic(core, out, a, b):
    result = {}
    keys = []
    for mode in ("off", "on"):
        d = js(out/"logic"/(core+"-"+mode+".json"))
        require(d["ok"] and d["workers"] == 2 and d["requests"] == 4 and
                d["distinct_keys"] == 2 and d["core"] == core and
                d["dedup"] == (mode == "on") and d["dispatches"] == (2 if mode == "on" else 4),
                "bad measured logic trial")
        keys.append(d["keys"])
        for key, rec in d["manifests"].items():
            files = rec["inputs"]
            require(key == digest(rec) and rec["config"]["core"] == core and
                    files["netlist"] == a["inputs"]["netlist"] and
                    files["sdc"] == a["inputs"]["clock.sdc"] and
                    files["library"] == a["inputs"]["cells.lib"], "stale logic signature")
        work = 0
        for e in d["events"]:
            if e["status"] != "done":
                continue
            sig = d["manifests"][d["keys"][e["name"]]]
            stage = b if e["name"].startswith("contact/") else a
            files = sig["inputs"]
            if sig["tool"] == "yosys+abc":
                require(files["expected"] == stage["cec"] == e["output_sha256"][0], "proof drift")
                work += 3
            else:
                require(sig["tool"] == "node+pin_saif" and e["output_sha256"] ==
                        [stage["trace"], stage["activity"], stage["inputs"]["post.saif"]],
                        "activity drift")
                work += 1
        parent_end = max(e["t_s"] for e in d["events"]
                         if e["status"] == "done" and e["name"].startswith(a["tag"]+"/"))
        r = {k: d[k] for k in ("requests", "dispatches", "repeated_dispatches", "elapsed_s")}
        r.update(child_wall_s=round(d["elapsed_s"]-parent_end, 6), tool_processes=work,
                 parent_wall_s=parent_end)
        result[mode] = r
    require(keys[0] == keys[1], "logic tools or requests changed across arms")
    result["wall_reduction_pct"] = pct(result["off"]["elapsed_s"], result["on"]["elapsed_s"])
    result["mean_first_pair_s"] = round(sum(result[m]["parent_wall_s"] for m in ("off", "on"))/2, 6)
    return result


def measurements(core, out):
    ev = js(out/"evidence"/(core+".json"))
    a, b = ev["parent"], ev["final"]
    require(a["tag"] == PARENTS[core] and not a["checks"]["accept"] and
            b["tag"] == "contact" and b["checks"]["accept"] and digest(b) == ev["final_digest"],
            "wrong reference")
    lc = js(out.parent/"local"/core/"result.json")
    rc = js(out.parent/"rc"/core/"result.json")
    stream = js(out/"stream"/(core+".json"))
    scored = js(out/"early"/core/"score.json")
    require(stream["reference"] == a["gds"] and stream["filled_def"] == a["filled_def"],
            "wrong filled stream")
    require(lc["both_match"] and lc["core"] == rc["core"] == core, "local verdict")
    early = {}
    for name, st in [("before", a), ("after", b)]:
        raw = js(out/"early"/core/(st["tag"]+".json"))
        rec = lc[name]
        score = scored[st["tag"]]
        require(all(score.values()) and score["filled_gds"] == st["gds"] and
                raw["status"] == rec["status"] == ("escalate" if st["checks"]["accept"] else "reject"),
                "screen disagreement")
        require(raw["marks"] == rec["marks"] and raw["shorts"] == rec["shorts"] and
                raw["drc"] == rec["drc"] == st["checks"]["drc"]["errors"] and rec["matches"]
                and not raw["gaps"] and rec["sha256"]["gds"] == st["gds"], "physical evidence")
        for screen in (raw, rec):
            h = screen["sha256"]
            require(h["def"] == st["inputs"]["design.def"] and h["v"] == st["inputs"]["netlist"]
                    and h["cec"] == st["cec"], "wrong local ECO")
        require(raw["dispatch"]["ok"] and raw["dispatch"]["elapsed_s"] == raw["elapsed_s"],
                "missing stream task")
        early[name] = raw["elapsed_s"]
    r = rc["input_sha256"]
    require(r["before_def"] == a["inputs"]["design.def"] and
            r["after_def"] == b["inputs"]["design.def"] and r["parent_spef"] == a["spef"] and
            rc["reference_sha256"] == b["spef"] and rc["requires_full_validation"]
            and rc["decision"] == "preview_only" and rc["full_rcx_s"] == b["guest"]["rcx_s"]
            and all(r[k] == b["inputs"][k] for k in ("tech.lef", "macro.mod.lef", "rcx_patterns.rules")),
            "RC preview or rule mismatch")
    raw = a["host_s"]
    after_proof = raw["audit"]+raw["physical"]
    full = b["host_s"]["audit"]+b["host_s"]["physical"]
    return dict(core=core, proof_s=raw["cec"], historical_parent_after_proof_s=round(after_proof, 3),
                historical_parent_s=round(raw["cec"]+after_proof, 3), historical_final_s=round(full, 3),
                historical_both_s=round(raw["cec"]+after_proof+full, 3),
                early_unfilled_s=early, post_proof_reduction_pct=pct(after_proof, early["before"]),
                filled_stream_s=stream["elapsed_s"], existing_gds_s=round(lc["prepare_s"]+lc["before"]["seconds"],6),
                filled_path_s=round(raw["cec"]+raw["audit"]+stream["elapsed_s"]+
                                    lc["prepare_s"]+lc["before"]["seconds"], 6),
                live_logic=logic(core, out, a, b), live_preview_s=rc["wall_s"],
                rcx_guest_s=rc["rcx_s"], full_guest_rcx_s=rc["full_rcx_s"],
                rc_exact=rc["exact"], mismatched_rc_nets=rc["net_mismatches"],
                first_violations=a["checks"]["drc"]["total"], first_shorts=a["checks"]["lvs"]["shorts"],
                final_validation=ev["final_digest"], final_checks=b["checks"])


def table(x):
    # With no early rejection, the archive already includes a proof and activity.
    # If we skip the parent audit, it would be wrong to get its SAIF for free.
    # Charge both parent logic tools using the common mean of the two measured
    # first-request walls, before the unfilled stream. This also keeps cold
    # variance out of the marginal contribution of child deduplication.
    rows = []
    for mode, rc, local in [("manual", False, False), *product(("off", "on"), (False, True), (False, True))]:
        ident = "manual" if mode == "manual" else "+".join(
            s for s, enabled in (("rc", rc), ("local", local), ("scheduler", mode == "on"))
            if enabled) or "uncached"
        measured = x["live_logic"].get(mode)
        child_logic = measured["child_wall_s"] if measured else 0
        first = (x["live_logic"]["mean_first_pair_s"]+x["early_unfilled_s"]["before"]
                 if local else x["historical_parent_s"])
        child = child_logic+x["historical_final_s"]+(x["live_preview_s"] if rc else 0)
        if local:
            child += x["early_unfilled_s"]["after"]
        # An early reject produces no SPEF. That arm can only preview with
        # a supplied, hash-matched SPEF from the same rejected geometry.
        source = "external_exact_parent" if rc and local else "parent_audit" if rc else "unused"
        rows.append(dict(core=x["core"], policy=ident, parent_spef_source=source,
                         first_reject_s=round(first, 3),
                         child_validation_s=round(child, 3), pair_s=round(first+child, 3),
                         logical_requests=measured["requests"] if measured else 2,
                         logical_dispatches=measured["dispatches"] if measured else 2,
                         duplicate_dispatches=measured["repeated_dispatches"] if measured else 0,
                         full_audits=1 if local else 2, full_physical=1 if local else 2,
                         prefilters=2 if local else 0, rc_previews=int(rc),
                         decision="reject/escalate+pass" if local else "reject/pass",
                         final_validation=x["final_validation"]))
    for row in rows:
        cold_policy = (row["policy"].removeprefix("rc+") if row["parent_spef_source"] == "external_exact_parent"
                       else row["policy"])
        cold = next(r for r in rows if r["policy"] == cold_policy)
        row.update(first_vs_manual_pct=pct(rows[0]["first_reject_s"], row["first_reject_s"]),
                   vs_uncached_pct=pct(rows[1]["pair_s"], row["pair_s"]),
                   vs_manual_pct=pct(rows[0]["pair_s"], row["pair_s"]),
                   no_external_spef_policy=cold_policy, no_external_spef_s=cold["pair_s"])
    require(len({r["final_validation"] for r in rows}) == 1 and
            all(r["full_audits"] >= 1 and r["full_physical"] >= 1 for r in rows), "missing final audit")
    return rows


def run(out):
    require(js(out/"guards.json")["ok"], "scheduler guards failed")
    stats = [measurements(core, out) for core in PARENTS]
    rows = [row for x in stats for row in table(x)]
    save(out/"summary.json", dict(scope="Measured tools and archival checks, not fresh end-to-end EDA",
                                  rc_policy="An early-rejected parent has no fresh SPEF. Skip RC preview "
                                            "unless an external exact parent SPEF is supplied.",
                                  measured_and_historical=stats, serial_replay=rows))
    with (out/"ablation.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    for x in stats:
        print(x["core"], x["live_logic"], x["early_unfilled_s"])
        for r in rows:
            if r["core"] == x["core"]:
                print(r["policy"], r["first_reject_s"], r["pair_s"], r["vs_manual_pct"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=OUT)
    run(parser.parse_args().out.resolve())
