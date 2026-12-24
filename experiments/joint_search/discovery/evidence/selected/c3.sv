module stencil(input wire clk,rst,in_valid,input wire signed [7:0] pixel,
               output reg out_valid,output reg signed [31:0] result);
  reg [6:0] pos;
  reg [3:0] col;
  wire signed [13:0] x0 = pixel;
  reg signed [7:0] d1;
  wire signed [13:0] x1 = d1;
  reg signed [7:0] d2;
  wire signed [13:0] x2 = d2;
  reg signed [7:0] d3;
  reg signed [7:0] d4;
  reg signed [7:0] d5;
  reg signed [7:0] d6;
  reg signed [7:0] d7;
  reg signed [7:0] d8;
  reg signed [7:0] d9;
  wire signed [13:0] x9 = d9;
  reg signed [7:0] d10;
  wire signed [13:0] x10 = d10;
  reg signed [7:0] d11;
  reg signed [7:0] d12;
  wire signed [13:0] x12 = d12;
  reg signed [7:0] d13;
  reg signed [7:0] d14;
  reg signed [7:0] d15;
  reg signed [7:0] d16;
  reg signed [7:0] d17;
  reg signed [7:0] d18;
  wire signed [13:0] x18 = d18;
  reg signed [7:0] d19;
  reg signed [7:0] d20;
  wire signed [13:0] x20 = d20;
  reg signed [7:0] d21;
  wire signed [13:0] x21 = d21;
  (* keep *) wire signed [9:0] z0;
  assign z0 = ((-x1 + -x9) + -x20);
  wire signed [13:0] v0 = z0;
  (* keep *) wire signed [9:0] z1;
  assign z1 = ((x2 + x12) + x18);
  wire signed [13:0] v1 = z1;
  (* keep *) wire signed [9:0] z2;
  assign z2 = ((x0 + x10) + x21);
  wire signed [13:0] v2 = z2;
  (* keep *) wire signed [10:0] z3;
  assign z3 = (v0 + (v1 <<< 0));
  wire signed [13:0] v3 = z3;
  (* keep *) wire signed [10:0] z4;
  assign z4 = (v1 + (v2 <<< 0));
  wire signed [13:0] v4 = z4;
  wire signed [13:0] y = ((((v3 <<< 1) + (v4 <<< 1)) + (((v0 <<< 0) + (v0 <<< 3)) + (v1 <<< 0))) + (v2 <<< 0));
  always @(posedge clk) begin
    if (rst) begin pos <= 0; out_valid <= 0; col <= 0; end
    else begin
      out_valid <= in_valid && (pos >= 7'd21) && (col >= 4'd3);
      if (in_valid) begin
        if (pos == 7'd71) pos <= 0; else pos <= pos + 1'b1;
        if (col == 4'd8) col <= 0; else col <= col + 1'b1;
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
        d14 <= d13;
        d15 <= d14;
        d16 <= d15;
        d17 <= d16;
        d18 <= d17;
        d19 <= d18;
        d20 <= d19;
        d21 <= d20;
        result <= y;
      end
    end
  end
endmodule
