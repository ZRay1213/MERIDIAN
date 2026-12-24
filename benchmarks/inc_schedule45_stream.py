"""Measure parent stream-out after the OpenROAD audit, without running DRC or LVS."""
import argparse
from hashlib import sha256
from pathlib import Path
import shutil
import struct
import subprocess
import sys
from tempfile import mkdtemp
from time import perf_counter

from inc_schedule45 import PARENTS, ECO, OUT, WORK
from compare45 import ROOT, sha, js, require, save, read


def normalized_gds(p):
    """Ignore only BGNLIB/BGNSTR modification and access timestamps."""
    b = bytearray(p.read_bytes())
    i = 0
    header = struct.Struct(">HBB")
    while i < len(b):
        n, tag, typ = header.unpack_from(b, i)
        require(n >= 4 and not n % 2 and i+n <= len(b), "invalid GDS")
        if tag in {1, 5}:
            require(n == 28 and typ == 2, "malformed date")
            b[i+4:i+n] = bytes(24)
        i += n
    return sha256(b).hexdigest()


def stream(core, eco, out, work):
    tag = PARENTS[core]
    src = eco/core/tag/"audit"
    r = src/"result"
    recorded = js(r/"gds-audit.json")
    macro = src/"input/macro.mod.lef"
    require(sha(macro) == recorded["lef"] and sha(r/"final.def") == recorded["def_sha"],
            "wrong layout")
    require(sha(r/"final.gds") == recorded["gds"] == recorded["drc_gds"], "GDS drift")
    work.mkdir(parents=True, exist_ok=True)
    d = Path(mkdtemp(dir=work, prefix=core+"-stream-"))
    shutil.copyfile(r/"final.def", d/"final.def")
    t = perf_counter()
    with (d/"merge.log").open("wb") as log:
        subprocess.run([sys.executable, ROOT/"phys/stream.py", d, "final.def",
                        "--macro-lef", macro], stdout=log, stderr=subprocess.STDOUT,
                       check=True, timeout=180)
    elapsed = perf_counter()-t
    require("No orphan cells" in read(d/"merge.log"), "stream failed")
    require(js(d/"final.geometry.json") == js(r/"final.geometry.json"), "geometry mismatch")
    normalized = normalized_gds(d/"final.gds")
    require(normalized == normalized_gds(r/"final.gds"), "GDS data differs")
    row = dict(core=core, tag=tag, filled_def=recorded["def_sha"], macro=recorded["lef"],
               reference=recorded["gds"], generated=sha(d/"final.gds"),
               timestamp_free_sha256=normalized, elapsed_s=round(elapsed, 6),
               scope="KLayout stream-out including Python launch; filled DEF present, no DRC/LVS")
    out.mkdir(parents=True, exist_ok=True)
    save(out/(core+".json"), row)
    print(core, "same GDS modulo dates", elapsed, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--core", choices=PARENTS, nargs="+", default=list(PARENTS))
    parser.add_argument("--eco", type=Path, default=ECO)
    parser.add_argument("--work", type=Path, default=WORK)
    parser.add_argument("--out", type=Path, default=OUT/"stream")
    a = parser.parse_args()
    for c in a.core:
        stream(c, a.eco.resolve(), a.out.resolve(), a.work.resolve())
