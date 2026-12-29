create_clock -name clk -period 2.0 [get_ports clk]
set_input_delay -clock clk 0.2 [get_ports {rst_n opd_a_i[*] opd_b_i[*] alu_op_i[*]}]
set_output_delay -clock clk 1.8 [get_ports {res_o[*]}]
