#!/bin/sh
set -eu
# Start inside the lab directory. The platform files are checked before any measurement.
runtime=${MERIDIAN_RUNTIME:-"$PWD/.runtime"}
export PDK=${PDK:-"$runtime/platform"}
export PYTHONPATH="$PWD:$runtime/eda:$runtime/py${PYTHONPATH:+:$PYTHONPATH}"
export PATH="$runtime/eda/bin:$PATH"
export PYTHONDONTWRITEBYTECODE=1
