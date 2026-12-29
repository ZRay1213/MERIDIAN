# BlackParrot CCE ALU physical slice

This is the first BlackParrot-derived slice with a real Sky130 OpenLane physical run in MERIDIAN. The source lineage is `bp_me/src/v/cce/bp_cce_alu.sv` at commit `761eb4c99965dbc8d7d7e09892cc09e026561039`.

The upstream module imports a package enum from the full BlackParrot tree. The standalone wrapper makes that enum explicit and retains the ALU operation cases. The complete physical run uses `WIDTH=8` and `QUIT_ON_TIMING_VIOLATIONS=false`, so setup failure is retained as a measured result. A `WIDTH=64` probe reached detailed routing but was terminated with hundreds of routing violations. The width reduction is recorded as a compiler and calibration repair. This artifact is a slice and does not represent the full BlackParrot core or 2-core top level.

The shared physical contract is Sky130A with `sky130_fd_sc_hd`, a 2.0 ns clock, 0.2 ns input delay, and 1.8 ns output delay. OpenLane produced 194 synthesized cells, 694 total placed/routed cells including physical cells, 4,354.176 um² core area, 5,207 wire-length units, and 1,694 vias. Detailed routing had zero violations. Magic and KLayout DRC both reported zero violations, and antenna pin/net violations were zero.

Post-route multi-corner STA completed with WNS `-2.24 ns`, TNS `-16.91 ns`, setup failing and hold passing. The flow returned failure because the 2 ns timing contract was not met. Typical power extracted by OpenLane was 0.000124 uW internal, 0.000163 uW switching, and 1.2e-09 uW leakage. These are physical measurements. `ppa_win` remains false because no same-flow BlackParrot slice baseline was run.
