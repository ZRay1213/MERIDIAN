// Real Sky130 OpenRAM macro wrappers for the Meridian SmallBoom backend run.
//
// The wrappers preserve the firtool memory interfaces used by Chipyard and
// tile the 64x256 1RW1R macro across larger memories. The macro itself is
// supplied by the Sky130 LEF, Liberty, GDS and LVS CDL files in OpenROAD-flow-
// scripts. Small control memories remain inferred RTL in the companion model.

(* blackbox *)
module sky130_sram_1rw1r_64x256_8(
  input  [63:0] din0,
  input  [7:0]  addr0,
  input  [7:0]  addr1,
  input         csb0,
  input         csb1,
  input         web0,
  input         clk0,
  input         clk1,
  input  [7:0]  wmask0,
  output [63:0] dout0,
  output [63:0] dout1
);
endmodule

module meridian_sram_64x256_rw(
  input         clk,
  input         en,
  input         wmode,
  input  [7:0]  addr,
  input  [63:0] wdata,
  input  [7:0]  wmask,
  output [63:0] rdata
);
  sky130_sram_1rw1r_64x256_8 u_mem(
    .din0(wdata), .addr0(addr), .addr1(8'b0),
    .csb0(~en), .csb1(1'b1), .web0(~wmode),
    .clk0(clk), .clk1(clk), .wmask0(wmask),
    .dout0(rdata), .dout1()
  );
endmodule

module meridian_sram_64x256_1r1w(
  input         rclk,
  input         ren,
  input  [7:0]  raddr,
  output [63:0] rdata,
  input         wclk,
  input         wen,
  input  [7:0]  waddr,
  input  [63:0] wdata,
  input  [7:0]  wmask
);
  sky130_sram_1rw1r_64x256_8 u_mem(
    .din0(wdata), .addr0(waddr), .addr1(raddr),
    .csb0(~wen), .csb1(~ren), .web0(1'b0),
    .clk0(wclk), .clk1(rclk), .wmask0(wmask),
    .dout0(), .dout1(rdata)
  );
endmodule

// 512 x 64 single-port memories. The four generated data-array types share
// the same physical organization.
module meridian_512x64_rw(
  input         clk,
  input         en,
  input         wmode,
  input  [8:0]  addr,
  input  [63:0] wdata,
  output [63:0] rdata
);
  wire [63:0] d0, d1;
  meridian_sram_64x256_rw lo(
    .clk(clk), .en(en && !addr[8]), .wmode(wmode), .addr(addr[7:0]),
    .wdata(wdata), .wmask(8'hff), .rdata(d0));
  meridian_sram_64x256_rw hi(
    .clk(clk), .en(en && addr[8]), .wmode(wmode), .addr(addr[7:0]),
    .wdata(wdata), .wmask(8'hff), .rdata(d1));
  assign rdata = addr[8] ? d1 : d0;
endmodule

module meridian_512x64_1r1w(
  input         rclk,
  input         ren,
  input  [8:0]  raddr,
  output [63:0] rdata,
  input         wclk,
  input         wen,
  input  [8:0]  waddr,
  input  [63:0] wdata
);
  wire [63:0] d0, d1;
  meridian_sram_64x256_1r1w lo(
    .rclk(rclk), .ren(ren && !raddr[8]), .raddr(raddr[7:0]), .rdata(d0),
    .wclk(wclk), .wen(wen && !waddr[8]), .waddr(waddr[7:0]),
    .wdata(wdata), .wmask(8'hff));
  meridian_sram_64x256_1r1w hi(
    .rclk(rclk), .ren(ren && raddr[8]), .raddr(raddr[7:0]), .rdata(d1),
    .wclk(wclk), .wen(wen && waddr[8]), .waddr(waddr[7:0]),
    .wdata(wdata), .wmask(8'hff));
  assign rdata = raddr[8] ? d1 : d0;
endmodule

module array_0_0_ext(
  input [8:0] R0_addr, input R0_en, input R0_clk, output [63:0] R0_data,
  input [8:0] W0_addr, input W0_en, input W0_clk, input [63:0] W0_data
);
  meridian_512x64_1r1w u(.rclk(R0_clk), .ren(R0_en), .raddr(R0_addr),
    .rdata(R0_data), .wclk(W0_clk), .wen(W0_en), .waddr(W0_addr), .wdata(W0_data));
endmodule

module array_1_0_ext(
  input [8:0] R0_addr, input R0_en, input R0_clk, output [63:0] R0_data,
  input [8:0] W0_addr, input W0_en, input W0_clk, input [63:0] W0_data
);
  meridian_512x64_1r1w u(.rclk(R0_clk), .ren(R0_en), .raddr(R0_addr),
    .rdata(R0_data), .wclk(W0_clk), .wen(W0_en), .waddr(W0_addr), .wdata(W0_data));
endmodule

module array_2_0_ext(
  input [8:0] R0_addr, input R0_en, input R0_clk, output [63:0] R0_data,
  input [8:0] W0_addr, input W0_en, input W0_clk, input [63:0] W0_data
);
  meridian_512x64_1r1w u(.rclk(R0_clk), .ren(R0_en), .raddr(R0_addr),
    .rdata(R0_data), .wclk(W0_clk), .wen(W0_en), .waddr(W0_addr), .wdata(W0_data));
endmodule

module array_3_0_ext(
  input [8:0] R0_addr, input R0_en, input R0_clk, output [63:0] R0_data,
  input [8:0] W0_addr, input W0_en, input W0_clk, input [63:0] W0_data
);
  meridian_512x64_1r1w u(.rclk(R0_clk), .ren(R0_en), .raddr(R0_addr),
    .rdata(R0_data), .wclk(W0_clk), .wen(W0_en), .waddr(W0_addr), .wdata(W0_data));
endmodule

module dataArrayWay_0_ext(input [8:0] RW0_addr, input RW0_en, input RW0_clk,
  input RW0_wmode, input [63:0] RW0_wdata, output [63:0] RW0_rdata);
  meridian_512x64_rw u(.clk(RW0_clk), .en(RW0_en), .wmode(RW0_wmode),
    .addr(RW0_addr), .wdata(RW0_wdata), .rdata(RW0_rdata));
endmodule
module dataArrayWay_1_ext(input [8:0] RW0_addr, input RW0_en, input RW0_clk,
  input RW0_wmode, input [63:0] RW0_wdata, output [63:0] RW0_rdata);
  meridian_512x64_rw u(.clk(RW0_clk), .en(RW0_en), .wmode(RW0_wmode),
    .addr(RW0_addr), .wdata(RW0_wdata), .rdata(RW0_rdata));
endmodule
module dataArrayWay_2_ext(input [8:0] RW0_addr, input RW0_en, input RW0_clk,
  input RW0_wmode, input [63:0] RW0_wdata, output [63:0] RW0_rdata);
  meridian_512x64_rw u(.clk(RW0_clk), .en(RW0_en), .wmode(RW0_wmode),
    .addr(RW0_addr), .wdata(RW0_wdata), .rdata(RW0_rdata));
endmodule
module dataArrayWay_3_ext(input [8:0] RW0_addr, input RW0_en, input RW0_clk,
  input RW0_wmode, input [63:0] RW0_wdata, output [63:0] RW0_rdata);
  meridian_512x64_rw u(.clk(RW0_clk), .en(RW0_en), .wmode(RW0_wmode),
    .addr(RW0_addr), .wdata(RW0_wdata), .rdata(RW0_rdata));
endmodule

// A 4096 x 64 memory is tiled into sixteen 64x256 macros. The top two bits
// of the firtool address are unused for the reduced 64 KiB L2 configuration.
module meridian_4096x64_rw(
  input clk, input en, input wmode, input [13:0] addr,
  input [63:0] wdata, output reg [63:0] rdata
);
  wire [1023:0] douts;
  genvar i;
  generate for (i = 0; i < 16; i = i + 1) begin : g
    meridian_sram_64x256_rw u(.clk(clk), .en(en && (addr[11:8] == i)),
      .wmode(wmode), .addr(addr[7:0]), .wdata(wdata), .wmask(8'hff),
      .rdata(douts[i*64 +: 64]));
  end endgenerate
  always @* begin
    rdata = 64'b0;
    if (addr[11:8] < 16) rdata = douts[addr[11:8]*64 +: 64];
  end
endmodule

module cc_banks_0_ext(input [13:0] RW0_addr, input RW0_en, input RW0_clk,
  input RW0_wmode, input [63:0] RW0_wdata, output [63:0] RW0_rdata);
  meridian_4096x64_rw u(.clk(RW0_clk), .en(RW0_en), .wmode(RW0_wmode),
    .addr(RW0_addr), .wdata(RW0_wdata), .rdata(RW0_rdata));
endmodule
module cc_banks_1_ext(input [13:0] RW0_addr, input RW0_en, input RW0_clk,
  input RW0_wmode, input [63:0] RW0_wdata, output [63:0] RW0_rdata);
  meridian_4096x64_rw u(.clk(RW0_clk), .en(RW0_en), .wmode(RW0_wmode),
    .addr(RW0_addr), .wdata(RW0_wdata), .rdata(RW0_rdata));
endmodule
module cc_banks_2_ext(input [13:0] RW0_addr, input RW0_en, input RW0_clk,
  input RW0_wmode, input [63:0] RW0_wdata, output [63:0] RW0_rdata);
  meridian_4096x64_rw u(.clk(RW0_clk), .en(RW0_en), .wmode(RW0_wmode),
    .addr(RW0_addr), .wdata(RW0_wdata), .rdata(RW0_rdata));
endmodule
module cc_banks_3_ext(input [13:0] RW0_addr, input RW0_en, input RW0_clk,
  input RW0_wmode, input [63:0] RW0_wdata, output [63:0] RW0_rdata);
  meridian_4096x64_rw u(.clk(RW0_clk), .en(RW0_en), .wmode(RW0_wmode),
    .addr(RW0_addr), .wdata(RW0_wdata), .rdata(RW0_rdata));
endmodule

// The reduced configuration's 8192-word scratchpad uses thirty-two macros.
module meridian_8192x64_rw(
  input clk, input en, input wmode, input [12:0] addr,
  input [63:0] wdata, input [7:0] wmask, output reg [63:0] rdata
);
  wire [2047:0] douts;
  genvar i;
  generate for (i = 0; i < 32; i = i + 1) begin : g
    meridian_sram_64x256_rw u(.clk(clk), .en(en && (addr[12:8] == i)),
      .wmode(wmode), .addr(addr[7:0]), .wdata(wdata), .wmask(wmask),
      .rdata(douts[i*64 +: 64]));
  end endgenerate
  always @* begin
    rdata = 64'b0;
    if (addr[12:8] < 32) rdata = douts[addr[12:8]*64 +: 64];
  end
endmodule

module mem_ext(input [12:0] RW0_addr, input RW0_en, input RW0_clk,
  input RW0_wmode, input [63:0] RW0_wdata, output [63:0] RW0_rdata,
  input [7:0] RW0_wmask);
  meridian_8192x64_rw u(.clk(RW0_clk), .en(RW0_en), .wmode(RW0_wmode),
    .addr(RW0_addr), .wdata(RW0_wdata), .wmask(RW0_wmask), .rdata(RW0_rdata));
endmodule
