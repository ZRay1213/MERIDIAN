// Synthesis-compatible spelling of the OpenTitan prim_count package.
// It preserves the 4-bit action values while avoiding the enum typedef that
// the OpenLane 1.1.1 Yosys frontend cannot parse in this standalone fixture.
package prim_count_pkg;
  typedef logic [3:0] action_mask_t;
  localparam action_mask_t Clr  = 4'h1;
  localparam action_mask_t Set  = 4'h2;
  localparam action_mask_t Incr = 4'h4;
  localparam action_mask_t Decr = 4'h8;
endpackage : prim_count_pkg
