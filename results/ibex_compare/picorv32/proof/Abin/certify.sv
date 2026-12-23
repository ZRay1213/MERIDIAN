module certify(input [1:0] q, input [3:0] wm,output wrong);
 function automatic [0:0] nxt(input [0:0] s,input [3:0] m);
 begin
   nxt[0]=1'b0;
 end
endfunction
function automatic pick(input [0:0] s);
 begin pick=1'b0;end
endfunction

  reg take;reg [1:0] future;
 always @* begin
   take=0;future=0;
   case(q)
    0: begin take=0; future=(wm==0)?0:(wm==15)?0:0; end
   endcase
 end

 reg [0:0] enc;
 reg [1:0] exp_read,exp_part,exp_full;
 reg sel;
 always @* begin
   enc=0;sel=0;exp_read=0;exp_part=0;exp_full=0;
   case(q)
   0: begin enc=0; sel=0; exp_read=0; exp_part=0; exp_full=0;end
   endcase
 end
 wire [1:0] ref_next=!(|wm)?exp_read:(&wm)?exp_full:exp_part;
 wire [0:0] enc_next=(ref_next);
 wire [0:0] encoded=enc;
 assign wrong=(q<1) && ((1'd0!=enc_next) || (1'b0!=sel) ||
      (take!=sel) || (future!=ref_next));
endmodule
