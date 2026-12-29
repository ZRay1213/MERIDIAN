// Chipyard SmallBoomV3Config ALU semantic slice.
//
// The source operation set is taken from the generated SmallBoom collateral
// module ALUUnit.sv at Chipyard commit a7946ede9bd625204435715dc40c750e2f8a251f.
// This adapter exposes the arithmetic datapath through a small standalone
// interface so it can be synthesized independently. It is not the full BOOM
// execution unit or the full Chipyard top.
module chipyard_smallboom_alu_slice (
  input  wire        clock,
  input  wire        reset,
  input  wire        valid,
  input  wire [3:0]  op,
  input  wire [63:0] a,
  input  wire [63:0] b,
  output reg         result_valid,
  output reg  [63:0] result
);
  reg [63:0] next_result;

  always @(*) begin
    case (op)
      4'd0: next_result = a + b;
      4'd1: next_result = a - b;
      4'd2: next_result = a & b;
      4'd3: next_result = a | b;
      4'd4: next_result = a ^ b;
      4'd5: next_result = ($signed(a) < $signed(b)) ? 64'd1 : 64'd0;
      4'd6: next_result = a << b[5:0];
      4'd7: next_result = a >> b[5:0];
      4'd8: next_result = $signed(a) >>> b[5:0];
      default: next_result = 64'd0;
    endcase
  end

  always @(posedge clock) begin
    if (reset) begin
      result_valid <= 1'b0;
      result <= 64'd0;
    end else begin
      result_valid <= valid;
      if (valid)
        result <= next_result;
    end
  end
endmodule
