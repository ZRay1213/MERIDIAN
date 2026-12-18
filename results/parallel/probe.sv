module chip(input wire clk,resetn,issue,input wire [31:0] x,y,output wire [31:0] z,output reg done);
 wire signed [7:0] lhs=x[7:0],rhs=y[7:0];
 reg signed [15:0] product;
 always @(posedge clk) begin
    if (!resetn) begin done<=0; product<=0; end
    else begin
       done<=issue && !done;
       if(issue && !done) product<=lhs*rhs;
    end
 end
 assign z={{16{product[15]}},product};
endmodule

module meridian_soc(input wire clk,resetn,issue,input [7:0] x,y,output [15:0] z,output done);
 wire [31:0] w;
 chip u(clk,resetn,issue,{24'd0,x},{24'd0,y},w,done);
 assign z=w[15:0];
endmodule
