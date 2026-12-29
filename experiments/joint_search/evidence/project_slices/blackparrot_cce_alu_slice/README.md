# BlackParrot CCE ALU physical slice

This slice is derived from `bp_me/src/v/cce/bp_cce_alu.sv` at BlackParrot commit `761eb4c99965dbc8d7d7e09892cc09e026561039`.

The upstream module imports `bp_me_pkg` for its ALU enum and depends on the full BlackParrot package tree. The standalone source makes that enum explicit while retaining the upstream ALU operation cases. The default width is fixed to 8 bits for a tractable representative physical slice. This is a compiler-repaired slice, not the complete BlackParrot core or 2-core top level.

The physical contract uses Sky130A with `sky130_fd_sc_hd`, a 2.0 ns clock, 0.2 ns input delay, and 1.8 ns output delay. The unused clock/reset ports are retained so the same contract can be applied across slices.

The 8-bit width is an explicit slice decision for tractable shared physical experiments. It is not a claim about the full 64-bit BlackParrot CCE ALU PPA.
