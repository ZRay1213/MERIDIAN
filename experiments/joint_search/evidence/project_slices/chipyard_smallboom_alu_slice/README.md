# Chipyard SmallBoom ALU slice

This is a standalone synthesis slice derived from the generated `ALUUnit.sv` collateral of Chipyard `SmallBoomV3Config` at commit `a7946ede9bd625204435715dc40c750e2f8a251f`.

The adapter retains add, subtract, bitwise, signed compare and shift operations with an explicit 8-bit representative datapath. It is a standalone slice, not the full BOOM execution unit or Chipyard top. `compiler_repaired=true` records the closed standalone interface and width choice.

The common backend contract uses Sky130A, `sky130_fd_sc_hd`, a 2 ns clock, 0.2 ns input delay, 1.8 ns output delay, 40 percent core utilization and 0.55 placement density. That attempt reached detailed routing but stopped with 1,404 route violations. The blocker log is `26-detailed.log`.

A separate lower-density retry is archived under `relaxed/` with `config_relaxed.json`. It uses 20 percent core utilization and 0.35 placement density while keeping the same clock and I/O delays. The retry completed synthesis, STA, floorplanning, placement, CTS, global and detailed routing, SPEF extraction, GDS streaming, Magic DRC, KLayout DRC and antenna checks.

The successful retry measured 245 synthesized cells, 0.015406848 mm² die area, 21.6524 percent final utilization, 7,689 wire-length units and 2,069 vias. WNS was -0.76 ns, TNS -5.17 ns and the critical path 0.41 ns under the 2 ns clock contract. Typical power was 0.000694 µW internal, 0.00034 µW switching and 2.15e-09 µW leakage. Routing, Magic DRC, KLayout DRC and antenna violations were zero. Setup timing failed, so `ppa_win` remains false.
