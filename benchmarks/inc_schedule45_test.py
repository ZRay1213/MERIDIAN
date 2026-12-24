"""Deterministic scheduler safety tests. No EDA outputs are fabricated or reused."""
from dataclasses import replace
from pathlib import Path
import shutil
import tempfile
import unittest

from inc_schedule45 import Scheduler, Task, OUT, WORK
from inc_schedule45_ablate import measurements, table
from compare45 import js, save


class TestDispatch(unittest.TestCase):
    def setUp(self):
        WORK.mkdir(parents=True, exist_ok=True)
        tmp = tempfile.TemporaryDirectory(dir=WORK)
        self.addCleanup(tmp.cleanup)
        d = Path(tmp.name)
        self.runner = Scheduler(d)
        self.sdc = d/"clock.sdc"
        self.sdc.write_text("period 5")
        self.out = []

        def action(sub):
            path = sub/"test"
            path.write_text("OK")
            self.out.append(path)
            return [path]
        self.task = Task("a", "test", {"sdc": self.sdc}, {"mode": "all"}, action)

    def test_singleflight(self):
        r = self.runner.run([self.task, replace(self.task, name="b")])
        self.assertEqual(r["states"], {"a": "done", "b": "shared"})
        self.assertEqual(r["dispatches"], 1)

    def test_mutated_constraint_and_tool(self):
        a = self.runner.run([self.task])
        b = self.runner.run([self.task])
        self.sdc.write_text("period 4")
        c = self.runner.run([self.task])
        d = self.runner.run([replace(self.task, config={"mode": "new"})])
        e = self.runner.run([replace(self.task, tool="another")])
        self.assertEqual([r["dispatches"] for r in (a, b, c, d, e)], [1, 0, 1, 1, 1])
        self.assertEqual(len({r["keys"]["a"] for r in (a, b, c, d, e)}), 4)

    def test_bad_cache_recomputed(self):
        self.runner.run([self.task])
        self.out[-1].write_text("corrupt")
        r = self.runner.run([self.task])
        self.assertIn("invalidated", [e["status"] for e in r["events"]])
        self.assertEqual(r["states"]["a"], "done")

    def test_no_failure_cache_or_downstream(self):
        def fail(d):
            raise ValueError("injected timeout")
        r = self.runner.run([replace(self.task, action=fail),
                             replace(self.task, name="b", after=("a",)),
                             replace(self.task, name="c", tool="unrelated")])
        self.assertEqual(r["states"], {"a": "failed", "b": "blocked", "c": "done"})
        self.assertEqual(self.runner.run([self.task])["states"]["a"], "done")

    def test_input_changed_during_run(self):
        def mutate(d):
            self.sdc.write_text("period 3")
            return self.task.action(d)
        self.assertFalse(self.runner.run([replace(self.task, action=mutate)])["ok"])
        self.assertFalse(self.runner.cache)

    def test_missing_source(self):
        r = self.runner.run([replace(self.task, files={"sdc": self.sdc.parent/"missing"})])
        self.assertEqual(r["dispatches"], 0)
        self.assertFalse(r["ok"])

    def test_empty_result(self):
        self.assertFalse(self.runner.run([replace(self.task, action=lambda d: [])])["ok"])

    def test_dependency_errors_before_execution(self):
        with self.assertRaises(ValueError):
            self.runner.run([replace(self.task, after=("a",))])
        with self.assertRaises(ValueError):
            self.runner.run([replace(self.task, after=("missing",))])
        self.assertFalse(self.out)

    def test_stale_preview_and_evidence(self):
        with tempfile.TemporaryDirectory(dir=WORK) as tmp:
            root = Path(tmp)
            out = root/"schedule"
            core = "ibex"
            for src in ["logic/ibex-off.json", "logic/ibex-on.json", "stream/ibex.json",
                        "early/ibex/score.json", "early/ibex/closure.json", "early/ibex/contact.json",
                        "evidence/ibex.json", "../local/ibex/result.json", "../rc/ibex/result.json"]:
                target = out/src
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(OUT/src, target)
            measurements(core, out)
            for name, keys in [("../rc/ibex/result.json", ["input_sha256", "parent_spef"]),
                               ("early/ibex/closure.json", ["sha256", "def"]),
                               ("evidence/ibex.json", ["final", "spef"])]:
                f = out/name
                obj = js(f)
                obj[keys[0]][keys[1]] = "0"*64
                save(f, obj)
                with self.assertRaises(ValueError):
                    measurements(core, out)
                shutil.copyfile(OUT/name, f)

    def test_no_parent_spef_fallback(self):
        for core in ("ibex", "picorv32"):
            rows = {r["policy"]: r for r in table(measurements(core, OUT))}
            for key in ("local", "local+scheduler"):
                combined = rows["rc+"+key]
                self.assertEqual(combined["no_external_spef_policy"], key)
                self.assertEqual(combined["no_external_spef_s"], rows[key]["pair_s"])
                self.assertEqual(rows[key]["full_audits"], 1)
                self.assertEqual(rows[key]["full_physical"], 1)


if __name__ == "__main__":
    WORK.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(TestDispatch)
    names = [t.id().split(".")[-1] for t in suite]
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    save(OUT/"guards.json", dict(ok=result.wasSuccessful(), tests=names))
    raise SystemExit(int(not result.wasSuccessful()))
