# Chipyard SmallBoom ALU slice

This is a standalone synthesis slice derived from the generated
`ALUUnit.sv` collateral of Chipyard `SmallBoomV3Config`.

- Chipyard repository commit `a7946ede9bd625204435715dc40c750e2f8a251f`
- Generated source path `sims/verilator/generated-src/chipyard.harness.TestHarness.SmallBoomV3Config/gen-collateral/ALUUnit.sv`
- Interface is reduced to `clock`, `reset`, `valid`, `op`, 8-bit `a`, 8-bit `b`, `result_valid` and 8-bit `result`
- `op` covers add, subtract, bitwise operations, signed compare and shifts
- This is a standalone slice, not the full BOOM execution unit or Chipyard top
- `compiler_repaired=true` records that the generated unit was adapted to a closed standalone interface and an 8-bit representative datapath
- The common constraint is a 2 ns clock, 0.2 ns input delay and 1.8 ns output delay

The OpenLane configuration is intentionally shared with the other project
slices. Gate count, STA, placement, routing, DRC and PPA metrics belong to
this slice only.

The 8-bit width is an explicit slice decision for tractable shared physical experiments. It is not a claim about the full 64-bit SmallBoom ALU PPA.
