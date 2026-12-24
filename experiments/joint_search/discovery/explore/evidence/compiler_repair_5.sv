module stencil(
 input wire clk, rst, in_valid,
 input wire signed [7:0] pixel,
 output reg out_valid,
 output reg signed [31:0] result
);
 reg [4:0] step;
 reg [0:0] row;
 reg [2:0] col;
 wire emit = step >= 16;
 wire issue = (step >= 16) && (step < 28);
 reg signed [7:0] a[0:3];
 reg signed [7:0] b[0:11];
 wire signed [7:0] x0 = (row==0) ? a[0] : a[2];
 wire signed [7:0] y0 = (col==0) ? b[0] : (col==1) ? b[1] : (col==2) ? b[2] : (col==3) ? b[3] : (col==4) ? b[4] : b[5];
 wire signed [7:0] x1 = (row==0) ? a[1] : a[3];
 wire signed [7:0] y1 = (col==0) ? b[6] : (col==1) ? b[7] : (col==2) ? b[8] : (col==3) ? b[9] : (col==4) ? b[10] : b[11];
 wire signed [8:0] u_x0 = x1 + x0;
 wire signed [7:0] u_y0 = y0;
 wire signed [16:0] p0 = u_x0 * u_y0;
 wire signed [7:0] u_x1 = x1;
 wire signed [8:0] u_y1 = y1 - y0;
 wire signed [15:0] p1 = u_x1 * u_y1;
 wire signed [16:0] s0 = p0 + p1;
 always @(posedge clk) begin
   if(rst) begin
     step<=0; row<=0; col<=0; out_valid<=0;
   end else begin
     out_valid<=in_valid && emit;
     if(in_valid) begin
       if(step==27) step<=0;
       else step<=step+1'b1;
       if(issue) begin
         if(col==5) begin
           col<=0;
           if(row==1) row<=0;
           else row<=row+1'b1;
         end else col<=col+1'b1;
       end
       if(emit) result<=s0;
       if(step==0) a[0]<=pixel;
       if(step==1) a[1]<=pixel;
       if(step==2) a[2]<=pixel;
       if(step==3) a[3]<=pixel;
       if(step==4) b[0]<=pixel;
       if(step==5) b[1]<=pixel;
       if(step==6) b[2]<=pixel;
       if(step==7) b[3]<=pixel;
       if(step==8) b[4]<=pixel;
       if(step==9) b[5]<=pixel;
       if(step==10) b[6]<=pixel;
       if(step==11) b[7]<=pixel;
       if(step==12) b[8]<=pixel;
       if(step==13) b[9]<=pixel;
       if(step==14) b[10]<=pixel;
       if(step==15) b[11]<=pixel;
     end
   end
 end
endmodule
