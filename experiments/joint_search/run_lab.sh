#!/bin/sh
set -eu
cd "$(dirname "$0")"
. ./env.sh
root=${1:-runs/study}
jobs=${JOBS:-4}
export JOBS="$jobs"
python3 freeze_inputs.py
python3 start_refs.py "$root"
python3 joint.py audit "$root" --jobs "$jobs"
python3 joint.py lab "$root" --jobs "$jobs"
python3 controls.py "$root" frozen
python3 controls.py "$root" cross
python3 collect.py "$root" "$root/evidence"
python3 report.py "$root/evidence"
