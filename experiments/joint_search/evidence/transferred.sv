// FIR baseline  L=34 K=7  b=[13, -25, 13, -25, 13, -25, -25]
module stencil(input wire clk,rst,in_valid,input wire signed [7:0] pixel,
               output reg out_valid,output reg signed [31:0] result);
  reg [5:0] pos;
  wire signed [15:0] x0=pixel;
  reg signed [7:0] d1;
  wire signed [15:0] x1=d1;
  reg signed [7:0] d2;
  wire signed [15:0] x2=d2;
  reg signed [7:0] d3;
  wire signed [15:0] x3=d3;
  reg signed [7:0] d4;
  wire signed [15:0] x4=d4;
  reg signed [7:0] d5;
  wire signed [15:0] x5=d5;
  reg signed [7:0] d6;
  wire signed [15:0] x6=d6;
  (* keep *) wire signed [15:0] u = ((x0 + x2) + x4);
  (* keep *) wire signed [15:0] v = ((x1 + x3) + (x5 + x6));
  (* keep *) wire signed [15:0] common = u + -(v <<< 1);
  wire signed [15:0] y = ((-(v <<< 0) + (u <<< 0)) + (-(common <<< 2) + (common <<< 4)));
  always @(posedge clk) begin
    if (rst) begin pos <= 0; out_valid <= 0; end
    else begin
      out_valid <= in_valid && (pos >= 6'd6);
      if (in_valid) begin
        if (pos == 6'd33) pos <= 0;
        else pos <= pos + 1'b1;
      end
    end
    if (in_valid) begin
      d1 <= pixel;
      d2 <= d1;
      d3 <= d2;
      d4 <= d3;
      d5 <= d4;
      d6 <= d5;
      result <= y;
    end
  end
endmodule
