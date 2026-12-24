module stencil(input wire clk,rst,in_valid,input wire signed [7:0] pixel,
               output reg out_valid,output reg signed [31:0] result);
  reg [5:0] pos;
  wire signed [16:0] x0 = pixel;
  reg signed [7:0] d1;
  wire signed [16:0] x1 = d1;
  reg signed [7:0] d2;
  wire signed [16:0] x2 = d2;
  reg signed [7:0] d3;
  wire signed [16:0] x3 = d3;
  reg signed [7:0] d4;
  wire signed [16:0] x4 = d4;
  reg signed [7:0] d5;
  wire signed [16:0] x5 = d5;
  reg signed [7:0] d6;
  wire signed [16:0] x6 = d6;
  reg signed [7:0] d7;
  wire signed [16:0] x7 = d7;
  reg signed [7:0] d8;
  wire signed [16:0] x8 = d8;
  reg signed [7:0] d9;
  wire signed [16:0] x9 = d9;
  reg signed [7:0] d10;
  wire signed [16:0] x10 = d10;
  reg signed [7:0] d11;
  wire signed [16:0] x11 = d11;
  reg signed [7:0] d12;
  wire signed [16:0] x12 = d12;
  (* keep *) wire signed [8:0] z0;
  assign z0 = (x5 + x7);
  wire signed [16:0] v0 = z0;
  (* keep *) wire signed [9:0] z1;
  assign z1 = (-x4 + -x8);
  wire signed [16:0] v1 = z1;
  (* keep *) wire signed [8:0] z2;
  assign z2 = (x3 + x9);
  wire signed [16:0] v2 = z2;
  (* keep *) wire signed [8:0] z3;
  assign z3 = (x2 + x10);
  wire signed [16:0] v3 = z3;
  (* keep *) wire signed [9:0] z4;
  assign z4 = (-x1 + -x11);
  wire signed [16:0] v4 = z4;
  (* keep *) wire signed [8:0] z5;
  assign z5 = (x0 + x12);
  wire signed [16:0] v5 = z5;
  (* keep *) wire signed [9:0] z6;
  assign z6 = (x6 + (v0 <<< 0));
  wire signed [16:0] v6 = z6;
  (* keep *) wire signed [9:0] z7;
  assign z7 = (v0 + (v1 <<< 0));
  wire signed [16:0] v7 = z7;
  wire signed [15:0] y = (((((v6 <<< 1) + (v7 <<< 1)) + (((-(x6 <<< 0) + (x6 <<< 2)) + (-(x6 <<< 4) + (x6 <<< 6))) + ((v0 <<< 0) + (v0 <<< 5)))) + ((((v1 <<< 0) + (v1 <<< 4)) + (((v2 <<< 0) + -(v2 <<< 2)) + (v2 <<< 4))) + ((-(v3 <<< 0) + (v3 <<< 3)) + ((v4 <<< 0) + (v4 <<< 2))))) + (v5 <<< 0));
  always @(posedge clk) begin
    if (rst) begin pos <= 0; out_valid <= 0; end
    else begin
      out_valid <= in_valid && (pos >= 6'd12);
      if (in_valid) begin
        if (pos == 6'd63) pos <= 0; else pos <= pos + 1'b1;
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
        result <= y;
      end
    end
  end
endmodule
