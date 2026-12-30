// MERIDIAN fallback implementations for firtool seq-mem replacement stubs
// These are inferred RTL arrays for gate-flow bring-up. They are not SRAM macros.
module cc_dir_ext(
  input [9:0] RW0_addr,
  input RW0_en,
  input RW0_clk,
  input RW0_wmode,
  input [135:0] RW0_wdata,
  output reg [135:0] RW0_rdata,
  input [7:0] RW0_wmask
);
  reg [135:0] mem [0:1023];
  integer i;
  always @(posedge RW0_clk) begin
    if (RW0_en) begin
      if (RW0_wmode) begin
        for (i=0; i<8; i=i+1) if (RW0_wmask[i]) mem[RW0_addr][i*17 +: 17] <= RW0_wdata[i*17 +: 17];
      end else RW0_rdata <= mem[RW0_addr];
    end
  end
endmodule

module cc_banks_0_ext(
  input [13:0] RW0_addr,
  input RW0_en,
  input RW0_clk,
  input RW0_wmode,
  input [63:0] RW0_wdata,
  output reg [63:0] RW0_rdata
);
  reg [63:0] mem [0:16383];
  integer i;
  always @(posedge RW0_clk) begin
    if (RW0_en) begin
      if (RW0_wmode) begin
        mem[RW0_addr] <= RW0_wdata;
      end else RW0_rdata <= mem[RW0_addr];
    end
  end
endmodule

module tag_array_ext(
  input [5:0] RW0_addr,
  input RW0_en,
  input RW0_clk,
  input RW0_wmode,
  input [87:0] RW0_wdata,
  output reg [87:0] RW0_rdata,
  input [3:0] RW0_wmask
);
  reg [87:0] mem [0:63];
  integer i;
  always @(posedge RW0_clk) begin
    if (RW0_en) begin
      if (RW0_wmode) begin
        for (i=0; i<4; i=i+1) if (RW0_wmask[i]) mem[RW0_addr][i*22 +: 22] <= RW0_wdata[i*22 +: 22];
      end else RW0_rdata <= mem[RW0_addr];
    end
  end
endmodule

module array_0_0_ext(
  input [8:0] R0_addr,
  input R0_en,
  input R0_clk,
  output reg [63:0] R0_data,
  input [8:0] W0_addr,
  input W0_en,
  input W0_clk,
  input [63:0] W0_data
);
  reg [63:0] mem [0:511];
  integer i;
  always @(posedge R0_clk) begin if (R0_en) R0_data <= mem[R0_addr]; end
  always @(posedge W0_clk) begin if (W0_en) begin
    mem[W0_addr] <= W0_data;
  end end
endmodule

module tag_array_0_ext(
  input [5:0] RW0_addr,
  input RW0_en,
  input RW0_clk,
  input RW0_wmode,
  input [79:0] RW0_wdata,
  output reg [79:0] RW0_rdata,
  input [3:0] RW0_wmask
);
  reg [79:0] mem [0:63];
  integer i;
  always @(posedge RW0_clk) begin
    if (RW0_en) begin
      if (RW0_wmode) begin
        for (i=0; i<4; i=i+1) if (RW0_wmask[i]) mem[RW0_addr][i*20 +: 20] <= RW0_wdata[i*20 +: 20];
      end else RW0_rdata <= mem[RW0_addr];
    end
  end
endmodule

module dataArrayWay_0_ext(
  input [8:0] RW0_addr,
  input RW0_en,
  input RW0_clk,
  input RW0_wmode,
  input [63:0] RW0_wdata,
  output reg [63:0] RW0_rdata
);
  reg [63:0] mem [0:511];
  integer i;
  always @(posedge RW0_clk) begin
    if (RW0_en) begin
      if (RW0_wmode) begin
        mem[RW0_addr] <= RW0_wdata;
      end else RW0_rdata <= mem[RW0_addr];
    end
  end
endmodule

module hi_us_ext(
  input [6:0] R0_addr,
  input R0_en,
  input R0_clk,
  output reg [3:0] R0_data,
  input [6:0] W0_addr,
  input W0_en,
  input W0_clk,
  input [3:0] W0_data,
  input [3:0] W0_mask
);
  reg [3:0] mem [0:127];
  integer i;
  always @(posedge R0_clk) begin if (R0_en) R0_data <= mem[R0_addr]; end
  always @(posedge W0_clk) begin if (W0_en) begin
    for (i=0; i<4; i=i+1) if (W0_mask[i]) mem[W0_addr][i*1 +: 1] <= W0_data[i*1 +: 1];
  end end
endmodule

module table_ext(
  input [6:0] R0_addr,
  input R0_en,
  input R0_clk,
  output reg [43:0] R0_data,
  input [6:0] W0_addr,
  input W0_en,
  input W0_clk,
  input [43:0] W0_data,
  input [3:0] W0_mask
);
  reg [43:0] mem [0:127];
  integer i;
  always @(posedge R0_clk) begin if (R0_en) R0_data <= mem[R0_addr]; end
  always @(posedge W0_clk) begin if (W0_en) begin
    for (i=0; i<4; i=i+1) if (W0_mask[i]) mem[W0_addr][i*11 +: 11] <= W0_data[i*11 +: 11];
  end end
endmodule

module hi_us_0_ext(
  input [7:0] R0_addr,
  input R0_en,
  input R0_clk,
  output reg [3:0] R0_data,
  input [7:0] W0_addr,
  input W0_en,
  input W0_clk,
  input [3:0] W0_data,
  input [3:0] W0_mask
);
  reg [3:0] mem [0:255];
  integer i;
  always @(posedge R0_clk) begin if (R0_en) R0_data <= mem[R0_addr]; end
  always @(posedge W0_clk) begin if (W0_en) begin
    for (i=0; i<4; i=i+1) if (W0_mask[i]) mem[W0_addr][i*1 +: 1] <= W0_data[i*1 +: 1];
  end end
endmodule

module table_0_ext(
  input [7:0] R0_addr,
  input R0_en,
  input R0_clk,
  output reg [47:0] R0_data,
  input [7:0] W0_addr,
  input W0_en,
  input W0_clk,
  input [47:0] W0_data,
  input [3:0] W0_mask
);
  reg [47:0] mem [0:255];
  integer i;
  always @(posedge R0_clk) begin if (R0_en) R0_data <= mem[R0_addr]; end
  always @(posedge W0_clk) begin if (W0_en) begin
    for (i=0; i<4; i=i+1) if (W0_mask[i]) mem[W0_addr][i*12 +: 12] <= W0_data[i*12 +: 12];
  end end
endmodule

module table_1_ext(
  input [6:0] R0_addr,
  input R0_en,
  input R0_clk,
  output reg [51:0] R0_data,
  input [6:0] W0_addr,
  input W0_en,
  input W0_clk,
  input [51:0] W0_data,
  input [3:0] W0_mask
);
  reg [51:0] mem [0:127];
  integer i;
  always @(posedge R0_clk) begin if (R0_en) R0_data <= mem[R0_addr]; end
  always @(posedge W0_clk) begin if (W0_en) begin
    for (i=0; i<4; i=i+1) if (W0_mask[i]) mem[W0_addr][i*13 +: 13] <= W0_data[i*13 +: 13];
  end end
endmodule

module meta_0_ext(
  input [6:0] R0_addr,
  input R0_en,
  input R0_clk,
  output reg [123:0] R0_data,
  input [6:0] W0_addr,
  input W0_en,
  input W0_clk,
  input [123:0] W0_data,
  input [3:0] W0_mask
);
  reg [123:0] mem [0:127];
  integer i;
  always @(posedge R0_clk) begin if (R0_en) R0_data <= mem[R0_addr]; end
  always @(posedge W0_clk) begin if (W0_en) begin
    for (i=0; i<4; i=i+1) if (W0_mask[i]) mem[W0_addr][i*31 +: 31] <= W0_data[i*31 +: 31];
  end end
endmodule

module btb_0_ext(
  input [6:0] R0_addr,
  input R0_en,
  input R0_clk,
  output reg [55:0] R0_data,
  input [6:0] W0_addr,
  input W0_en,
  input W0_clk,
  input [55:0] W0_data,
  input [3:0] W0_mask
);
  reg [55:0] mem [0:127];
  integer i;
  always @(posedge R0_clk) begin if (R0_en) R0_data <= mem[R0_addr]; end
  always @(posedge W0_clk) begin if (W0_en) begin
    for (i=0; i<4; i=i+1) if (W0_mask[i]) mem[W0_addr][i*14 +: 14] <= W0_data[i*14 +: 14];
  end end
endmodule

module ebtb_ext(
  input [6:0] R0_addr,
  input R0_en,
  input R0_clk,
  output reg [39:0] R0_data,
  input [6:0] W0_addr,
  input W0_en,
  input W0_clk,
  input [39:0] W0_data
);
  reg [39:0] mem [0:127];
  integer i;
  always @(posedge R0_clk) begin if (R0_en) R0_data <= mem[R0_addr]; end
  always @(posedge W0_clk) begin if (W0_en) begin
    mem[W0_addr] <= W0_data;
  end end
endmodule

module data_ext(
  input [10:0] R0_addr,
  input R0_en,
  input R0_clk,
  output reg [7:0] R0_data,
  input [10:0] W0_addr,
  input W0_en,
  input W0_clk,
  input [7:0] W0_data,
  input [3:0] W0_mask
);
  reg [7:0] mem [0:2047];
  integer i;
  always @(posedge R0_clk) begin if (R0_en) R0_data <= mem[R0_addr]; end
  always @(posedge W0_clk) begin if (W0_en) begin
    for (i=0; i<4; i=i+1) if (W0_mask[i]) mem[W0_addr][i*2 +: 2] <= W0_data[i*2 +: 2];
  end end
endmodule

module meta_ext(
  input [3:0] R0_addr,
  input R0_en,
  input R0_clk,
  output reg [119:0] R0_data,
  input [3:0] W0_addr,
  input W0_en,
  input W0_clk,
  input [119:0] W0_data
);
  reg [119:0] mem [0:15];
  integer i;
  always @(posedge R0_clk) begin if (R0_en) R0_data <= mem[R0_addr]; end
  always @(posedge W0_clk) begin if (W0_en) begin
    mem[W0_addr] <= W0_data;
  end end
endmodule

module ghist_0_ext(
  input [3:0] R0_addr,
  input R0_en,
  input R0_clk,
  output reg [71:0] R0_data,
  input [3:0] W0_addr,
  input W0_en,
  input W0_clk,
  input [71:0] W0_data
);
  reg [71:0] mem [0:15];
  integer i;
  always @(posedge R0_clk) begin if (R0_en) R0_data <= mem[R0_addr]; end
  always @(posedge W0_clk) begin if (W0_en) begin
    mem[W0_addr] <= W0_data;
  end end
endmodule

module rob_debug_inst_mem_ext(
  input [4:0] R0_addr,
  input R0_en,
  input R0_clk,
  output reg [31:0] R0_data,
  input [4:0] W0_addr,
  input W0_en,
  input W0_clk,
  input [31:0] W0_data
);
  reg [31:0] mem [0:31];
  integer i;
  always @(posedge R0_clk) begin if (R0_en) R0_data <= mem[R0_addr]; end
  always @(posedge W0_clk) begin if (W0_en) begin
    mem[W0_addr] <= W0_data;
  end end
endmodule

module l2_tlb_ram_ext(
  input [8:0] RW0_addr,
  input RW0_en,
  input RW0_clk,
  input RW0_wmode,
  input [44:0] RW0_wdata,
  output reg [44:0] RW0_rdata
);
  reg [44:0] mem [0:511];
  integer i;
  always @(posedge RW0_clk) begin
    if (RW0_en) begin
      if (RW0_wmode) begin
        mem[RW0_addr] <= RW0_wdata;
      end else RW0_rdata <= mem[RW0_addr];
    end
  end
endmodule

module mem_ext(
  input [12:0] RW0_addr,
  input RW0_en,
  input RW0_clk,
  input RW0_wmode,
  input [63:0] RW0_wdata,
  output reg [63:0] RW0_rdata,
  input [7:0] RW0_wmask
);
  reg [63:0] mem [0:8191];
  integer i;
  always @(posedge RW0_clk) begin
    if (RW0_en) begin
      if (RW0_wmode) begin
        for (i=0; i<8; i=i+1) if (RW0_wmask[i]) mem[RW0_addr][i*8 +: 8] <= RW0_wdata[i*8 +: 8];
      end else RW0_rdata <= mem[RW0_addr];
    end
  end
endmodule
