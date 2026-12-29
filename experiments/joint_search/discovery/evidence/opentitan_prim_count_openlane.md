# OpenTitan prim_count real Sky130 slice

This evidence is a real OpenLane 1.1.1 run on the OpenTitan `prim_count` hardened counter. The run used Yosys 0.38, OpenROAD, OpenSTA 2.5.0, the Volare Sky130A PDK `bdc9412b3e468c102d01b7cf6337be06ec6c9a`, and `sky130_fd_sc_hd`.

The shared backend contract was a 2.0 ns clock with 0.2 ns input delay and 1.8 ns output delay. Synthesis, lint, STA, floorplanning, placement, CTS, global and detailed routing, SPEF extraction, multi-corner STA, GDS streaming, Magic DRC, KLayout DRC and antenna checks completed. The flow returned success in 44.29 seconds.

The physical result has 319 synthesized cells, 0.0106194465 mm² die area, 40.9403% final utilization, 8,306 wire-length units and 2,524 vias. Routing, Magic DRC, KLayout DRC and antenna violations are all zero. Typical-corner power is 0.00114 µW internal, 0.000676 µW switching and 4.43e-08 µW leakage.

The 2 ns setup contract fails. WNS is -3.22 ns, TNS is -46.31 ns, critical path is 2.36 ns, and hold timing passes. `ppa_win` is false because no same-flow baseline was run and the timing budget is missed.

OpenTitan's original `prim_count.sv` uses a module import and packed two-dimensional arrays that the OpenLane Yosys 0.38 frontend rejected in this standalone fixture. The fixture keeps the original RTL and records a synthesis-compatible copy that preserves the counter datapath and interface. This is marked `compiler_repaired: true` and should not be read as a claim that the complete OpenTitan top level has passed physical signoff.
