`timescale 1ns/1ps
`ifndef TOP
`define TOP stencil
`endif
`ifndef IMPL
`define IMPL 0
`endif
module tb;
  reg clk=0, rst=1, in_valid=0;
  reg signed [7:0] pixel=0;
  wire out_valid;
  wire signed [31:0] result;
  `TOP dut(.clk(clk), .rst(rst), .in_valid(in_valid), .pixel(pixel), .out_valid(out_valid), .result(result));

  integer vectors, rc, rv, iv, p, ov, z, n=0, pass=0, nsave=0, first=109;
  reg [4095:0] input_file, vcd;
  integer enabled;
  initial begin
    if (!$value$plusargs("VECTORS=%s",input_file)) $fatal(1,"Please supply +VECTORS=file.txt");
    enabled=$value$plusargs("VCD=%s",vcd);
    if (!$value$plusargs("START=%d",first)) first=109;
    vectors=$fopen(input_file,"r");
    if (vectors==0) $fatal(1,"Cannot open vectors");
    while(!$feof(vectors)) begin
      rc=$fscanf(vectors,"%d %d %d %d %d\n",rv,iv,p,ov,z);
      if (rc!=5) $fatal(1,"Malformed vector at cycle %0d",n+1);
      rst=rv; in_valid=iv; pixel=p;
      if (enabled && n==first) begin
        $dumpfile(vcd);
        $dumpvars(0,dut);
      end
      #2.5 clk=1;
      #2;
      if (out_valid !== ov[0] || (ov && result !== z))
        $fatal(1,"Mismatch edge %0d, expected valid=%d y=%d got valid=%b y=%d",n+1,ov,z,out_valid,result);
      n=n+1;
      if (ov) begin
        pass=pass+1;
        if(n>first) nsave=nsave+1;
      end
      #0.5 clk=0;
    end
    $fclose(vectors);
    if(n==0 || pass==0 || (enabled && n<=first)) $fatal(1,"No coverage");
    $display("PASS ticks=%0d valid=%0d after_warmup=%0d",n,pass,nsave);
    $finish;
  end
endmodule
