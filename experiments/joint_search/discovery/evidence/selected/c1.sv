module stencil(input wire clk,rst,in_valid,input wire signed [7:0] pixel,
               output reg out_valid,output reg signed [31:0] result);
  reg [5:0] pos;
  reg [2:0] col;
  wire signed [12:0] x0 = pixel;
  reg signed [7:0] d1;
  wire signed [12:0] x1 = d1;
  reg signed [7:0] d2;
  reg signed [7:0] d3;
  reg signed [7:0] d4;
  reg signed [7:0] d5;
  reg signed [7:0] d6;
  reg signed [7:0] d7;
  wire signed [12:0] x7 = d7;
  reg signed [7:0] d8;
  wire signed [12:0] x8 = d8;
  (* keep *) wire signed [9:0] z0;
  assign z0 = ((-x1 + -x7) + x8);
  wire signed [12:0] v0 = z0;
  (* keep *) wire signed [9:0] z1;
  assign z1 = (v0 + -x0);
  wire signed [12:0] v1 = z1;
  wire signed [12:0] y = ((v1 <<< 0) + (v1 <<< 2));
  always @(posedge clk) begin
    if (rst) begin pos <= 0; out_valid <= 0; col <= 0; end
    else begin
      out_valid <= in_valid && (pos >= 6'd8) && (col >= 3'd1);
      if (in_valid) begin
        if (pos == 6'd34) pos <= 0; else pos <= pos + 1'b1;
        if (col == 3'd6) col <= 0; else col <= col + 1'b1;
        d1 <= pixel;
        d2 <= d1;
        d3 <= d2;
        d4 <= d3;
        d5 <= d4;
        d6 <= d5;
        d7 <= d6;
        d8 <= d7;
        result <= y;
      end
    end
  end
endmodule
