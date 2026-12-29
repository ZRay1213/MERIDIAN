module meridian_core (
  input wire clk,
  input wire rst_n,
  input wire [7:0] a,
  input wire [7:0] b,
  output reg [15:0] y
);
  always @(posedge clk) begin
    if (!rst_n) y <= 16'd0;
    else y <= a * b + a + b;
  end
endmodule
