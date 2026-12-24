module stencil(input wire clk,rst,in_valid,input wire signed [7:0] pixel,
               output reg out_valid,output reg signed [31:0] result);
  reg [4:0] pos;
  wire signed [11:0] w0 = pixel;
  reg signed [7:0] d1;
  wire signed [11:0] w1 = d1;
  reg signed [7:0] d2;
  wire signed [11:0] w2 = d2;
  reg signed [7:0] d3;
  wire signed [11:0] w3 = d3;
  (* keep *) wire signed [8:0] n4;
  assign n4 = w1 - w2;
  wire signed [11:0] w4 = n4;
  (* keep *) wire signed [8:0] n5;
  assign n5 = w1 - w2;
  wire signed [11:0] w5 = n5;
  wire signed [10:0] n6;
  assign n6 = w3 + (w4 <<< 1);
  wire signed [11:0] w6 = n6;
  (* keep *) wire signed [11:0] n7;
  assign n7 = w5 + (w6 <<< 1);
  wire signed [11:0] w7 = n7;
  (* keep *) wire signed [11:0] n8;
  assign n8 = w7 + (w0 <<< 1);
  wire signed [11:0] w8 = n8;
  wire signed [11:0] y = -(w8 <<< 0);
  always @(posedge clk) begin
    if (rst) begin pos<=0; out_valid<=0; end
    else begin
      out_valid<=in_valid && (pos >= 5'd3);
      if (in_valid) begin
        if (pos==5'd18) pos<=0;
        else pos<=pos+1'b1;
      end
    end
    if (in_valid) begin
      d1 <= pixel;
      d2 <= d1;
      d3 <= d2;
      result<=y;
    end
  end
endmodule
