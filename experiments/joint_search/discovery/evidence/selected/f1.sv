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
  reg signed [7:0] d5;
  wire signed [14:0] x5 = d5;
  reg signed [7:0] d6;
  wire signed [14:0] x6 = d6;
  reg signed [7:0] d7;
  wire signed [14:0] x7 = d7;
  (* keep *) wire signed [10:0] z0;
  assign z0 = (((x1 + -x2) + (x3 + -x4)) + ((-x5 + -x6) + x7));
  wire signed [14:0] v0 = z0;
  (* keep *) wire signed [10:0] z1;
  assign z1 = (v0 + x0);
  wire signed [14:0] v1 = z1;
  wire signed [13:0] y = (-(v1 <<< 0) + (v1 <<< 3));
  always @(posedge clk) begin
    if (rst) begin pos <= 0; out_valid <= 0; end
    else begin
      out_valid <= in_valid && (pos >= 5'd7);
      if (in_valid) begin
        if (pos == 5'd22) pos <= 0; else pos <= pos + 1'b1;
        d1 <= pixel;
        d2 <= d1;
        d3 <= d2;
        d4 <= d3;
        d5 <= d4;
        d6 <= d5;
        d7 <= d6;
        result <= y;
      end
    end
  end
endmodule
