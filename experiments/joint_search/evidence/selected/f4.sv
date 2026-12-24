module stencil(input wire clk,rst,in_valid,input wire signed [7:0] pixel,
               output reg out_valid,output reg signed [31:0] result);
  reg [5:0] pos;
  wire signed [17:0] w0 = pixel;
  reg signed [7:0] d1;
  wire signed [17:0] w1 = d1;
  reg signed [7:0] d2;
  wire signed [17:0] w2 = d2;
  reg signed [7:0] d3;
  wire signed [17:0] w3 = d3;
  reg signed [7:0] d4;
  wire signed [17:0] w4 = d4;
  reg signed [7:0] d5;
  wire signed [17:0] w5 = d5;
  reg signed [7:0] d6;
  wire signed [17:0] w6 = d6;
  reg signed [7:0] d7;
  wire signed [17:0] w7 = d7;
  reg signed [7:0] d8;
  wire signed [17:0] w8 = d8;
  reg signed [7:0] d9;
  wire signed [17:0] w9 = d9;
  (* keep *) wire signed [9:0] n10;
  assign n10 = w4 - (w1 <<< 1);
  wire signed [17:0] w10 = n10;
  (* keep *) wire signed [9:0] n11;
  assign n11 = w6 - (w7 <<< 1);
  wire signed [17:0] w11 = n11;
  (* keep *) wire signed [10:0] n12;
  assign n12 = w10 - w11;
  wire signed [17:0] w12 = n12;
  (* keep *) wire signed [9:0] n13;
  assign n13 = w5 + (w2 <<< 1);
  wire signed [17:0] w13 = n13;
  (* keep *) wire signed [8:0] n14;
  assign n14 = w0 - w8;
  wire signed [17:0] w14 = n14;
  (* keep *) wire signed [8:0] n15;
  assign n15 = w4 + w7;
  wire signed [17:0] w15 = n15;
  (* keep *) wire signed [8:0] n16;
  assign n16 = w2 + w5;
  wire signed [17:0] w16 = n16;
  (* keep *) wire signed [9:0] n17;
  assign n17 = w9 + (w3 <<< 1);
  wire signed [17:0] w17 = n17;
  (* keep *) wire signed [11:0] n18;
  assign n18 = w9 + (w3 <<< 3);
  wire signed [17:0] w18 = n18;
  (* keep *) wire signed [9:0] n19;
  assign n19 = w1 + w15;
  wire signed [17:0] w19 = n19;
  (* keep *) wire signed [12:0] n20;
  assign n20 = w13 + (w13 <<< 3);
  wire signed [17:0] w20 = n20;
  (* keep *) wire signed [10:0] n21;
  assign n21 = w10 + w11;
  wire signed [17:0] w21 = n21;
  (* keep *) wire signed [10:0] n22;
  assign n22 = w16 - w17;
  wire signed [17:0] w22 = n22;
  (* keep *) wire signed [12:0] n23;
  assign n23 = w19 - (w18 <<< 1);
  wire signed [17:0] w23 = n23;
  (* keep *) wire signed [12:0] n24;
  assign n24 = w12 - (w12 <<< 2);
  wire signed [17:0] w24 = n24;
  (* keep *) wire signed [13:0] n25;
  assign n25 = w20 - (w21 <<< 2);
  wire signed [17:0] w25 = n25;
  (* keep *) wire signed [13:0] n26;
  assign n26 = w24 - (w22 <<< 2);
  wire signed [17:0] w26 = n26;
  (* keep *) wire signed [14:0] n27;
  assign n27 = w23 - w25;
  wire signed [17:0] w27 = n27;
  (* keep *) wire signed [17:0] n28;
  assign n28 = w27 + (w26 <<< 4);
  wire signed [17:0] w28 = n28;
  (* keep *) wire signed [17:0] n29;
  assign n29 = w14 + w28;
  wire signed [17:0] w29 = n29;
  (* keep *) wire signed [10:0] n30;
  assign n30 = w14 + (w0 <<< 2);
  wire signed [17:0] w30 = n30;
  (* keep *) wire signed [17:0] n31;
  assign n31 = w29 + (w30 <<< 4);
  wire signed [17:0] w31 = n31;
  wire signed [17:0] y = -(w31 <<< 0);
  always @(posedge clk) begin
    if (rst) begin pos<=0; out_valid<=0; end
    else begin
      out_valid<=in_valid && (pos >= 6'd9);
      if (in_valid) begin
        if (pos==6'd40) pos<=0;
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
      d9 <= d8;
      result<=y;
    end
  end
endmodule
