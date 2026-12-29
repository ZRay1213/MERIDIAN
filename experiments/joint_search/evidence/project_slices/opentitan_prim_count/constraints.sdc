create_clock -name clk_i -period 2.0 [get_ports clk_i]
set_input_delay -clock clk_i 0.2 [get_ports {rst_ni clr_i set_i set_cnt_i[*] incr_en_i decr_en_i step_i[*] commit_i}]
set_output_delay -clock clk_i 1.8 [get_ports {cnt_o[*] cnt_after_commit_o[*] err_o}]
