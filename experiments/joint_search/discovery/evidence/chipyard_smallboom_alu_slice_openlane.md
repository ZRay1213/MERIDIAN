# Chipyard SmallBoom ALU real Sky130 slice

This is a real OpenLane 1.1.1 Sky130A run over an 8-bit standalone slice derived from the generated SmallBoom `ALUUnit.sv` collateral at Chipyard commit `a7946ede9bd625204435715dc40c750e2f8a251f`. The standalone adapter retains add, subtract, bitwise, signed compare and shift operations.

The shared physical contract is a 2.0 ns clock, 0.2 ns input delay, 1.8 ns output delay, 40 percent core utilization, 0.55 placement density and `QUIT_ON_TIMING_VIOLATIONS=false`. That common floorplan attempt reached detailed routing but stopped with 1,404 route violations. Its blocker log is archived as `project_slices/chipyard_smallboom_alu_slice/26-detailed.log`.

The canonical archived retry uses 20 percent core utilization and 0.35 placement density. It measured 245 synthesized cells, 0.015406848 mm² die area, 21.6524 percent final utilization, 7,689 wire-length units and 2,069 vias. Routing, Magic DRC, KLayout DRC and antenna violations are zero. Typical-corner power is 0.000694 µW internal, 0.00034 µW switching and 2.15e-09 µW leakage. WNS is -0.76 ns, TNS is -5.17 ns and critical path is 0.41 ns under the 2 ns contract. Hold timing passes.

This retry is reported as physical evidence, but it is not a same-floorplan comparison with the common contract. It is a representative 8-bit slice, not a full Chipyard top-level PPA result. The width choice keeps the flow reproducible under the shared experiment budget. `timing_contract_pass` and `ppa_win` remain false.
