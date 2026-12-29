###############################################################################
# Created by write_sdc
###############################################################################
current_design blackparrot_cce_alu_slice
###############################################################################
# Timing Constraints
###############################################################################
create_clock -name clk -period 10.0000 [get_ports {clk}]
set_propagated_clock [get_clocks {clk}]
set_input_delay 1.0000 -clock [get_clocks {clk}] -add_delay [get_ports {alu_op_i[0]}]
set_input_delay 1.0000 -clock [get_clocks {clk}] -add_delay [get_ports {alu_op_i[1]}]
set_input_delay 1.0000 -clock [get_clocks {clk}] -add_delay [get_ports {alu_op_i[2]}]
set_input_delay 1.0000 -clock [get_clocks {clk}] -add_delay [get_ports {alu_op_i[3]}]
set_input_delay 1.0000 -clock [get_clocks {clk}] -add_delay [get_ports {opd_a_i[0]}]
set_input_delay 1.0000 -clock [get_clocks {clk}] -add_delay [get_ports {opd_a_i[1]}]
set_input_delay 1.0000 -clock [get_clocks {clk}] -add_delay [get_ports {opd_a_i[2]}]
set_input_delay 1.0000 -clock [get_clocks {clk}] -add_delay [get_ports {opd_a_i[3]}]
set_input_delay 1.0000 -clock [get_clocks {clk}] -add_delay [get_ports {opd_a_i[4]}]
set_input_delay 1.0000 -clock [get_clocks {clk}] -add_delay [get_ports {opd_a_i[5]}]
set_input_delay 1.0000 -clock [get_clocks {clk}] -add_delay [get_ports {opd_a_i[6]}]
set_input_delay 1.0000 -clock [get_clocks {clk}] -add_delay [get_ports {opd_a_i[7]}]
set_input_delay 1.0000 -clock [get_clocks {clk}] -add_delay [get_ports {opd_b_i[0]}]
set_input_delay 1.0000 -clock [get_clocks {clk}] -add_delay [get_ports {opd_b_i[1]}]
set_input_delay 1.0000 -clock [get_clocks {clk}] -add_delay [get_ports {opd_b_i[2]}]
set_input_delay 1.0000 -clock [get_clocks {clk}] -add_delay [get_ports {opd_b_i[3]}]
set_input_delay 1.0000 -clock [get_clocks {clk}] -add_delay [get_ports {opd_b_i[4]}]
set_input_delay 1.0000 -clock [get_clocks {clk}] -add_delay [get_ports {opd_b_i[5]}]
set_input_delay 1.0000 -clock [get_clocks {clk}] -add_delay [get_ports {opd_b_i[6]}]
set_input_delay 1.0000 -clock [get_clocks {clk}] -add_delay [get_ports {opd_b_i[7]}]
set_input_delay 1.0000 -clock [get_clocks {clk}] -add_delay [get_ports {rst_n}]
set_output_delay 1.0000 -clock [get_clocks {clk}] -add_delay [get_ports {res_o[0]}]
set_output_delay 1.0000 -clock [get_clocks {clk}] -add_delay [get_ports {res_o[1]}]
set_output_delay 1.0000 -clock [get_clocks {clk}] -add_delay [get_ports {res_o[2]}]
set_output_delay 1.0000 -clock [get_clocks {clk}] -add_delay [get_ports {res_o[3]}]
set_output_delay 1.0000 -clock [get_clocks {clk}] -add_delay [get_ports {res_o[4]}]
set_output_delay 1.0000 -clock [get_clocks {clk}] -add_delay [get_ports {res_o[5]}]
set_output_delay 1.0000 -clock [get_clocks {clk}] -add_delay [get_ports {res_o[6]}]
set_output_delay 1.0000 -clock [get_clocks {clk}] -add_delay [get_ports {res_o[7]}]
set_false_path\
    -from [get_ports {rst_n}]
###############################################################################
# Environment
###############################################################################
###############################################################################
# Design Rules
###############################################################################
