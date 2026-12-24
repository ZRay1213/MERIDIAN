#!/bin/sh
# Resolve inputs relative to the caller, keep tool configuration relative to this directory.
set -eu
base=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
export MERIDIAN_RUNTIME=${MERIDIAN_RUNTIME:-"$base/.runtime"}
. "$base/env.sh"
exec python3 -B "$base/joint.py" run "$@"
