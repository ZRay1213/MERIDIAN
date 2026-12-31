# Ibex bank1 · Lean route selection

Opt-in experiment for the direct-A Abin reference on MERIDIAN 13ab4e7. No changes to the default v5 route. Work on a matching checkout. A modified RTL generator requires new synthesis, CEC and physical checkpoints. The pipeline rejects changed evidence in the checks described below.

## Pipeline, buffer placement and final-route repair

The opt-in pipeline can overlap independent work on this fixed direct-A Ibex
checkpoint. First generate one reference with front.py, or supply the trusted
reference folder from the distribution. A clean checkout needs the physical
dependencies below. The Git patch alone does not contain a v5 database.

    D=benchmarks/lean_route45
    python "$D/build.py" "$V5" "$BUILD"
    python "$D/seed.py" --parent "$APR/ibex/bank1/leaneco" --solver "$V5" --router "$BUILD/router" --out "$BUILD/seed"
    python "$D/front.py" "$REF" --batched
    python "$D/run.py" --work "$APR" --solver "$V5" --tag trial4 --pipeline-ref "$REF" --pair-router "$BUILD/router" --seed "$BUILD/seed" --seed-sha "$SEED_SHA" --local-repair --move-buffers 4 --candidate-only
    python "$D/multi_bench.py" --work "$APR" --solver "$V5" --tag sweep --pipeline-ref "$REF" --pair-router "$BUILD/router" --seed "$BUILD/seed" --seed-sha "$SEED_SHA" --move-buffers 4 --pairs 3

Record the digest printed by seed.py for your own build. Windows users should use
router.exe. Use fresh per-job tags. The control branch of multi_bench.py uses
the original v5 routing with the same sizing correction and buffer moves.
The script checks routing inputs, edits, logic, geometry prefix and the fresh
front results before computing a ratio. The final routes can differ.

**Probe batch and join.** --batched reissues the 59 training words obtained in
the original experiment to the live oracle, fits a model with Z3 and asks for a
counterexample against a three-state alternative over the original bounded horizon.
If the one-state result cannot be used, the normal adaptive discovery runs.
The full history suite is still checked. --pipeline-ref implies --batched, runs
simulation and mapping concurrently and speculatively starts the ECO against
the reference. Fresh RTL, gate mapping, gold, memory, history, cycles and
commit evidence must agree at join.json before the physical checks. The
reference proves no new source. --reuse-mapping skips ABC for identical
converted logic and library only. --front skips regeneration entirely.
An interrupted or failed run can leave intermediates. Only run-timing.json
after success and a qualifying physical record can authorize release.

**Placement.** --move-buffers takes a requested count between 1 and 15 in
addition to the original sizing fix. Feasibility depends on free sites.
Only same-row moves by one or two sites with positive pin HPWL benefit are
considered. The greedy selector excludes overlapping cells, shared nets,
clocks, top ports and nets of resized gates. The emitted coordinates are checked.
For a list of gains g, budget k and price p, the sum of any k selected gains is
bounded by k*p + sum(max(0,g-p)). A tight result emits placement.txt. Lean
proves this bound for an abstract offer list and checks the concrete integer
witness. Python checks its correspondence and move feasibility. A non-tight
selection records placement_proved=false. No optimality over other placements,
actual routed wirelength or timing is implied.

**Routing.** --local-repair requires a seed created by the matching new binary.
It stamps unchanged final parent paths before rerouting moved terminals.
Conflicting nets can re-enter global repair. Only touched nets participate
in cleanup. A full grid scan, original graph verification, Lean and DEF
connectivity checks still run. Without this flag the original first-pass
replay remains available. The fast and cleaned alternatives are distinct
route versions for the same placement. An optimal binary choice can alter
the final geometry, so both modes remain subject to physical checks.

**Qualification.** Remove --candidate-only for a fresh OpenROAD and KLayout
audit. Add --vm-dir when using the existing guest. --triage optionally streams
the unfilled DEF and applies MERIDIAN's incremental KLayout screen against
leaneco before audit. Its escalate verdict only means the job may continue.
A successful fresh job can be archived with

    python "$D/export.py" "$APR/ibex/bank1/trial4" "$BUNDLE"

Choose a new tag with the same candidate options and pass --qualified-bundle
and --bundle-sha for exact reuse. Add --fresh-on-miss to run a new audit when a
different DEF is detected against an otherwise trusted matching configuration.
Incorrect digests and incompatible audit inputs are fatal. A fresh result is
in audit/result with qualification.json. Reused output is in release with
release.json. Use --fallback-approved only to request the previous validated
same-prefix result, which leaves the new candidate unqualified.
Neither physical checking path covers manufacturing or additional PVT corners.

**Portable checks.** From the integration archive, use Python 3.11 and Lean
4.8.0 to run the following on each evidence folder, with no v5 requirement.

    python benchmarks/lean_route45/replay.py evidence/mixed4
    python benchmarks/lean_route45/replay.py evidence/local4
    python benchmarks/lean_route45/replay.py evidence/local12

For a qualified case, append --bundle /path/to/the.zip --bundle-sha TRUSTED_SHA256
to replay.py to check all released files and link the chosen route bytes to
the routed DEF, CEC, filled DEF, SPEF, GDS, STA, DRC and LVS records. The
bundle digest is the trust anchor. Offline replay checks a previous run and
does not execute the physical tools.

Run test_cut.py and test_multi.py from the applied MERIDIAN checkout.

## Dependencies

Python 3.11+, Z3 executable, Node, sv2v, @veriflow/iverilog-wasm, @yowasp/yosys, Lean 4.8.0, a C++17 compiler, the v5 checkout and the existing Ibex bank1 leaneco work directory with data, provenance.json, gold.v, driver feedback, tools and supporting files. A Git checkout alone does not reconstruct this v5 working database. Full physical checks require restored Nangate45 inputs, KLayout 0.30.14 and OpenROAD e1af4a192d or the existing vmcheckpoint guest. MERIDIAN_NODE, SV2V, IVERILOG_JS, YOSYS_JS, LEAN and CXX override executable or JS entry paths. Use absolute paths for overrides. Put the v5 runtime libraries and Z3 on PATH. Run only trusted tools and working files.

Use a private copy of the retained APR directory. The default ECO routine writes its pre-screen reports in the base directory. Do not run concurrent jobs against the same copy. Run the following from the repository root, replacing paths and using router.exe on Windows. Use a fresh tag for each run.

    python benchmarks/lean_route45/test_cut.py
    python benchmarks/lean_route45/build.py /path/to/solver/v5 /path/to/build
    python benchmarks/lean_route45/run.py --work /path/to/apr45 --solver /path/to/solver/v5 --tag baseline
    python benchmarks/lean_route45/run.py --work /path/to/apr45 --solver /path/to/solver/v5 --tag cold --pair-router /path/to/build/router
    python benchmarks/lean_route45/run.py --work /path/to/apr45 --solver /path/to/solver/v5 --tag replay --pair-router /path/to/build/router --reuse-pair /path/to/apr45/ibex/bank1/cold --pair-sha TRUSTED_MANIFEST_SHA256

Append --vm-dir /path/to/journal/native to use the Windows guest. Use --candidate-only to end after the candidate, screening and identity checks. This mode does not qualify a layout. To time the ECO separately, pass --front /path/to/apr45/ibex/bank1/cold-front. To run just the frontend use front.py NEW_DIRECTORY. To run just the ECO, use the existing agentic_local45.py ibex --work ... --solver ... --base leaneco --tag NEW --guard 0 --feedback --lean-front ... --pair-router ... entry. The trusted digest comes from the cold run's lean-route.json selection.manifest. An identical candidate cache skips v5 path generation and graph extraction, then reruns the solver, both certificate checks, assembly, connectivity and the screen.

## Scope

The experiment rediscovers model A, tests held-out oracle responses, regenerates Ibex RTL, runs simulation with multiply and commit monitors, synthesizes and compares the mapping hash. The existing equivalence results link that mapping to gold.v and the routed gate netlist. Starting at the retained leaneco placement, the existing ECO changes one buffer and emits fresh routing inputs. A separate v5 build emits the fast snapshot at zero internal conflicts and the full version after cleanup during a single run.

Each changed net has a Boolean choice. True selects the polished route. A mixed-version intersection from polished i to fast j implies x_i ≤ x_j. geometry.py uses conservative layer-specific spacing boxes, fixed to this Nangate45 v5 case. This may forbid valid alternatives and does not encode all physical rules. Charging 1000 DBU per via is a modeling choice. Ties prefer the full solution if globally optimal. A changed DEF always requires independent validation.

Route.lean imports the archived Audit.lean and proves the reduction for any finite graph. The composition theorem explicitly assumes observable behavior preservation. Check.lean runs the A trace against all 4418 concrete oracle histories and checks the integer max-flow/min-cut witness. This is an executable check, not kernel verification of the extractor, concrete geometry or physical simulation premise. The Python verifier checks the witness against the model. The physical chain checks SHA-256, CEC scope, DEF endpoints, post-fill RCX, STA, DRC and LVS. The PDK and corner are research settings only. run-timing.json is emitted only after all requested steps succeed. A failed layout remains diagnostic data.


## Incremental v5 and release modes

Build once as above. Keep the projector executable beside the router. Record a trusted parent once per build. For example, on Linux, with APR, V5 and BUILD set to absolute paths, from the repository root run

    D=benchmarks/lean_route45
    python "$D/seed.py" --parent "$APR/ibex/bank1/leaneco" --solver "$V5" --router "$BUILD/router" --out "$BUILD/seed"

Save the printed seed digest in a trusted location. For this build it is specific to the binary and the original placement. Do not take expected hashes from untrusted inputs. For one end-to-end run with fresh discovery, simulation, synthesis and archived physical qualification use

    python "$D/run.py" --work "$APR" --solver "$V5" --tag delta1 --pair-router "$BUILD/router" --seed "$BUILD/seed" --seed-sha "$SEED_SHA" --qualified-bundle "$BUNDLE" --bundle-sha "$BUNDLE_SHA"

BUNDLE is Ibex-Nangate45-qualified-v2.zip. Its SHA-256 is 33bb624982d4c358823c3c3cff1e195ee5a935b770ab27b5b1498b80d28b1f3e. This is a trusted local archive from the earlier run. The hash binds the evidence to those exact bytes. It does not establish an independent chain of custody or validate a different signoff deck. Replacing run.py with bench.py and adding --pairs 3 times six alternating ECO jobs against a single freshly regenerated front. The driver compares hashes of the gate netlist, layout, edit list, final v5 screen and qualification source. It reports the median wall times separately from one-time costs. Avoid other jobs during measurement.

* Optional --reuse-mapping still regenerates the learned interface, RTL, converted Verilog, simulation and commit trace. The archived ABC gate graph must match the mapped digest and the RTL, converted Verilog and library must match the closure checkpoint. No new synthesis runs in this mode.
* With --front, the caller supplies trusted precomputed frontend evidence. Changes to the working source tree are not tested by this mode. Use fresh discovery to detect changes.
* The seed accepts at most 32 moved non-clock standard cell terminals on the same grid. Other topology, clock, obstacle, driver metadata or provenance changes are rejected. Without a compatible seed omit --seed and --seed-sha to reroute from scratch. --reuse-pair is for exactly identical ECO inputs. The two reuse modes are mutually exclusive.
* For zero guard with actual feedback, the estimated parent load terms vanish. The direct feedback path requires full coverage of the measured violations. The final approximate v5 screen is always run. Its over-limit estimates are diagnostic. Qualification uses independently extracted timing and electrical checks.
* The initial routing pass invalidates nets near either pin position (20 µm). Negotiated repair runs globally. Cleanup invalidates changed geometry and recorded search buckets. These are heuristics. The grid check scans all routed nets. A failed incremental router call retries without the seed. Bad digests or incompatible inputs stop the job.
* The native projection is checked against the original Python projection on Ibex. Compacting SCCs preserves all feasible assignments. The lifted flow is checked on the entire original graph. Lean checks all unary costs and nonzero flow support. Python checks the full edge set, including feasibility and support membership. Compilation of the general theorems overlaps routing. The proof does not establish the correctness of C++ or silicon.
* --qualified-bundle verifies netlist, routed and filled DEF, process and timing inputs, switching, SPEF, GDS, CDL and reports. Only a matching DEF can inherit the qualification. With --fallback-approved, a different DEF can select the earlier approved route only for the same prefix, netlist and remaining inputs. The candidate stays unqualified. Read release/release.json and use only release/routed.def and release/final.gds in this mode. When omitting the bundle, the standard physical path runs OpenROAD and KLayout unless --candidate-only is set.

## Portable replay

With the evidence folder from the distribution, run python benchmarks/lean_route45/replay.py /path/to/evidence. This needs Python and Lean only. It checks the graph, serialized solution, witness and history records. It does not rerun v5 or physical verification.
