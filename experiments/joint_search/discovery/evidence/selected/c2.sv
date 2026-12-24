module stencil(input wire clk,rst,in_valid,input wire signed [7:0] pixel,
               output reg out_valid,output reg signed [31:0] result);
  reg [5:0] pos;
  reg [2:0] col;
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
  wire signed [13:0] x8 = d8;
  reg signed [7:0] d9;
  reg signed [7:0] d10;
  wire signed [13:0] x10 = d10;
  reg signed [7:0] d11;
  reg signed [7:0] d12;
  reg signed [7:0] d13;
  reg signed [7:0] d14;
  reg signed [7:0] d15;
  reg signed [7:0] d16;
  wire signed [13:0] x16 = d16;
  reg signed [7:0] d17;
  wire signed [13:0] x17 = d17;
  reg signed [7:0] d18;
  (* keep *) wire signed [10:0] z0;
  assign z0 = (((x0 + x1) + (-x2 + -x8)) + ((x10 + -x16) + x17));
  wire signed [13:0] v0 = z0;
  wire signed [13:0] y = ((v0 <<< 0) + (v0 <<< 3));
  always @(posedge clk) begin
    if (rst) begin pos <= 0; out_valid <= 0; col <= 0; end
    else begin
      out_valid <= in_valid && (pos >= 6'd18) && (col >= 3'd2);
      if (in_valid) begin
        if (pos == 6'd47) pos <= 0; else pos <= pos + 1'b1;
        if (col == 3'd7) col <= 0; else col <= col + 1'b1;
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
        result <= y;
      end
    end
  end
endmodule
