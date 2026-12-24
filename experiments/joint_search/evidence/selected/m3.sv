module stencil(
 input wire clk, rst, in_valid,
 input wire signed [7:0] pixel,
 output reg out_valid,
 output reg signed [31:0] result
);
 reg [5:0] step;
 reg [1:0] row;
 reg [1:0] col;
 wire emit = step >= 21;
 wire issue = (step >= 20) && (step < 32);
 reg signed [7:0] a[0:8];
 reg signed [7:0] b[0:11];
 wire signed [7:0] x1 = (row==0) ? a[1] : (row==1) ? a[4] : a[7];
 wire signed [7:0] y1 = (col==0) ? b[4] : (col==1) ? b[5] : (col==2) ? b[6] : b[7];
 wire signed [15:0] p1 = x1 * y1;
 wire signed [7:0] x2 = (row==0) ? a[2] : (row==1) ? a[5] : a[8];
 wire signed [7:0] y2 = (col==0) ? b[8] : (col==1) ? b[9] : (col==2) ? b[10] : b[11];
 wire signed [15:0] p2 = x2 * y2;
 wire signed [7:0] x0 = (row==0) ? a[0] : (row==1) ? a[3] : a[6];
 wire signed [7:0] y0 = (col==0) ? b[0] : (col==1) ? b[1] : (col==2) ? b[2] : b[3];
 wire signed [15:0] p0 = x0 * y0;
 wire signed [16:0] s0 = p1 + p2;
 reg signed [16:0] r_s0;
 always @(posedge clk) if(in_valid && issue) r_s0 <= s0;
 reg signed [15:0] r_p0;
 always @(posedge clk) if(in_valid && issue) r_p0 <= p0;
 wire signed [16:0] s1 = r_s0 + r_p0;
 always @(posedge clk) begin
   if(rst) begin
     step<=0; row<=0; col<=0; out_valid<=0;
   end else begin
     out_valid<=in_valid && emit;
     if(in_valid) begin
       if(step==32) step<=0;
       else step<=step+1'b1;
       if(issue) begin
         if(col==3) begin
           col<=0;
           if(row==2) row<=0;
           else row<=row+1'b1;
         end else col<=col+1'b1;
       end
       if(emit) result<=s1;
       if(step==0) a[0]<=pixel;
       if(step==1) a[1]<=pixel;
       if(step==2) a[2]<=pixel;
       if(step==3) a[3]<=pixel;
       if(step==4) a[4]<=pixel;
       if(step==5) a[5]<=pixel;
       if(step==6) a[6]<=pixel;
       if(step==7) a[7]<=pixel;
       if(step==8) a[8]<=pixel;
       if(step==9) b[0]<=pixel;
       if(step==10) b[1]<=pixel;
       if(step==11) b[2]<=pixel;
       if(step==12) b[3]<=pixel;
       if(step==13) b[4]<=pixel;
       if(step==14) b[5]<=pixel;
       if(step==15) b[6]<=pixel;
       if(step==16) b[7]<=pixel;
       if(step==17) b[8]<=pixel;
       if(step==18) b[9]<=pixel;
       if(step==19) b[10]<=pixel;
       if(step==20) b[11]<=pixel;
     end
   end
 end
endmodule
