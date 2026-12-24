module stencil(input wire clk,rst,in_valid,input wire signed [7:0] pixel,
               output reg out_valid,output reg signed [31:0] result);
  reg [4:0] pos;
  wire signed [14:0] x0 = pixel;
  reg signed [7:0] d1;
  wire signed [14:0] x1 = d1;
  reg signed [7:0] d2;
  wire signed [14:0] x2 = d2;
  reg signed [7:0] d3;
  wire signed [14:0] x3 = d3;
  reg signed [7:0] d4;
  wire signed [14:0] x4 = d4;
  (* keep *) wire signed [8:0] z0;
  assign z0 = (x0 + x4);
  wire signed [14:0] v0 = z0;
  (* keep *) wire signed [8:0] z1;
  assign z1 = (x1 + x3);
  wire signed [14:0] v1 = z1;
  (* keep *) wire signed [9:0] z2;
  assign z2 = (v0 + (v1 <<< 0));
  wire signed [14:0] v2 = z2;
  (* keep *) wire signed [9:0] z3;
  assign z3 = (v1 + (-x2 <<< 0));
  wire signed [14:0] v3 = z3;
  wire signed [13:0] y = ((((v2 <<< 1) + (v3 <<< 1)) + ((((v0 <<< 0) + -(v0 <<< 2)) + (v0 <<< 4)) + (-(v1 <<< 0) + (v1 <<< 2)))) + (-x2 <<< 0));
  always @(posedge clk) begin
    if (rst) begin pos <= 0; out_valid <= 0; end
    else begin
      out_valid <= in_valid && (pos >= 5'd4);
      if (in_valid) begin
        if (pos == 5'd16) pos <= 0; else pos <= pos + 1'b1;
        d1 <= pixel;
        d2 <= d1;
        d3 <= d2;
        d4 <= d3;
        result <= y;
      end
    end
  end
endmodule
