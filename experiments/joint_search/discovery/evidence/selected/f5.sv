module stencil(input wire clk,rst,in_valid,input wire signed [7:0] pixel,
               output reg out_valid,output reg signed [31:0] result);
  reg [6:0] pos;
  wire signed [16:0] x0 = pixel;
  reg signed [7:0] d1;
  wire signed [16:0] x1 = d1;
  reg signed [7:0] d2;
  wire signed [16:0] x2 = d2;
  reg signed [7:0] d3;
  wire signed [16:0] x3 = d3;
  reg signed [7:0] d4;
  wire signed [16:0] x4 = d4;
  (* keep *) wire signed [8:0] z0;
  assign z0 = (x0 + (x4 <<< 0));
  wire signed [16:0] v0 = z0;
  (* keep *) wire signed [8:0] z1;
  assign z1 = (x4 + (-x1 <<< 0));
  wire signed [16:0] v1 = z1;
  wire signed [16:0] y = ((((v0 <<< 1) + (v1 <<< 1)) + ((((x0 <<< 1) + -(x0 <<< 4)) + (x0 <<< 7)) + ((x4 <<< 3) + (x4 <<< 6)))) + ((((-x1 <<< 3) + (-x1 <<< 6)) + ((-x2 <<< 0) + (-x2 <<< 5))) + ((-(x3 <<< 0) + -(x3 <<< 3)) + (x3 <<< 5))));
  always @(posedge clk) begin
    if (rst) begin pos <= 0; out_valid <= 0; end
    else begin
      out_valid <= in_valid && (pos >= 7'd4);
      if (in_valid) begin
        if (pos == 7'd79) pos <= 0; else pos <= pos + 1'b1;
        d1 <= pixel;
        d2 <= d1;
        d3 <= d2;
        d4 <= d3;
        result <= y;
      end
    end
  end
endmodule
