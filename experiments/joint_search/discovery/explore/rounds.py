"""Review only authentic queue replies, then feed the verifier's result to Qwen."""
import sys
from quest import OUT, language as L, ask, parse
from matrices import verify

def prior(n):
    history=[]
    for i in range(1,n):
        name=f"explore_{i}"
        data=L.read(OUT/f"{name}.reply.json")
        try:
            proposal=parse(i,data["message"]["content"])
        except ValueError:
            history.append(dict(invalid_json=data["message"]["content"]))
            continue
        entry=dict(proposal=proposal,verification=verify(proposal))
        metrics=OUT/f"{name}.feedback.json"
        if metrics.exists():
            entry["physical"]=L.read(metrics)
        history.append(entry)
        L.save(OUT/f"{name}.audit.json",entry)
    return history

def run(n, advice):
    history=prior(n)
    proposal=ask(n,history,advice)
    print(prior(n+1)[-1],flush=True)

if __name__=='__main__':
    run(int(sys.argv[1]),sys.argv[2])
