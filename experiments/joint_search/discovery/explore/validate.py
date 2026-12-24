"""Offline validation. No inference and no membership in the frozen comparison."""
import argparse
import hashlib
from unittest.mock import patch
from quest import OUT, HERE, QUEUE, parse, language as L
from matrices import verify, miter
from primitive import generate, repair_P
import test_mm_search as legacy


def validate(queue=False):
    sha=lambda b: hashlib.sha256(b).hexdigest()
    history=[]
    hashes={}
    for i in range(1,7):
        name=f"explore_{i}"
        prompt=L.read(OUT/f"{name}.ask.json")
        raw=L.read(OUT/f"{name}.reply.json")
        assert raw["model"]==L.CFG["model"] and raw["done"]
        assert prompt["seed"]==8100+i
        assert L.json.dumps(history,separators=(",",":")) in prompt["messages"][-1]["content"]
        if queue:
            assert prompt==L.read(QUEUE/f"{name}.ask")
            assert raw==L.read(QUEUE/f"{name}.reply")
        s=parse(i,raw["message"]["content"])
        check=verify(s)
        if "counterexample" in check:
            case=check["counterexample"]
            x,y=case["x"],case["y"]
            dot=lambda a,b: sum(u*v for u,v in zip(a,b,strict=True))
            assert sum(dot(a,x)*dot(b,y) for a,b in zip(s["P"],s["Q"],strict=True))==case["actual"]
            assert dot(x,y)==case["expected"]!=case["actual"]
        assert not check["accepted"]
        history.append(dict(proposal=s,verification=check))
        assert L.read(OUT/f"{name}.audit.json")==history[-1]
    print("PASS six original responses, prompts, feedback and counterexamples")
    task=L.read(HERE.parent/"tasks"/"train"/"tm1.json")
    spec=repair_P(history[4]["proposal"]["P"])
    rtl,cert=generate(task,spec)
    assert (OUT/"compiler_repair_5.sv").read_text()==rtl
    assert (OUT/"compiler_repair_5.smt2").read_text()==miter(spec)
    fixture=L.read(OUT/"compiler_repair_5.certificate.json")
    assert cert==fixture["cert"] and not fixture["origin"]["model_success"]
    proof=L.prove_rtl(task,rtl)
    assert proof["sha256"]==fixture["proof"]["sha256"]
    # These hand-written unit cases are not candidates or model responses.
    fixtures=[[[1,2],[2,5]], [[-1,-1],[2,1]], [[-1,2],[-2,3]], [[-1,0],[3,-1]], [[0,-1],[1,3]], [[2,3],[3,4]]]
    designs=[rtl]
    for P in fixtures:
        src,_=generate(task,repair_P(P))
        assert L.prove_rtl(task,src)["rtl_multiplier_nodes"]==2
        designs.append(src)
    for perm in ([[1,0],[0,1]],[[0,-1],[1,0]]):
        assert not verify(dict(P=perm,Q=perm))["accepted"]
    with patch.object(legacy, "HERE", HERE):
        count=legacy.simulate(*L.matmul.shape(task), designs)
    print("PASS compiler repair and",len(fixtures),"synthetic unit examples,",count,"Icarus outputs")
    if (OUT/"compiler_repair_5.route.json").exists():
        route=L.read(OUT/"compiler_repair_5.route.json")
        b,r=(route[k]["metrics"] for k in ("baseline","candidate"))
        if r["feasible"]:
            assert all(b[k]==r[k] for k in ["sdc_sha","route_sha","pin_sha","cycles","outputs","side"])
            assert all(r["checks"].values()) and all(b["checks"].values())
            assert r["rtl_sha"]==proof["sha256"]
            assert abs(L.cost(r,b)-route["candidate"]["train_cost"])<1e-9
            print("PASS physical evidence, cost",L.cost(r,b))
    for f in sorted(OUT.iterdir()):
        if f.is_file() and f.name!="manifest.json":
            assert "/Users/" not in f.read_text() and "/private/tmp/" not in f.read_text()
            hashes[f.name]=sha(f.read_bytes())
    if queue:
        L.save(OUT/"manifest.json",hashes)
    elif (OUT/"manifest.json").exists():
        assert L.read(OUT/"manifest.json")==hashes
    print("PASS sanitized evidence",len(hashes))


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--compare-queue",action="store_true")
    validate(p.parse_args().compare_queue)
