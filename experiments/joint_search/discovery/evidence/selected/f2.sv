module stencil(input wire clk,rst,in_valid,input wire signed [7:0] pixel,
               output reg out_valid,output reg signed [31:0] result);
  reg [5:0] pos;
  wire signed [15:0] x0 = pixel;
  reg signed [7:0] d1;
  reg signed [7:0] d2;
  wire signed [15:0] x2 = d2;
  reg signed [7:0] d3;
  wire signed [15:0] x3 = d3;
  reg signed [7:0] d4;
  wire signed [15:0] x4 = d4;
  reg signed [7:0] d5;
  reg signed [7:0] d6;
  reg signed [7:0] d7;
  wire signed [15:0] x7 = d7;
  reg signed [7:0] d8;
  wire signed [15:0] x8 = d8;
  reg signed [7:0] d9;
  wire signed [15:0] x9 = d9;
  reg signed [7:0] d10;
  wire signed [15:0] x10 = d10;
  (* keep *) wire signed [10:0] z0;
  assign z0 = (((x0 + -x2) + (x3 + -x4)) + ((x7 + -x8) + (-x9 + x10)));
  wire signed [15:0] v0 = z0;
  wire signed [14:0] y = ((-(v0 <<< 0) + -(v0 <<< 2)) + (v0 <<< 4));
  always @(posedge clk) begin
    if (rst) begin pos <= 0; out_valid <= 0; end
    else begin
      out_valid <= in_valid && (pos >= 6'd10);
      if (in_valid) begin
        if (pos == 6'd34) pos <= 0; else pos <= pos + 1'b1;
        d1 <= pixel;
        d2 <= d1;
        d3 <= d2;
        d4 <= d3;
        d5 <= d4;
        d6 <= d5;
        d7 <= d6;
        d8 <= d7;
        d9 <= d8;
        d10 <= d9;
        result <= y;
      end
    end
  end
endmodule
