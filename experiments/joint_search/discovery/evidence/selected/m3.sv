module stencil(
 input wire clk, rst, in_valid,
 input wire signed [7:0] pixel,
 output reg out_valid,
 output reg signed [31:0] result
);
 reg [5:0] step;
 reg [0:0] row;
 reg [2:0] col;
 wire emit = step >= 28;
 wire issue = (step >= 27) && (step < 33);
 reg signed [7:0] a[0:3];
 reg signed [7:0] b[0:23];
 wire signed [7:0] x0 = a[0];
 wire signed [7:0] y0 = (col==0) ? b[0] : (col==1) ? b[1] : (col==2) ? b[2] : (col==3) ? b[3] : (col==4) ? b[4] : b[5];
 wire signed [15:0] p0 = x0 * y0;
 wire signed [7:0] x1 = a[1];
 wire signed [7:0] y1 = (col==0) ? b[6] : (col==1) ? b[7] : (col==2) ? b[8] : (col==3) ? b[9] : (col==4) ? b[10] : b[11];
 wire signed [15:0] p1 = x1 * y1;
 wire signed [7:0] x2 = a[2];
 wire signed [7:0] y2 = (col==0) ? b[12] : (col==1) ? b[13] : (col==2) ? b[14] : (col==3) ? b[15] : (col==4) ? b[16] : b[17];
 wire signed [15:0] p2 = x2 * y2;
 wire signed [7:0] x3 = a[3];
 wire signed [7:0] y3 = (col==0) ? b[18] : (col==1) ? b[19] : (col==2) ? b[20] : (col==3) ? b[21] : (col==4) ? b[22] : b[23];
 wire signed [15:0] p3 = x3 * y3;
 wire signed [16:0] s0 = p0 + p1;
 reg signed [16:0] r_s0;
 always @(posedge clk) if(in_valid && issue) r_s0 <= s0;
 wire signed [16:0] s1 = p2 + p3;
 reg signed [16:0] r_s1;
 always @(posedge clk) if(in_valid && issue) r_s1 <= s1;
 wire signed [17:0] s2 = r_s0 + r_s1;
 always @(posedge clk) begin
   if(rst) begin
     step<=0; row<=0; col<=0; out_valid<=0;
   end else begin
     out_valid<=in_valid && emit;
     if(in_valid) begin
       if(step==33) step<=0;
       else step<=step+1'b1;
       if(issue) begin
         if(col==5) begin
           col<=0;
           if(row==0) row<=0;
           else row<=row+1'b1;
         end else col<=col+1'b1;
       end
       if(emit) result<=s2;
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
       if(step==16) b[12]<=pixel;
       if(step==17) b[13]<=pixel;
       if(step==18) b[14]<=pixel;
       if(step==19) b[15]<=pixel;
       if(step==20) b[16]<=pixel;
       if(step==21) b[17]<=pixel;
       if(step==22) b[18]<=pixel;
       if(step==23) b[19]<=pixel;
       if(step==24) b[20]<=pixel;
       if(step==25) b[21]<=pixel;
       if(step==26) b[22]<=pixel;
       if(step==27) b[23]<=pixel;
     end
   end
 end
endmodule
