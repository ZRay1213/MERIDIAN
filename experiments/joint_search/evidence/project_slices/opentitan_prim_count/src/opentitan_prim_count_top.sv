module opentitan_prim_count_top (
  input  logic       clk_i,
  input  logic       rst_ni,
  input  logic       clr_i,
  input  logic       set_i,
  input  logic [7:0] set_cnt_i,
  input  logic       incr_en_i,
  input  logic       decr_en_i,
  input  logic [7:0] step_i,
  input  logic       commit_i,
  output logic [7:0] cnt_o,
  output logic [7:0] cnt_after_commit_o,
  output logic       err_o
);
  prim_count #(
    .Width(8),
    .EnableAlertTriggerSVA(1'b0)
  ) u_prim_count (
    .clk_i,
    .rst_ni,
    .clr_i,
    .set_i,
    .set_cnt_i,
    .incr_en_i,
    .decr_en_i,
    .step_i,
    .commit_i,
    .cnt_o,
    .cnt_after_commit_o,
    .err_o
  );
endmodule
