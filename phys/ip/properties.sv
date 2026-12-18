// Force one AW stall. Complete two reads after the store.
module traffic(input clk);
  (* anyconst *) reg [31:0] initial_word;
  (* anyconst *) reg [7:0] x;
  (* anyconst *) reg warm;
  (* anyconst *) reg [3:0] mask;
  always @* assume(mask!=0);
  reg delayed=0;
  wire [4:0] schedule={3'b111,delayed,1'b1};
  localparam FIRST=0,STORE=1,RETURN=2,SECOND=3,DONE=4;
  reg [2:0] phase=FIRST;
  reg rstn=0;
  wire valid=rstn && phase!=DONE;
  wire [31:0] addr=(phase==FIRST && !warm)?176:180;
  wire [7:0] product=x*8'd5;
  wire [31:0] wd={4{product}};
  wire [3:0] wm=phase==STORE ? mask : 0;
  wire [31:0] lanes={{8{mask[3]}},{8{mask[2]}},{8{mask[1]}},{8{mask[0]}}};
  wire [31:0] merged=(initial_word & ~lanes) | (wd & lanes);
  wire ready,fault,arvalid,awvalid,wvalid,rready,bready;
  wire [31:0] data,wdata;
  wire [14:0] araddr,awaddr;
  wire [7:0] arlen;
  wire [3:0] wstrb;
  wire arready=schedule[0],awready=schedule[1],wready=schedule[2];
  wire [1:0] rresp=0,bresp=0;
  reg reading=0,waiting=0;
  reg [1:0] beat=0;
  reg [6:0] base=0,wkey=0;
  reg [31:0] ram;
  wire rvalid=reading && schedule[3],rlast=(beat==3),bvalid=waiting && schedule[4];
  wire [31:0] rdata=(base+beat==45)?ram:0;
  joint_link #(.LINE(4)) dut(.*);
  wire [31:0] expected;
  wire mismatch;
  observer prop(clk,rstn,!rstn,7'd45,initial_word,valid && addr==180,ready,addr,wd,wm,data,expected,mismatch);
  always @(posedge clk) if (awvalid) delayed<=1;
  wire second=valid&&ready&&phase==SECOND;
  wire ar=arvalid&&arready,aw=awvalid&&awready,w=wvalid&&wready,b=bvalid&&bready;
  wire first=valid&&ready&&phase==FIRST,last=valid&&ready&&phase==RETURN;
  wire [4:0] ev={first,aw,w,b,last};
  reg [2:0] event_pos=0;
  reg [4:0] count=0; always @(posedge clk) count<=count+1;
  wire deadline=count==20;
  reg stalled=0;
  integer i;
  always @(posedge clk) begin
    rstn<=1;
    if(!rstn)ram<=initial_word;
    if(valid && ready)phase<=phase+1;
    if(ar)begin base<=araddr[8:2];reading<=1;beat<=0;end
    if(rvalid && rready)begin beat<=beat+1;if(rlast)reading<=0;end
    if(aw)wkey<=awaddr[8:2];
    if(w)begin
      waiting<=1;
      for(i=0;i<4;i=i+1) if(wkey==45 && wstrb[i])ram[8*i+:8]<=wdata[8*i+:8];
    end
    if(b)waiting<=0;
    if(|ev)event_pos<=event_pos+1;
    if(valid && ((arvalid&&!arready)||(awvalid&&!awready)||(wvalid&&!wready)||
        (reading&&!rvalid)||(waiting&&!bvalid))) stalled<=1;
  end

  always @* if(rstn) begin
    P_FAULT: assert(!fault);
    P_ONE: assert((ev & (ev-5'b1))==0);
    P_FIRST: assert(!first || (event_pos==0 && data==(warm?initial_word:0)));
    P_AW: assert(!aw || (event_pos==1 && awaddr==180));
    P_W: assert(!w || (event_pos==2 && wstrb==mask && (wdata&lanes)==(wd&lanes)));
    P_B: assert(!b || (event_pos==3 && ram==merged && valid && ready));
    P_ORDER: assert(!last || event_pos==4);
    P_SECOND: assert(!second || event_pos==5);
    P_FINISH: assert(!deadline || phase==DONE);
    C_WARM: cover(second && warm && mask!=15 && stalled && initial_word!=merged);
    C_NEIGHBOUR: cover(second && !warm && mask!=15 && stalled && initial_word!=merged);
  end
endmodule
