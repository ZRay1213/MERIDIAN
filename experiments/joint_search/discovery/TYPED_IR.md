# Typed IR and candidate provenance

`typed_ir.py` carries the workload contract beside a candidate expression. It
records the operation and shape, signed INT8 inputs, signed INT32 outputs, the
computed intermediate width, the stream protocol, the algebraic expression,
the schedule, and explicit preconditions. Existing JSON specs remain accepted
by `linear.py`, `bilinear.py`, and `backend.py`.

`status.py` keeps model and implementation quality separate. A model answer can
be wrong in its residual while the deterministic compiler repairs it and emits a
fully verified circuit. The status fields are independent booleans

- `raw-valid`
- `compiler-repaired`
- `rtl-valid`
- `gate-valid`
- `ppa-win`

The `stage` field reports the highest reached stage. `ppa-win` compares the
candidate geometric mean of area, independent energy, and critical period with
the direct baseline, or with a caller-provided strong reference.

```python
from typed_ir import TypedIR
from status import classify_candidate

ir = TypedIR.from_task(task, spec)
assert ir.input_type.to_dict() == {"width": 8, "signed": True}
assert ir.output_type.to_dict() == {"width": 32, "signed": True}

status = classify_candidate(
    formal=formal,
    spec=spec,
    candidate_dir=path,
    record=result,
    baseline_metrics=baseline["metrics"],
)
```
