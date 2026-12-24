module stencil(input wire clk,rst,in_valid,input wire signed [7:0] pixel,
               output reg out_valid,output reg signed [31:0] result);
  reg [5:0] pos;
  wire signed [13:0] w0 = pixel;
  reg signed [7:0] d1;
  wire signed [13:0] w1 = d1;
  reg signed [7:0] d2;
  wire signed [13:0] w2 = d2;
  reg signed [7:0] d3;
  wire signed [13:0] w3 = d3;
  reg signed [7:0] d4;
  wire signed [13:0] w4 = d4;
  reg signed [7:0] d5;
  wire signed [13:0] w5 = d5;
  reg signed [7:0] d6;
  wire signed [13:0] w6 = d6;
  reg signed [7:0] d7;
  wire signed [13:0] w7 = d7;
  reg signed [7:0] d8;
  wire signed [13:0] w8 = d8;
  (* keep *) wire signed [8:0] n9;
  assign n9 = w2 + w6;
  wire signed [13:0] w9 = n9;
  (* keep *) wire signed [8:0] n10;
  assign n10 = w1 + w7;
  wire signed [13:0] w10 = n10;
  (* keep *) wire signed [8:0] n11;
  assign n11 = w3 + w5;
  wire signed [13:0] w11 = n11;
  (* keep *) wire signed [12:0] n12;
  assign n12 = w8 - (w4 <<< 4);
  wire signed [13:0] w12 = n12;
  (* keep *) wire signed [10:0] n13;
  assign n13 = w10 + (w9 <<< 1);
  wire signed [13:0] w13 = n13;
  (* keep *) wire signed [13:0] n14;
  assign n14 = w12 - (w11 <<< 3);
  wire signed [13:0] w14 = n14;
  (* keep *) wire signed [13:0] n15;
  assign n15 = w14 - (w13 <<< 1);
  wire signed [13:0] w15 = n15;
  (* keep *) wire signed [13:0] n16;
  assign n16 = w0 - w15;
  wire signed [13:0] w16 = n16;
  wire signed [13:0] y = (w16 <<< 0);
  always @(posedge clk) begin
    if (rst) begin pos<=0; out_valid<=0; end
    else begin
      out_valid<=in_valid && (pos >= 6'd8);
      if (in_valid) begin
        if (pos==6'd36) pos<=0;
        else pos<=pos+1'b1;
      end
    end
    if (in_valid) begin
      d1 <= pixel;
      d2 <= d1;
      d3 <= d2;
      d4 <= d3;
      d5 <= d4;
      d6 <= d5;
      d7 <= d6;
      d8 <= d7;
      result<=y;
    end
  end
endmodule
