// M=3, K=3, N=6. Architecture: baseline. Both operands are dynamic.
module stencil(
 input wire clk, rst, in_valid,
 input wire signed [7:0] pixel,
 output reg out_valid,
 output reg signed [31:0] result
);
 reg [5:0] step;
 reg [1:0] row;
 reg [2:0] col;
 wire emit = step >= 27;
 wire issue = (step >= 27) && (step < 45);
 reg signed [7:0] a[0:8];
 reg signed [7:0] b[0:17];
 wire signed [7:0] lhs0 = (row==0) ? a[0] : (row==1) ? a[3] : a[6];
 wire signed [7:0] rhs0 = (col==0) ? b[0] : (col==1) ? b[1] : (col==2) ? b[2] : (col==3) ? b[3] : (col==4) ? b[4] : b[5];
 wire signed [15:0] prod0 = lhs0 * rhs0;
 wire signed [7:0] lhs1 = (row==0) ? a[1] : (row==1) ? a[4] : a[7];
 wire signed [7:0] rhs1 = (col==0) ? b[6] : (col==1) ? b[7] : (col==2) ? b[8] : (col==3) ? b[9] : (col==4) ? b[10] : b[11];
 wire signed [15:0] prod1 = lhs1 * rhs1;
 wire signed [7:0] lhs2 = (row==0) ? a[2] : (row==1) ? a[5] : a[8];
 wire signed [7:0] rhs2 = (col==0) ? b[12] : (col==1) ? b[13] : (col==2) ? b[14] : (col==3) ? b[15] : (col==4) ? b[16] : b[17];
 wire signed [15:0] prod2 = lhs2 * rhs2;
 wire signed [31:0] dot = prod0 + prod1 + prod2;
 always @(posedge clk) begin
   if(rst) begin
     step<=0; row<=0; col<=0; out_valid<=0;
   end else begin
     out_valid<=in_valid && emit;
     if(in_valid) begin
       if(step==44) step<=0;
       else step<=step+1'b1;
       if(issue) begin
         if(col==5) begin
           col<=0;
           if(row==2) row<=0;
           else row<=row+1'b1;
         end else col<=col+1'b1;
       end
     end
   end
 end
 always @(posedge clk) if(in_valid && emit) result<=dot;
 always @(posedge clk) if(in_valid) begin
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
   if(step==21) b[12]<=pixel;
   if(step==22) b[13]<=pixel;
   if(step==23) b[14]<=pixel;
   if(step==24) b[15]<=pixel;
   if(step==25) b[16]<=pixel;
   if(step==26) b[17]<=pixel;
 end
endmodule
