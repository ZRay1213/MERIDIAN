module tb;
 reg clk=0,rstn=0,load=0;
 reg [6:0] index; reg [31:0] word;
 wire trap,done;wire [31:0] result;
 meridian_soc dut(.*);
 reg [31:0] memory[0:7039];
 wire [31:0] expected; wire error;
 observer obs(clk,rstn,load,index,word,dut.valid,dut.ready,dut.addr,dut.wd,dut.wm,dut.data,expected,error);
 integer j,i,t,reads,mults;
 always @(posedge clk) if(!rstn)begin reads<=0;mults<=0;end
 else begin
   if(error!==0)$fatal(1,"read divergence");
   if(dut.ready && dut.valid && dut.wm==0)reads<=reads+1;
   if(dut.core.mul && dut.core.done) begin
    if(dut.core.rs1!={{24{dut.core.rs1[7]}},dut.core.rs1[7:0]} || dut.core.rs2!={{24{dut.core.rs2[7]}},dut.core.rs2[7:0]})$fatal(1,"MUL domain");
    if(dut.core.result !== (dut.core.rs1*dut.core.rs2))$fatal(1,"bad MUL");
    $display("MUL_EVENT %0d %08h %08h %08h",j,dut.core.rs1,dut.core.rs2,dut.core.result);
    mults<=mults+1;
   end
   if(done)$display("EVENTS %0d %0d %0d",j,reads,mults);
 end
 always #5 clk=~clk;
 initial begin
  $readmemh("images.hex",memory);
  for(j=0;j<55;j=j+1)begin
   for(i=0;i<128;i=i+1)begin
    @(negedge clk);rstn=0;load=1;index=i;word=memory[128*j+i];
   end
   @(negedge clk);rstn=1;load=0;index=0;word=0;t=0;
   begin: wait_commit
   while(1)begin
    @(posedge clk);t=t+1;
    if(trap!==0 || t>50000)$fatal;
    if(dut.valid && dut.ready && dut.addr==180)$display("DATA %0d %0d %h %h",j,t,dut.wm,dut.data);
    if(done)begin $display("COMMIT %0d %0d %h",j,t,result); disable wait_commit;end
   end
   end
  end
  $finish;
 end
endmodule
