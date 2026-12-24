"""Additional standard-protocol templates outside the four-attempt comparison."""
from backend import CFG, Path, inputs, read, run_one, sys, parallel

def extra(q):
    if q["op"] == "fir":
        return ["transpose"]
    if q["op"] == "matmul" and len(q["b"]) >= 4 and not len(q["b"]) % 2:
        return ["winograd"]
    return []

if __name__ == "__main__":
    root = Path(sys.argv[1]).resolve()
    jobs = [(root/f.stem, k) for f in inputs("holdout") for k in extra(read(f))]
    parallel(jobs, lambda pair: run_one(*pair, pair[1]), int(sys.argv[2]))
