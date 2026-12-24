module stencil(input wire clk,rst,in_valid,input wire signed [7:0] pixel,
               output reg out_valid,output reg signed [31:0] result);
  reg [5:0] pos;
  wire signed [14:0] x0 = pixel;
  reg signed [7:0] d1;
  wire signed [14:0] x1 = d1;
  reg signed [7:0] d2;
  reg signed [7:0] d3;
  wire signed [14:0] x3 = d3;
  reg signed [7:0] d4;
  wire signed [14:0] x4 = d4;
  reg signed [7:0] d5;
  wire signed [14:0] x5 = d5;
  reg signed [7:0] d6;
  wire signed [14:0] x6 = d6;
  reg signed [7:0] d7;
  reg signed [7:0] d8;
  wire signed [14:0] x8 = d8;
  reg signed [7:0] d9;
  wire signed [14:0] x9 = d9;
  reg signed [7:0] d10;
  wire signed [14:0] x10 = d10;
  reg signed [7:0] d11;
  wire signed [14:0] x11 = d11;
  reg signed [7:0] d12;
  reg signed [7:0] d13;
  wire signed [14:0] x13 = d13;
  (* keep *) wire signed [9:0] z0;
  assign z0 = ((-x0 + -x5) + -x8);
  wire signed [14:0] v0 = z0;
  (* keep *) wire signed [9:0] z1;
  assign z1 = ((x3 + x6) + (x10 + x11));
  wire signed [14:0] v1 = z1;
  (* keep *) wire signed [9:0] z2;
  assign z2 = ((x1 + x4) + (x9 + x13));
  wire signed [14:0] v2 = z2;
  (* keep *) wire signed [10:0] z3;
  assign z3 = (v0 + (v1 <<< 0));
  wire signed [14:0] v3 = z3;
  (* keep *) wire signed [10:0] z4;
  assign z4 = (v1 + (v2 <<< 0));
  wire signed [14:0] v4 = z4;
  wire signed [14:0] y = ((((v3 <<< 1) + (v4 <<< 1)) + (((-(v0 <<< 0) + -(v0 <<< 2)) + (v0 <<< 4)) + (-(v1 <<< 0) + (v1 <<< 2)))) + (v2 <<< 0));
  always @(posedge clk) begin
    if (rst) begin pos <= 0; out_valid <= 0; end
    else begin
      out_valid <= in_valid && (pos >= 6'd13);
      if (in_valid) begin
        if (pos == 6'd47) pos <= 0; else pos <= pos + 1'b1;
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
        d11 <= d10;
        d12 <= d11;
        d13 <= d12;
        result <= y;
      end
    end
  end
endmodule
