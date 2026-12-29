# Real Ubuntu toolchain runs

This evidence records fixed upstream adapter runs on Ubuntu 24.04.5 at `smu`.
The hard-blind contract uses three candidates per task with the same seed contract and hidden cross-policy results. The real backend runs here use frozen project configurations so that adapter execution can be checked before connecting candidate search.

| Project | Real result | Wall/RSS evidence | Gate, timing, physical PPA |
| --- | --- | --- | --- |
| OpenTitan `alert_handler` | Verilator 5.048 FuseSoC lint passed with two width warnings. C++ reset smoke passed with `intr=0000 esc_tx=85`. | 3.952 s lint, 215 modules, 12 MB smoke RSS | No gate or STA. DVSIM could not load Verilator and VCS is absent. |
| Chipyard `SmallBoomV3Config` | Chisel generated the SmallBoom RTL. Verilator 5.020 lint passed, `--cc` generated the model, and the complete simulator linked successfully after building the local RISCV simulator libraries. Dhrystone passed. BlackParrot vmlinux did not boot. | 13.82 s and 572012 KB lint. 17.05 s and 877824 KB model generation. Full build 144.26 s and 875960 KB. Dhrystone 46.58 s and 24576 KB. Linux attempt hit TLMonitor PutPartial, then timed out after 60 s with no OpenSBI marker. | No Linux boot pass. No technology-library gate, STA or physical PPA result. |
| BlackParrot `e_bp_multicore_2_cfg` | 2-core Verilator build and tethered smoke passed. Buildroot/OpenSBI Linux payload was built. | 37.74 s and 1061944 KB build. 1.82 s and 18432 KB smoke. Linux attempt 47.48 s and 116736 KB. | Linux boot stopped at `[BSG-FAIL]: Core 1 stalled for 100000 cycles`. No gate or physical PPA. |

## Interpretation

All three adapters reached real RTL-level execution on the same Ubuntu host. BlackParrot reached the OpenSBI entry path in the one-core control run, while the requested 2-core Linux boot remains unfinished. Chipyard reached Chisel elaboration, Verilator lint, model generation and a complete simulator link after building the local RISCV simulator libraries. OpenTitan reached the requested Verilator lint and reset smoke, while the DVSIM plugin and synthesis path are unavailable.

The current data supports backend validity and resource accounting. It does not support a gate, timing or physical PPA ranking. The report therefore leaves those fields null instead of turning simulator compile time into a physical PPA claim.

## Chipyard Linux compatibility

The control workload `dhrystone.riscv` completed with exit 0. A real BlackParrot Buildroot `vmlinux` payload reached the SmallBoom simulator, then triggered a `TLMonitor_61` PutPartial assertion at cycle 416045000. Rebuilding with `--noassert` and setting `ASSERT_VERBOSE_COND=0` and `STOP_COND=0` allowed the payload to run for the fixed 60 second budget, with no OpenSBI or Linux marker. The payload is recorded as `linux_boot_pass=false` because the memory protocol and monitor parameters are incompatible.
