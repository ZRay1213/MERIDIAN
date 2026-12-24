"""Content-keyed task scheduler and measured logic replay for Nangate45 ECOs.

Execution is local. Dependencies are completion barriers. A task must declare
every semantic input, including results read from upstream tasks, as a Path.
The cache is per run, so long-lived environments do not share cached results.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor, wait, FIRST_COMPLETED
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import mkdtemp
from time import perf_counter
from typing import Callable

from compare45 import ROOT, sha, js, require, save

PARENTS = {"ibex": "closure", "picorv32": "postfix"}
OUT = ROOT / "results/incremental45/schedule"
WORK = ROOT.parent / "inc_schedule45"
ECO = ROOT.parent / "openeco45"


def digest(data):
    return hashlib.sha256(json.dumps(data, sort_keys=True, separators=(',', ':'),
                                     allow_nan=False).encode()).hexdigest()


@dataclass(frozen=True)
class Task:
    name: str
    tool: str
    files: dict[str, Path]
    config: dict
    action: Callable[[Path], list[Path]]
    after: tuple[str, ...] = ()

    def signature(self):
        return dict(tool=self.tool, config=self.config,
                    inputs={name: sha(path) for name, path in self.files.items()})


class Scheduler:
    """Submit ready tasks only. Failed or mutated outputs never enter the cache."""
    def __init__(self, work, workers=2, dedup=True):
        self.work = work
        self.work.mkdir(parents=True, exist_ok=True)
        self.workers = workers
        self.dedup = dedup
        self.cache = {}

    def run(self, tasks):
        start = perf_counter()
        events, states, keys, specs = [], {}, {}, {}
        waiting = {t.name: t for t in tasks}
        require(len(waiting) == len(tasks), "non-unique task name")
        require(all(set(t.after) <= waiting.keys() for t in tasks), "unknown prerequisite")
        # Find cycles before making any tool call.
        seen = set()
        while len(seen) < len(tasks):
            ready = {t.name for t in tasks if set(t.after) <= seen} - seen
            require(ready, "cyclic prerequisites")
            seen.update(ready)

        def event(name, status, **info):
            events.append(dict(name=name, status=status, t_s=round(perf_counter()-start, 6),
                               **info))

        def execute(task, key):
            run = Path(mkdtemp(dir=self.work, prefix=key[:12]+"-"))
            t0 = perf_counter()
            result = task.action(run)
            elapsed = perf_counter()-t0
            require(result and all(p.is_file() and p.stat().st_size for p in result), "empty output")
            require(digest(task.signature()) == key, "input changed while running")
            return {p: sha(p) for p in result}, elapsed

        def intact(result):
            return all(p.is_file() and sha(p) == h for p, h in result.items())

        def finish(name, status, **info):
            states[name] = status
            event(name, status, **info)

        for name in waiting:
            event(name, "queued")
        running, active = {}, {}
        with ThreadPoolExecutor(max_workers=self.workers) as pool:
            while waiting or running:
                for name, task in list(waiting.items()):
                    if any(states.get(d) in ("failed", "blocked") for d in task.after):
                        del waiting[name]
                        finish(name, "blocked")
                        continue
                    if not all(d in states for d in task.after):
                        continue
                    try:
                        spec = task.signature()
                        key = keys[name] = digest(spec)
                        specs[key] = spec
                        if self.dedup and key in self.cache:
                            if intact(self.cache[key]):
                                del waiting[name]
                                finish(name, "hit")
                                continue
                            del self.cache[key]
                            event(name, "invalidated")
                        if self.dedup and key in active:
                            active[key].append(task)
                            del waiting[name]
                            event(name, "joined")
                            continue
                        if len(running) == self.workers:
                            continue
                        event(name, "dispatch")
                        ticket = pool.submit(execute, task, key)
                        group = [task]
                        running[ticket] = (key, group)
                        if self.dedup:
                            active[key] = group
                        del waiting[name]
                    except Exception as exc:
                        waiting.pop(name, None)
                        finish(name, "failed", error=str(exc))
                if not running:
                    continue
                for future in wait(running, return_when=FIRST_COMPLETED).done:
                    key, group = running.pop(future)
                    active.pop(key, None)
                    try:
                        result, elapsed = future.result()
                        if self.dedup:
                            self.cache[key] = result
                        finish(group[0].name, "done", action_s=round(elapsed, 6),
                               output_sha256=[h for h in result.values()])
                    except Exception as exc:
                        for task in group:
                            finish(task.name, "failed", error=str(exc))
                        continue
                    for task in group[1:]:
                        try:
                            require(digest(task.signature()) == key and intact(result),
                                    "joined input or output changed")
                            finish(task.name, "shared")
                        except Exception as exc:
                            finish(task.name, "failed", error=str(exc))
        elapsed = perf_counter()-start
        dispatch = [keys[e["name"]] for e in events if e["status"] == "dispatch"]
        return dict(workers=self.workers, dedup=self.dedup, elapsed_s=round(elapsed, 6),
                    requests=len(tasks), distinct_keys=len(set(keys.values())),
                    dispatches=len(dispatch), repeated_dispatches=len(dispatch)-len(set(dispatch)),
                    ok=all(s in ("hit", "done", "shared") for s in states.values()),
                    states=states, keys=keys, manifests=specs, events=events)


def binary(tool):
    exe = shutil.which(tool)
    require(exe, "missing "+tool)
    return Path(exe).resolve()


def logic_tasks(core, case, tag, after):
    from agentic_audit45 import prove, map_pins
    from agentic45 import source
    design = source(core, 1)
    base = design/"native45/input"
    net = case/"final.v"
    proof = case/"cec/result.json"
    expected = js(case/"audit/inputs.json")
    require(sha(net) == expected["netlist"] == js(proof)["mapped"], "netlist")
    require(sha(base/"clock.sdc") == expected["clock.sdc"], "clock constraint")
    require(sha(base/"cells.lib") == expected["cells.lib"], "logic library")
    config = dict(core=core, corner="Nangate45", scope="geometry-only ECO",
                  python=sys.version.split()[0])
    common = dict(netlist=net, sdc=base/"clock.sdc", library=base/"cells.lib",
                  driver=Path(__file__), adapter=ROOT/"benchmarks/agentic_audit45.py")
    cec = dict(common, golden=base/"top.v", cut=ROOT/"benchmarks/lec45.py",
               yosys=binary("yosys"), abc=binary("yosys-abc"), expected=proof)
    sim = dict(common, node=binary("node"), program=design/"flow/results/Abin/images.hex",
               batch=design/"flow/results/Abin/batch.json", script=ROOT/"native/activity.mjs",
               gates=ROOT/"phys/flow/gates.mjs", pinmap=ROOT/"native/pin_saif.py",
               liberty=ROOT/"phys/flow/lab/Nangate45.lib", trace=case/"commits.json",
               activity=case/"activity.json", pin_saif=case/"audit/input/post.saif")
    require(sha(sim["pin_saif"]) == expected["post.saif"], "SAIF identity")

    def run_proof(d):
        sub = d/"candidate"
        sub.mkdir()
        shutil.copyfile(cec["golden"], d/"gold.v")
        shutil.copyfile(net, sub/"final.v")
        prove(core, sub)
        out = sub/"cec/result.json"
        require(js(out) == js(proof), "new proof differs")
        return [out, sub/"cec/cec.log"]

    def run_activity(d):
        shutil.copyfile(net, d/"final.v")
        with (d/"activity.log").open("wb") as log:
            subprocess.run([sim["node"], "activity.mjs", "-", design, "final.v", d],
                           cwd=ROOT/"native", stdout=log, stderr=subprocess.STDOUT,
                           check=True, timeout=300)
        map_pins(d, d/"audit")
        require(js(d/"commits.json") == js(sim["trace"]) and
                js(d/"activity.json") == js(sim["activity"]), "workload mismatch")
        require(sha(d/"audit/input/post.saif") == expected["post.saif"], "pin activity mismatch")
        return [d/"commits.json", d/"activity.json", d/"audit/input/post.saif"]

    return [Task(tag+"/cec", "yosys+abc", cec, config, run_proof, after),
            Task(tag+"/activity", "node+pin_saif", sim, config, run_activity, after)]


def run_logic(core, eco, out, work, mode):
    tag = PARENTS[core]
    first = logic_tasks(core, eco/core/tag, tag, ())
    last = logic_tasks(core, eco/core/"contact", "contact", tuple(t.name for t in first))
    # The two stages retain their true sequential dependency. Compare the same
    # worker count to isolate reuse from concurrency.
    data = Scheduler(work/core, workers=2, dedup=(mode == "on")).run(first+last)
    data.update(core=core, mode=mode, parent=tag, child="contact",
                unit="Meridian adapter invocation", timing="host wall; includes input and output hashing")
    out.mkdir(parents=True, exist_ok=True)
    save(out/(core+"-"+mode+".json"), data)
    print(core, mode, data["states"], data["elapsed_s"], flush=True)
    require(data["ok"], str([e for e in data["events"] if e["status"] == "failed"]))
    require(data["distinct_keys"] == 2, "logic input identity changed")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--core", choices=PARENTS, nargs="+", default=list(PARENTS))
    parser.add_argument("--mode", choices=("off", "on"), nargs="+")
    parser.add_argument("--eco", type=Path, default=ECO)
    parser.add_argument("--work", type=Path, default=WORK)
    parser.add_argument("--out", type=Path, default=OUT/"logic")
    a = parser.parse_args()
    for c in a.core:
        for m in a.mode or (["off", "on"] if c == "ibex" else ["on", "off"]):
            run_logic(c, a.eco.resolve(), a.out.resolve(), a.work.resolve(), m)
