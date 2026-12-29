module chipyard_smallboom_alu_slice_tb;
  reg clock = 0;
  reg reset = 1;
  reg valid = 0;
  reg [3:0] op = 0;
  reg [7:0] a = 0;
  reg [7:0] b = 0;
  wire result_valid;
  wire [7:0] result;

  always #1 clock = ~clock;

  chipyard_smallboom_alu_slice dut (
    .clock(clock), .reset(reset), .valid(valid), .op(op), .a(a), .b(b),
    .result_valid(result_valid), .result(result)
  );

  initial begin
    #2 reset = 0;
    #1 valid = 1; op = 0; a = 64'd7; b = 64'd5;
    #2;
    if (!result_valid || result !== 8'd12) $fatal(1, "add failed");
    op = 1; a = 64'd7; b = 64'd5;
    #2;
    if (!result_valid || result !== 8'd2) $fatal(1, "sub failed");
    op = 4; a = 64'hf0; b = 64'h0f;
    #2;
    if (!result_valid || result !== 8'hff) $fatal(1, "xor failed");
    $display("chipyard_smallboom_alu_slice PASS result=%h", result);
    $finish;
  end
endmodule
