#!/bin/sh
# Portable setup for an empty .runtime. Requires Python 3.12, Icarus, Yosys and curl.
set -eu
base=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
runtime=${MERIDIAN_RUNTIME:-"$base/.runtime"}
mkdir -p "$runtime"
for tool in python3 yosys iverilog vvp curl; do command -v "$tool" >/dev/null || { echo "Missing $tool" >&2; exit 1; }; done
if ! command -v openroad >/dev/null && ! test -x "$runtime/eda/bin/openroad"; then
  python3 -m pip install --target "$runtime/eda" lln-openroad==26.4.post6
fi
if ! PYTHONPATH="$runtime/py" python3 -c 'import klayout.db' 2>/dev/null; then
  python3 -m pip install --target "$runtime/py" klayout==0.30.4.post1
fi
python3 -B "$base/get_platform.py" "$runtime/platform"
PYTHONPATH="$runtime/eda:$runtime/py" PATH="$runtime/eda/bin:$PATH" openroad -version
python3 -B "$base/verification/make_cells.py" "$runtime/platform/cells.lib"
