// BlackParrot-derived physical-flow slice.
// Source lineage: black-parrot/bp_me/src/v/cce/bp_cce_alu.sv
// Upstream commit: 761eb4c99965dbc8d7d7e09892cc09e026561039
// The package enum is made explicit for standalone synthesis. Datapath cases
// and the width-parameterized ALU behavior are preserved from the source.
module blackparrot_cce_alu_slice #(
  // Width 8 keeps this standalone ALU slice small enough for a complete
  // Sky130 calibration run. The upstream module remains width-parameterized.
  parameter integer WIDTH = 8
) (
  input  logic                 clk,
  input  logic                 rst_n,
  input  logic [WIDTH-1:0]     opd_a_i,
  input  logic [WIDTH-1:0]     opd_b_i,
  input  logic [3:0]           alu_op_i,
  output logic [WIDTH-1:0]     res_o
);

  localparam logic [3:0] E_ALU_ADD  = 4'd0;
  localparam logic [3:0] E_ALU_SUB  = 4'd1;
  localparam logic [3:0] E_ALU_LSH  = 4'd2;
  localparam logic [3:0] E_ALU_RSH  = 4'd3;
  localparam logic [3:0] E_ALU_AND  = 4'd4;
  localparam logic [3:0] E_ALU_OR   = 4'd5;
  localparam logic [3:0] E_ALU_XOR  = 4'd6;
  localparam logic [3:0] E_ALU_NEG  = 4'd7;
  localparam logic [3:0] E_ALU_NOT  = 4'd8;
  localparam logic [3:0] E_ALU_NAND = 4'd9;
  localparam logic [3:0] E_ALU_NOR  = 4'd10;

  // The upstream CCE ALU is combinational. clk/rst_n are retained at the
  // slice boundary so the physical contract can use the same clock/reset
  // interface as the other project slices.
  logic unused;
  assign unused = clk ^ rst_n;

  always_comb begin : alu
    unique case (alu_op_i)
      E_ALU_ADD:  res_o = opd_a_i + opd_b_i;
      E_ALU_SUB:  res_o = opd_a_i - opd_b_i;
      E_ALU_LSH:  res_o = opd_a_i << opd_b_i;
      E_ALU_RSH:  res_o = opd_a_i >> opd_b_i;
      E_ALU_AND:  res_o = opd_a_i & opd_b_i;
      E_ALU_OR:   res_o = opd_a_i | opd_b_i;
      E_ALU_XOR:  res_o = opd_a_i ^ opd_b_i;
      E_ALU_NEG:  res_o = ~opd_a_i;
      E_ALU_NOT:  res_o = !opd_a_i;
      E_ALU_NAND: res_o = !(opd_a_i & opd_b_i);
      E_ALU_NOR:  res_o = !(opd_a_i | opd_b_i);
      default:    res_o = '0;
    endcase
  end
endmodule
