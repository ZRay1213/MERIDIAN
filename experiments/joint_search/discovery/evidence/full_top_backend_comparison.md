# Full-top backend comparison

The common contract is Sky130A with `sky130_fd_sc_hd`, a 2 ns clock, 0.2 ns input delay, 1.8 ns output delay, 40 percent core utilization, and 0.55 placement target density. A project is promoted only after gate netlist, post-route STA, final P&R artifacts, and power metrics are all present.

| Target | RTL / workload state | Gate | STA | P&R | PPA | Current blocker |
| --- | --- | --- | --- | --- | --- | --- |
| Chipyard `ChipTop` | FIRRTL regenerated with `disallowPackedArrays,disallowLocalVariables`; Atomics compatibility equivalence passed for 20,000 random vectors | pending | pending | pending | pending | The audited OpenLane run reached Yosys optimization, then the Ubuntu host required keyboard-interactive MFA before final artifacts could be checked |
| BlackParrot `bp_top` 2-core | Verilator build and tethered smoke passed; Linux reached firmware/test payload, then Core 1 watchdog fired | pending | pending | pending | pending | `bp_be_nonsynth_watchdog.sv` ignored its existing `director.is_wait` signal. The patch is prepared, but patched Linux and backend reruns need the Ubuntu session |

The completed physical numbers in `chipyard_smallboom_alu_slice_openlane.json` and `blackparrot_cce_alu_slice_openlane.json` are derived 8-bit slices. They remain useful calibration points and are excluded from this full-top table.
