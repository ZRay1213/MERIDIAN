# Chipyard SmallBoom ALU real Sky130 slice

This is a real OpenLane 1.1.1 Sky130A run over an 8-bit standalone slice derived from the generated SmallBoom `ALUUnit.sv` collateral at Chipyard commit `a7946ede9bd625204435715dc40c750e2f8a251f`. The standalone adapter retains add, subtract, bitwise, signed compare and shift operations.

The canonical run uses the common MERIDIAN physical contract with a 2.0 ns clock, 0.2 ns input delay, 1.8 ns output delay, 40 percent core utilization, 0.55 placement density and `QUIT_ON_TIMING_VIOLATIONS=false`. Synthesis, STA, floorplanning, placement, CTS, global and detailed routing, SPEF extraction, GDS streaming, Magic DRC, KLayout DRC and antenna checks completed. Setup failure is retained as a measured result.

The canonical run measured 245 synthesized cells, 0.008556219425 mm² die area, 40.0649 percent final utilization, 6,228 wire-length units and 2,064 vias. Routing, Magic DRC, KLayout DRC and antenna violations are zero. Typical-corner power is 0.000681 µW internal, 0.000314 µW switching and 1.69e-09 µW leakage. WNS is -0.76 ns, TNS is -5.17 ns and critical path is 0.41 ns under the 2 ns contract. Hold timing passes.

A separate 20 percent core utilization and 0.35 density run is retained under `relaxed/` as a floorplan sensitivity. It is not used for the common-constraint comparison. This is a representative 8-bit slice, not a full Chipyard top-level PPA result. `timing_contract_pass` and `ppa_win` remain false.
