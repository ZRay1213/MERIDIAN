module chip(input wire clk,resetn,issue,input wire [31:0] x,y,output wire [31:0] z,output reg done);
 reg signed [8:0] a,negative,addend;
 reg [15:0] product;
 reg [3:0] left;
 wire signed [8:0] high={product[15],product[15:8]};
 
 wire signed [8:0] next_high=high+addend;
 always @(posedge clk) begin
    if(!resetn)begin left<=0;done<=0;product<=0;a<=0;addend<=0;negative<=0;end
    else begin
        done<=0;
        if(left!=0)begin
            product<={next_high,product[7:1]};
            left<=left-1;
            negative<=-a;
            addend<=product[1] ? ((left==2) ? negative : a) : 9'd0;
            if(left==1)done<=1;
        end else if(issue&&!done)begin
            addend<=y[0] ? {x[7],x[7:0]} : 9'd0;
            a<={x[7],x[7:0]};product<={8'b0,y[7:0]};left<=8;
        end
    end
 end
 assign z={{16{product[15]}},product};
endmodule

module meridian_soc(input wire clk,resetn,issue,input [7:0] x,y,output [15:0] z,output done);
 wire [31:0] w;
 chip u(clk,resetn,issue,{24'd0,x},{24'd0,y},w,done);
 assign z=w[15:0];
endmodule
