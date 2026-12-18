// Multiple accepted writes, conflicting fills, explicit flush by full write, reload.
module stream;
 reg clk=0; always #1 clk=~clk;
 reg rstn=0,valid=0,load=0;
 reg [6:0] index; reg [31:0] word,addr=0,wd=0;
 reg [3:0] wm=0;
 wire ready,fault,arvalid,awvalid,wvalid,rready,bready;
 wire [31:0] data,wdata,expected;
 wire [14:0] araddr,awaddr;
 wire [7:0] arlen; wire [3:0] wstrb;
 reg [31:0] ram[0:127];
 reg [15:0] rng=16'hcafe;
 wire arready=rng[1],awready=rng[2],wready=rng[3];
 wire [1:0] rresp=0,bresp=0;
 reg reading=0,waiting=0;
 reg [1:0] beat=0;
 reg [6:0] base=0,wkey=0;
 wire [6:0] ptr=base+beat;
 wire rvalid=reading && rng[4],rlast=(beat==3),bvalid=waiting && rng[5];
 wire [31:0] rdata=ram[ptr];
 joint_link #(.LINE(4)) dut(.*);
 wire error; observer mon(clk,rstn,load,index,word,valid,ready,addr,wd,wm,data,expected,error);
 integer j;
 always @(posedge clk) begin
  rng<={rng[14:0],rng[15]^rng[13]^rng[12]^rng[10]};
  if(!rstn) begin
   if(load)ram[index]<=word;
   waiting<=0; reading<=0;
  end else begin
   if(fault)$fatal;
   if(arvalid && arready)begin base<=araddr[8:2];reading<=1;beat<=0;end
   if(rvalid && rready)begin beat<=beat+1;if(rlast)reading<=0;end
   if(awvalid && awready)begin wkey<=awaddr[8:2]; if(awaddr!==addr[14:0])$fatal;end
   if(wvalid && wready)begin
    if(wstrb!==wm || wdata!==wd)$fatal;
    waiting<=1;
    for(j=0;j<4;j=j+1)if(wstrb[j])ram[wkey][8*j+:8]<=wdata[8*j+:8];
   end
   if(bvalid && bready)waiting<=0;
  end
 end
 integer fd,t,n,record,k,m;reg [31:0] a;
 initial begin
   $dumpfile("actions.vcd");$dumpvars(1,stream);fd=$fopen("stream.txt","r");n=0;
   while(!$feof(fd))begin
    record=$fscanf(fd,"%d %d %h\n",k,m,a);
    if(record!=3)$fatal;
    @(negedge clk);
    if(m==16)begin
     rstn=0;valid=0;load=1;index=k;word=a;
    end else begin
     rstn=1;valid=1;load=0;addr=k*4;wm=m;wd=a;
     t=0;
     @(posedge clk);
     while(ready!==1'b1)begin if(t>300)$fatal;t=t+1;@(posedge clk);end
     if(m==0) $display("R %0d %0d %h %h %h %0d %b",n,k,data,expected,ram[k],t,error);
     else $display("W %0d %0d %h %0d",n,k,ram[k],t);
     n=n+1;
    end
   end
   @(negedge clk);valid=0;
   $display("COUNT %0d",n);
   $finish;
 end
endmodule
