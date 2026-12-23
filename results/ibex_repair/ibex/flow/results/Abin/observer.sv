module observer(input clk,rstn,load,input [6:0] index,input [31:0] word,
 input req,ack,input [31:0] addr,wd,input [3:0] wm,input [31:0] data,output [31:0] expected,output error);
 reg [1:0] mode[0:127];
 reg [31:0] ram[0:127],view[0:127];
 wire [6:0] k=addr[8:2];
 reg take;reg [1:0] future;
 always @* begin
   take=0;future=0;
   case(mode[k])
    0: begin take=0; future=(wm==0)?0:(wm==15)?0:0; end
   endcase
 end
 assign expected=take?view[k]:ram[k];
 wire compare=rstn && req && ack && wm==0;
 assign error=compare && (expected!=data);
 integer j;
 always @(posedge clk)begin
  if(!rstn && load)begin mode[index]<=0;ram[index]<=word;end
  if(rstn && req && ack)begin
    mode[k]<=future;
    if(wm==0)view[k]<=expected;
    for(j=0;j<4;j=j+1)if(wm[j])ram[k][8*j+:8]<=wd[8*j+:8];
  end
 end
 always @(posedge clk)if(compare)begin
   P_READ: assert(!error) else $display("P_READ mismatch %08h %08h",data,expected);
 end
endmodule
