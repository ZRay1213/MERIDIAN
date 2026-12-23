module joint_link #(parameter LINE=1)(
 input clk,rstn, valid, input [31:0] addr,wd, input [3:0] wm,
 output ready, output [31:0] data, output fault,
 output [14:0] araddr,output [7:0] arlen,output arvalid,input arready,
 input [31:0] rdata,input rvalid,rlast,input [1:0] rresp,output rready,
 output [14:0] awaddr,output awvalid,input awready,
 output [31:0] wdata,output [3:0] wstrb,output wvalid,input wready,
 input bvalid,input [1:0] bresp,output bready);
 // The requester holds addr/data/mask until ready. Only one transaction is issued.
 localparam IDLE=0,READ=1,WRITE=2,ACK=3,ERROR=4;
 reg [2:0] phase;
 reg [1:0] beat;
 wire legal=addr[31:9]==0 && addr[1:0]==0;
 wire start=rstn && phase==IDLE && valid && legal;
 wire store=|wm;
 wire [6:0] key=addr[8:2];
 wire [6:0] base=LINE==4 ? {key[6:2],2'b00} : key;
 wire [6:0] fill=base+beat;
 // 16 instruction words and two independent vector windows. The tag is
 // compared on every read. Write and reset behavior is generated from identified clauses.
 function [4:0] slot(input [6:0] k);
  slot=k<16 ? {1'b0,k[3:0]} : {2'b10,k>=80,(LINE==4?k[1:0]:2'b0)};
 endfunction
 reg [23:0] present;
 reg [6:0] tags[0:23];
 reg [31:0] cache[0:23];
 wire [4:0] lookup=slot(key);
 wire hit=LINE!=0 && present[lookup] && tags[lookup]==key;
 assign araddr={6'b0,base,2'b00};
 assign arlen=LINE==4 ? 3 : 0;
 assign arvalid=start && !store && !hit;
 assign rready=rstn && phase==READ;
 assign awaddr=addr[14:0];
 assign awvalid=start && store;
 assign wvalid=rstn && phase==WRITE;
 assign wstrb=wm;
 assign wdata=wd;
 assign bready=rstn && phase==ACK;
 wire receive=rready && rvalid;
 wire correct=rresp==0 && rlast==(beat==arlen);
 assign fault=phase==ERROR || (rstn && valid && !legal);
 assign ready=(start && !store && hit) ||
    (LINE==0 && receive && correct) || (bready && bvalid && bresp==0);
 assign data=LINE==0 ? rdata : cache[lookup];
 always @(posedge clk) begin
  if(!rstn) begin phase<=IDLE; beat<=0; present<=0; end
  else case(phase)
   IDLE: if(valid && !legal) phase<=ERROR;
    else if(arvalid && arready) begin phase<=READ; beat<=0; end
    else if(awvalid && awready) begin phase<=WRITE; present[lookup]<=0; end
   READ: if(receive) begin
     if(!correct) phase<=ERROR;
     else begin
      if(LINE!=0) begin cache[slot(fill)]<=rdata; tags[slot(fill)]<=fill; present[slot(fill)]<=1; end
      if(rlast) phase<=IDLE;
      beat<=beat+1;
     end
    end
   WRITE: if(wvalid && wready) phase<=ACK;
   ACK: if(bready && bvalid) phase<=bresp==0 ? IDLE : ERROR;
   default: phase<=ERROR;
  endcase
 end
endmodule
