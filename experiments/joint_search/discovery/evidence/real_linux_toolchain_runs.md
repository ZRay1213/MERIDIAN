# Real Ubuntu toolchain runs

This evidence records fixed upstream adapter runs on Ubuntu 24.04.5 at `smu`. The hard-blind contract uses three candidates per task with the same seed contract and hidden cross-policy results. The three project adapters use the same context-to-constraint schema. A small MERIDIAN kernel has also been taken through a real Sky130 synthesis, STA and P&R flow to calibrate the shared backend.

| Project | Real result | Wall/RSS evidence | Project-level gate, timing and physical PPA |
| --- | --- | --- | --- |
| OpenTitan `alert_handler` | Verilator 5.048 FuseSoC lint passed with two width warnings. C++ reset smoke passed with `intr=0000 esc_tx=85`. | 3.952 s lint, 215 modules, 12 MB smoke RSS | Unavailable. DVSIM has no Verilator plugin, VCS is absent, and Yosys 0.33 stops on an upstream SystemVerilog package/type construct. |
| Chipyard `SmallBoomV3Config` | Chisel generated the SmallBoom RTL. Verilator 5.020 lint passed, `--cc` generated the model, and the complete simulator linked successfully after building the local RISCV simulator libraries. Dhrystone passed. The BlackParrot vmlinux workload did not boot. | 13.82 s and 572012 KB lint. 17.05 s and 877824 KB model generation. Full build 144.26 s and 875960 KB. Dhrystone 46.58 s and 24576 KB. Linux attempt hit TLMonitor PutPartial, then timed out after 60 s with no OpenSBI marker. | Unavailable. OpenLane reached Verilator lint for the full generated RTL, then Yosys rejected the packed-array cast in `Atomics.sv`. |
| BlackParrot `e_bp_multicore_2_cfg` | 2-core Verilator build and tethered smoke passed. Buildroot/OpenSBI Linux payload was built. | 37.74 s and 1061944 KB build. 1.82 s and 18432 KB smoke. Linux attempt 47.48 s and 116736 KB. | Unavailable. The 2-core Linux run stopped at `[BSG-FAIL]: Core 1 stalled for 100000 cycles`. |

## Shared physical backend contract

The contract is emitted by `experiments/joint_search/discovery/context_constraints.py`, checked by `artifacts/Meridian-Context-Constraints.lean`, and mapped to all three adapters in `experiments/joint_search/discovery/evidence/unified_backend_constraints.json`. The calibration flow uses Sky130A and `sky130_fd_sc_hd`. The common timing target is a 2.0 ns clock with a 1.8 ns output-delay budget. The P&R settings use 40 percent core utilization, 0.55 placement target density and CTS enabled. The exact calibration SDC is retained at `experiments/joint_search/evidence/openlane_fixture_sdc/constraints.sdc`.

The calibration slice completed Yosys synthesis, post-route multi-corner STA, floorplanning, placement, CTS, global and detailed routing, SPEF extraction, GDS streaming, Magic DRC, KLayout DRC and antenna checks. An OpenTitan `prim_count` slice completed the same stages with a documented Yosys compatibility copy. It measured 432 synthesized cells, 0.0144169065 mm² die area, 37.7076 percent final utilization, 8,814 wire-length units, 3,132 vias and typical-corner power of 0.00168 µW internal, 0.0011 µW switching and 2.95e-09 µW leakage. WNS was -2.07 ns, TNS -19.08 ns and critical path 2.39 ns. The physical reports are real. The 2 ns setup contract failed, so `ppa_win` remains false.

## Interpretation

All three adapters reached real RTL-level execution on the same Ubuntu host. Chipyard reached Chisel elaboration, Verilator lint, model generation and a complete simulator link. OpenTitan reached the requested Verilator lint and reset smoke. BlackParrot reached a 2-core tethered smoke and built a Linux payload, while its Linux boot remains unfinished. The calibration run demonstrates that the shared gate, STA and P&R machinery can emit physical evidence. It does not turn the three project adapter runs into a common project-level PPA ranking while their full top-level flows are blocked.

## Chipyard Linux compatibility

The control workload `dhrystone.riscv` completed with exit 0. A real BlackParrot Buildroot `vmlinux` payload reached the SmallBoom simulator, then triggered a `TLMonitor_61` PutPartial assertion at cycle 416045000. Rebuilding with `--noassert` and setting `ASSERT_VERBOSE_COND=0` and `STOP_COND=0` allowed the payload to run for the fixed 60 second budget, with no OpenSBI or Linux marker. The payload is recorded as `linux_boot_pass=false` because the memory protocol and monitor parameters are incompatible.

## Reproducible physical slices

The full project rows remain blocked at their recorded integration points. To keep the physical loop executable, each adapter now has a standalone slice with the same Sky130A/OpenLane contract.

| Slice | Cells | Die area mm² | WNS ns | Typical power internal/switching/leakage µW | DRC/routing/antenna |
| --- | ---: | ---: | ---: | --- | --- |
| OpenTitan `prim_count` | 319 | 0.0106194465 | -3.22 | 0.00111 / 0.000665 / 4.42e-08 | 0 / 0 / 0 |
| Chipyard SmallBoom ALU, 8-bit | 245 | 0.008556219425 | -0.76 | 0.000681 / 0.000314 / 1.69e-09 | 0 / 0 / 0 |
| BlackParrot CCE ALU, 8-bit | 194 | 0.00688353 | -2.24 | 0.000124 / 0.000163 / 1.20e-09 | 0 / 0 / 0 |

Every slice completed synthesis, post-route STA, P&R, SPEF, GDS and physical checks under the same 2 ns clock contract. All three miss setup timing, so `ppa_win` remains false. The 8-bit widths are explicit representative-slice decisions. They support backend debugging and mathematical decomposition experiments and do not represent full top-level PPA.
