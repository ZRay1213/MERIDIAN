# Staged backend and manager

`backend.run_one` exposes three modes for the same candidate directory.

```text
fast      Typed IR, fixed-width proof, RTL generation and RTL proof
physical  fast plus synthesis, placement, CTS, route, RCX, STA and power
signoff   physical plus the local artifact, layout, hash and activity audit
```

The historical call `run_one(base, key, spec)` remains a physical run. New
callers can select a mode explicitly.

```python
from manager import HardwareManager, RunRequest

manager = HardwareManager()
request = RunRequest(base=workload, key="theory", task=task, mode="fast")
fast = manager.run(request)
```

The manager owns the lifecycle. `DesignSpecialist` proposes structured
mathematical candidates, `FormalSpecialist` performs fast admission, and
`BackendSpecialist` invokes physical or signoff work. Specialists return
records and do not mutate a manifest directly.

Each candidate has a content-addressed `.stages/` directory. The cache key
includes the task, candidate spec, protocol and platform library reference.
Physical and signoff stages use `ResourceScheduler`. The default is one EDA
slot, which is safe for the current UTM guest. Set
`MERIDIAN_BACKEND_SLOTS` when the host has enough memory for concurrent runs.

Wirelength is a feedback pressure alongside area, energy and period. A MatMul
wire-pressure mutation changes pair motion, cut and order while preserving the
bilinear identity. A FIR or Conv2D wire-pressure mutation changes the reduction
tree and late-reduction schedule. These mutations re-enter fast formal
admission before any new physical run.

The multi-agent replay now uses the same design and formal specialists as the
manager. It remains a pre-P&R benchmark. Physical PPA is only produced by the
staged backend.

The first regression summary is in
`evidence/staged_backend_regression.json`. It records a passing MatMul fast
run and cache hit, the local OpenROAD preflight result, and the existing Ibex
full-top Manifest status.
