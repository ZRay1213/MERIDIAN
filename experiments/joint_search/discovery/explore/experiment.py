"""Physically evaluate exploratory candidates only on a fresh train/tm1 scratch run."""
from quest import BASE, OUT, HERE, language as L

def baseline():
    L.verify_platform(L.PDK)
    q = L.parse(L.read(HERE.parent / "tasks" / "train" / "tm1.json"))
    if (BASE/"task.json").exists():
        assert L.read(BASE/"task.json") == q
    else:
        L.init(q,BASE,L.CFG["seed"])
    b = L.run_one(BASE,"baseline","baseline")
    if not b["metrics"]["feasible"]:
        raise RuntimeError("baseline failed")
    return q,b

def summarize(rec,b):
    metrics=rec["metrics"]
    brief={k:metrics[k] for k in ("area","energy","period","wire","max_mhz","feasible","cycles","outputs","checks","setup","hold","rtl_sha","pin_sha","route_sha","sdc_sha","gate_valid","side","vias") if k in metrics}
    return dict(metrics=brief, train_cost=L.cost(metrics,b["metrics"]), elapsed_s=rec["seconds"])

def run(spec, label, origin):
    import primitive
    from matrices import miter
    q,b=baseline()
    rtl,cert=primitive.generate(q,spec)
    pr=L.prove_rtl(q,rtl)
    d=BASE/label
    d.mkdir(exist_ok=True)
    L.save(d/"certificate.json",cert)
    L.save(d/"proof.json",pr)
    L.save(OUT/f"{label}.certificate.json",dict(origin=origin,cert=cert,proof=pr))
    (OUT/f"{label}.sv").write_text(rtl)
    (OUT/f"{label}.smt2").write_text(miter(spec))
    if (d/"result.json").exists():
        assert (d/"dut.sv").read_text()==rtl
        rec=L.read(d/"result.json")
    else:
        t=L.time.monotonic()
        try:
            L.design(q,label,d,L.PDK,L.CFG["seed"],rtl)
            L.route(d,L.PDK,L.read(BASE/"geometry.json"))
            metrics=L.measure(q,d,L.PDK)
            L.accept(q,d,L.PDK,metrics,pr)
            rec=dict(name=label,metrics=metrics,mapped_graph=L.fingerprint(d/"mapped.v"))
        except Exception as exc:
            (d/"error.log").write_text(L.traceback.format_exc())
            rec=dict(name=label,metrics=dict(feasible=False,checks=dict(execution=False)),error=type(exc).__name__)
        rec["seconds"]=round(L.time.monotonic()-t,2)
        L.save(d/"result.json",rec)
    report=dict(origin=origin,baseline=summarize(b,b),candidate=summarize(rec,b))
    L.save(OUT/f"{label}.route.json",report)
    print(report, flush=True)

def repair5():
    from rounds import prior
    from primitive import repair_P
    row=prior(6)[4]
    assert row["verification"]["accepted"] is False
    original=row["proposal"]
    fixed=repair_P(original["P"])
    run(fixed,"compiler_repair_5",dict(source="explore_5",model_success=False,
        method="compiler kept P and derived Q by exact inverse transpose",original=original))


if __name__ == "__main__":
    import argparse
    p=argparse.ArgumentParser()
    p.add_argument("--repair5",action="store_true")
    args=p.parse_args()
    if args.repair5:
        repair5()
    else:
        baseline()
