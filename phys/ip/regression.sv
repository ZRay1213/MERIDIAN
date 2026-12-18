module tb;
 reg clk=0,rstn=0,load=0;
 reg [6:0] index; reg [31:0] word;
 wire trap,done;wire [31:0] result;
 meridian_soc dut(.*);
 reg [31:0] memory[0:4095];
 integer j,i,t;
 always #5 clk=~clk;
 initial begin
  $readmemh("images.hex",memory);
  for(j=0;j<32;j=j+1)begin
   for(i=0;i<128;i=i+1)begin
    @(negedge clk);rstn=0;load=1;index=i;word=memory[128*j+i];
   end
   @(negedge clk);rstn=1;load=0;index=0;word=0;t=0;
   begin: wait_commit
   while(1)begin
    @(posedge clk);t=t+1;
    if(trap!==0 || t>500)$fatal;
    if(dut.valid && dut.ready && dut.addr==180)$display("DATA %0d %0d %h %h",j,t,dut.wm,dut.data);
    if(done)begin $display("COMMIT %0d %0d %h",j,t,result); disable wait_commit;end
   end
   end
  end
  $finish;
 end
endmodule
