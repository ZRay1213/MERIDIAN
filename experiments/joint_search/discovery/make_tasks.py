"""Create the discovery study once with --create. Default operation is read-only."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import random

ROOT = Path(__file__).resolve().parent
TASKS = ROOT / "tasks"
# key, independent seed, dimensions, fixed-weight family, coefficients in row-major order
PLAN = [
    ("tm1", 830021, (2, 2, 6), "dynamic", None),
    ("tm2", 830051, (2, 3, 4), "dynamic", None),
    ("tf1", 831013, (34, 12), "repeated", (13,-23,5,13,5,-23,13,5,13,-23,5,-23)),
    ("tf2", 831061, (30, 7), "random", None),
    ("m1", 840023, (1, 2, 10), "dynamic", None),
    ("m2", 840037, (1, 3, 8), "dynamic", None),
    ("m3", 840067, (1, 4, 6), "dynamic", None),
    ("m4", 840103, (3, 3, 6), "dynamic", None),
    ("f1", 841019, (23, 8), "binary", (7,7,-7,7,-7,-7,-7,7)),
    ("f2", 841063, (35, 11), "ternary", (11,0,-11,11,-11,0,0,11,-11,-11,11)),
    ("f3", 841091, (48, 14), "four_level", (-13,3,0,7,3,-13,7,0,-13,3,7,7,0,3)),
    ("f4", 841121, (64, 13), "symmetric", (1,-5,7,13,-19,37,53,37,-19,13,7,-5,1)),
    ("f5", 841157, (80, 5), "random", None),
    ("c1", 851021, (5, 7, 2, 2), "binary", (5,-5,-5,-5)),
    ("c2", 851063, (6, 8, 3, 3), "ternary", (0,9,-9,9,0,-9,-9,9,9)),
    ("c3", 851093, (8, 9, 3, 4), "four_level", (3,-11,0,5,5,0,3,-11,0,5,-11,3)),
    ("c4", 851129, (10, 8, 4, 4), "symmetric",
     (1,-3,-3,1,-3,17,17,-3,-3,17,17,-3,1,-3,-3,1)),
    ("c5", 851153, (9, 10, 2, 3), "random", None),
]


def generate(seed, shape, weights):
    rng = random.Random(seed)

    def vec(n):
        return [rng.randint(-128, 127) for _ in range(n)]

    if len(shape) == 3:
        m, k, n = shape
        return {"op": "matmul", "a": [vec(k) for _ in range(m)], "b": [vec(n) for _ in range(k)]}
    if len(shape) == 2:
        length, k = shape
        return {"op": "fir", "a": vec(length), "b": vec(k) if weights is None else list(weights)}
    h, w, r, s = shape
    a = [vec(w) for _ in range(h)]
    b = vec(r*s) if weights is None else list(weights)
    return {"op": "conv2d", "a": a, "b": [b[j:j+s] for j in range(0, len(b), s)]}


def encode(value):
    return (json.dumps(value, indent=2) + "\n").encode()


def payload():
    files = {}
    records = []
    for key, seed, shape, family, weights in PLAN:
        task = generate(seed, shape, weights)
        split = "train" if key.startswith("t") else "holdout"
        file = f"{split}/{key}.json"
        files[file] = encode(task)
        records.append({
            "id": key, "split": split, "file": file, "op": task["op"],
            "shape": list(shape), "seed": seed, "weight_family": family,
            "sha256": sha256(files[file]).hexdigest(),
        })
    files["manifest.json"] = encode({"version": 1, "tasks": records})
    return files


def check(create=False):
    files = payload()
    if create:
        TASKS.mkdir(exist_ok=False)
        for split in ("train", "holdout"):
            (TASKS / split).mkdir()
        for rel, data in files.items():
            with (TASKS / rel).open("xb") as stream:
                stream.write(data)
    expected = {TASKS / rel for rel in files}
    if set(TASKS.rglob("*.json")) != expected:
        raise ValueError("missing or unexpected JSON files in tasks/")
    for rel, data in files.items():
        if (TASKS / rel).read_bytes() != data:
            raise ValueError(f"mismatch in {rel}")
    print("Verified 4 training and 14 held-out tasks")
    print("Manifest SHA-256", sha256(files["manifest.json"]).hexdigest())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--create", action="store_true", help="only for a new tasks directory")
    check(parser.parse_args().create)
