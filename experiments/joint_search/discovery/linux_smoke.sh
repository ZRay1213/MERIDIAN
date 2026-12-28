#!/bin/sh
set -eu
ROOT=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
command -v python3 >/dev/null || { echo "missing python3" >&2; exit 2; }
command -v yosys >/dev/null || { echo "missing yosys" >&2; exit 2; }
command -v iverilog >/dev/null || { echo "missing iverilog" >&2; exit 2; }
command -v vvp >/dev/null || { echo "missing vvp" >&2; exit 2; }
command -v z3 >/dev/null || { echo "missing z3" >&2; exit 2; }
cd "$ROOT"
PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest -v test_typed_ir_status.py test_bitvector.py test_auto_iterate.py
PYTHONDONTWRITEBYTECODE=1 python3 -B test_seq_equiv.py
PYTHONDONTWRITEBYTECODE=1 python3 -B - <<'PY'
import test_discovery
test_discovery.frozen()
test_discovery.negative_tests()
print('PASS discovery proof gate')
PY
PYTHONDONTWRITEBYTECODE=1 python3 -B intrinsic.py --verify
PYTHONDONTWRITEBYTECODE=1 python3 -B deployment.py --verify
printf '%s\n' 'PASS Linux offline smoke'
