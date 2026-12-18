module property_set(input mf,input [7:0] x,y,input [31:0] z,input terminal,observe,input [31:0] gold,res,
 input req,ack,input [31:0] addr,data,expected,wd,wdata,input [3:0] wm,wstrb,
 input av,ar,input [14:0] ra,input [7:0] len,input wv,wr,bv,br,input [1:0] resp,input prevR,prevB,fault,output [9:0] fire,fail);
wire signed [31:0] product=$signed(x)*$signed(y);
// 0 MUL [software]
assign fire[0]=mf;
assign fail[0]=fire[0] && !(z==product);
// 1 DOT [software]
assign fire[1]=terminal && observe;
assign fail[1]=fire[1] && !(gold==res);
// 2 READ [software]
assign fire[2]=req && ack && wm==0;
assign fail[2]=fire[2] && !(data==expected);
// 3 COMMIT [interface]
assign fire[3]=req && ack && wm!=0;
assign fail[3]=fire[3] && !(bv && br && resp==0);
// 4 STROBE [software]
assign fire[4]=wv && wr;
assign fail[4]=fire[4] && !(wm==wstrb);
// 5 LANES [software]
assign fire[5]=wv && wr;
assign fail[5]=fire[5] && !((!wm[0] || wd[0+:8]==wdata[0+:8]) && (!wm[1] || wd[8+:8]==wdata[8+:8]) && (!wm[2] || wd[16+:8]==wdata[16+:8]) && (!wm[3] || wd[24+:8]==wdata[24+:8]));
// 6 R_ERROR [interface]
assign fire[6]=prevR;
assign fail[6]=fire[6] && !(fault && !ack);
// 7 B_ERROR [interface]
assign fire[7]=prevB;
assign fail[7]=fire[7] && !(fault && !ack);
// 8 DONE [interface]
assign fire[8]=terminal || (req && ack && (wm==15) && addr==96);
assign fail[8]=fire[8] && !(terminal==(req && ack && (wm==15) && addr==96));
// 9 BURST [interface]
assign fire[9]=av && ar;
assign fail[9]=fire[9] && !((len==0 || len==3) && ra==(len==0?addr:(addr & 32'hfffffff0)));
endmodule
// Test-only monitor. Clock-neutral event predicates, plus next-cycle error history.
module live_checks(input clk,rstn,
 input mf,input [7:0] x,y,input [31:0] z,input terminal,observe,input [31:0] gold,res,
 input req,ack,input [31:0] addr,data,expected,wd,wdata,input [3:0] wm,wstrb,
 input av,ar,input [14:0] ra,input [7:0] len,input wv,wr,bv,br,input [1:0] resp,input fault,
 input rv,rr,input [1:0] rc,output [9:0] seen,failed);
 reg prevR,prevB;
 wire [9:0] fire,fail;
 property_set predicates(.*);
 reg [9:0] fired=0,bad=0;
 assign seen=fired;
 assign failed=bad;
 always @(posedge clk) begin
  prevR<=rstn && rv && rr && (rc!=0);
  prevB<=rstn && bv && br && (resp!=0);
  if(rstn)begin
   if ((^fire)===1'bx || (^fail)===1'bx) $fatal(1,"unknown monitor input on active predicate");
   fired<=fired|fire;bad<=bad|fail;
   if(fire[0]) begin assert(!fail[0]) else $display("REJECT MUL %0t",$time); end
   if(fire[1]) begin assert(!fail[1]) else $display("REJECT DOT %0t",$time); end
   if(fire[2]) begin assert(!fail[2]) else $display("REJECT READ %0t",$time); end
   if(fire[3]) begin assert(!fail[3]) else $display("REJECT COMMIT %0t",$time); end
   if(fire[4]) begin assert(!fail[4]) else $display("REJECT STROBE %0t",$time); end
   if(fire[5]) begin assert(!fail[5]) else $display("REJECT LANES %0t",$time); end
   if(fire[6]) begin assert(!fail[6]) else $display("REJECT R_ERROR %0t",$time); end
   if(fire[7]) begin assert(!fail[7]) else $display("REJECT B_ERROR %0t",$time); end
   if(fire[8]) begin assert(!fail[8]) else $display("REJECT DONE %0t",$time); end
   if(fire[9]) begin assert(!fail[9]) else $display("REJECT BURST %0t",$time); end
  end
 end
endmodule
module shadow_words(input clk,rstn,load,input [6:0] index,input [31:0] word,
 input req,ack,input [31:0] addr,wd,input [3:0] wm,output [31:0] expected);
 reg [31:0] mirror[0:127];
 integer j;
 assign expected=mirror[addr[8:2]];
 always @(posedge clk) begin
  if(!rstn && load)mirror[index]<=word;
  if(rstn && req && ack)for(j=0;j<4;j=j+1)
   if(wm[j])mirror[addr[8:2]][8*j+:8]<=wd[8*j+:8];
 end
endmodule
