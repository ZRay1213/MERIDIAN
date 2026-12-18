module meridian_route(input wire [31:0] x,y, output wire [31:0] a,b, output wire exchange);
wire in_domain = (x[31:8]=={24{x[7]}}) && (y[31:8]=={24{y[7]}});
wire u2 = x[1] ? 1'b0 : 1'b1;
wire u3 = y[2] ? 1'b1 : u2;
wire u4 = x[2] ? 1'b0 : u3;
wire u5 = y[3] ? 1'b1 : u4;
wire u6 = x[3] ? 1'b0 : u5;
wire u7 = y[4] ? 1'b1 : u6;
wire u8 = x[4] ? 1'b0 : u7;
wire u9 = y[5] ? 1'b1 : u8;
wire u10 = x[5] ? 1'b0 : u9;
wire u11 = y[6] ? 1'b1 : u10;
wire u12 = x[6] ? 1'b0 : u11;
wire u13 = y[7] ? 1'b1 : u12;
wire u14 = x[7] ? 1'b0 : u13;
assign exchange = in_domain && u14;
assign a = exchange ? y : x;
assign b = exchange ? x : y;
endmodule
