module stencil(input wire clk,rst,in_valid,input wire signed [7:0] pixel,
               output reg out_valid,output reg signed [31:0] result);
  reg [4:0] pos;
  wire signed [15:0] w0 = pixel;
  reg signed [7:0] d1;
  wire signed [15:0] w1 = d1;
  reg signed [7:0] d2;
  wire signed [15:0] w2 = d2;
  reg signed [7:0] d3;
  wire signed [15:0] w3 = d3;
  reg signed [7:0] d4;
  wire signed [15:0] w4 = d4;
  reg signed [7:0] d5;
  wire signed [15:0] w5 = d5;
  (* keep *) wire signed [8:0] n6;
  assign n6 = w1 + w5;
  wire signed [15:0] w6 = n6;
  (* keep *) wire signed [8:0] n7;
  assign n7 = w2 + w3;
  wire signed [15:0] w7 = n7;
  (* keep *) wire signed [9:0] n8;
  assign n8 = w4 + w6;
  wire signed [15:0] w8 = n8;
  (* keep *) wire signed [9:0] n9;
  assign n9 = w0 + w7;
  wire signed [15:0] w9 = n9;
  (* keep *) wire signed [11:0] n10;
  assign n10 = w9 - (w8 <<< 1);
  wire signed [15:0] w10 = n10;
  (* keep *) wire signed [10:0] n11;
  assign n11 = w8 - w9;
  wire signed [15:0] w11 = n11;
  wire signed [13:0] n12;
  assign n12 = w11 - (w10 <<< 2);
  wire signed [15:0] w12 = n12;
  wire signed [14:0] n13;
  assign n13 = w12 + (w10 <<< 4);
  wire signed [15:0] w13 = n13;
  wire signed [14:0] y = (w13 <<< 0);
  always @(posedge clk) begin
    if (rst) begin pos<=0; out_valid<=0; end
    else begin
      out_valid<=in_valid && (pos >= 5'd5);
      if (in_valid) begin
        if (pos==5'd25) pos<=0;
        else pos<=pos+1'b1;
      end
    end
    if (in_valid) begin
      d1 <= pixel;
      d2 <= d1;
      d3 <= d2;
      d4 <= d3;
      d5 <= d4;
      result<=y;
    end
  end
endmodule
