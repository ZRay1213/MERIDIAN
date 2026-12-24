"""Exploratory Qwen requests. No calls to the frozen policy or schema."""
from pathlib import Path
import os, sys, json
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import language

ROOT = Path(os.environ.get("EXPLORE_ROOT", HERE / ".scratch"))
QUEUE = ROOT / "queue"
BASE = ROOT / "explore" / "tm1"
OUT = Path(os.environ.get("EXPLORE_OUT", HERE / "evidence"))

def request(i, history, advice=""):
    assert 1 <= i <= 6
    def pair(item):
        return dict(type="array", items=item, minItems=2, maxItems=2)
    matrix = pair(pair(dict(type="integer", minimum=-4, maximum=4)))
    schema = language.obj(P=matrix, Q=matrix)
    goal = """Invent a nontrivial exact integer decomposition of a*b+c*d into TWO products.
Input vectors x=(a,c), y=(b,d). Choose complete 2x2 integer matrices P and Q.
Compute (P[0] dot x)*(Q[0] dot y) + (P[1] dot x)*(Q[1] dot y).
It must equal a*b+c*d for ALL signed integers. Thus transpose(P) times Q must equal the identity.
Do not use a signed permutation or the direct products. At least one row of each matrix must mix both inputs.
Return BOTH matrices, row-major. Keep coefficients small for efficient hardware. Check all four coefficients yourself.
Never repeat a previous answer. Output only JSON."""
    content = goal + "\n" + advice + "\nVerified previous attempts:\n" + json.dumps(history,separators=(",",":"))
    if i>=5:
        normal = dict(type="integer", minimum=-4, maximum=4)
        nonzero = language.enum([1,-1,2,-2,3,-3,4,-4])
        schema = language.obj(**{f"{m}{r}{c}": (nonzero if m=="P" and r==0 else normal)
                                 for m in "PQ" for r in range(2) for c in range(2)})
        content = ("Failed or measured attempts with verifier feedback:\\n" + json.dumps(history,separators=(",",":"))
                   + "\\n" + goal.replace("row-major", "as eight named entries")
                   + "\\n" + advice)
    return dict(messages=[dict(role="system",content="Design exact arithmetic circuits. Minimize routed area, energy per result and period."),
                         dict(role="user",content=content)],seed=8100+i,schema=schema)

def ask(i, history, advice=""):
    req = request(i,history,advice)
    name = f"explore_{i}"
    OUT.mkdir(exist_ok=True)
    if not QUEUE.is_dir():
        raise RuntimeError("set EXPLORE_ROOT to the parent of an active local queue")
    response = language.infer(QUEUE,name,req)
    for suffix,data in [("ask",req),("reply",response)]:
        archive = OUT / f"{name}.{suffix}.json"
        if archive.exists() and language.read(archive)!=data:
            raise RuntimeError("selected a different experiment's evidence directory")
        if not archive.exists():
            language.save(archive,data)
    print(name, response["message"]["content"], flush=True)
    return parse(i,response["message"]["content"])

def parse(i,text):
    data = json.loads(text)
    if i<5:
        return data
    if set(data)!={f"{m}{r}{c}" for m in "PQ" for r in range(2) for c in range(2)}:
        raise ValueError("unexpected fields")
    return {m:[[data[f"{m}{r}{c}"] for c in range(2)] for r in range(2)] for m in "PQ"}

if __name__=="__main__":
    ask(1,[])
