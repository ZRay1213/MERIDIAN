###############################################################################
# Created by write_sdc
###############################################################################
current_design chipyard_smallboom_alu_slice
###############################################################################
# Timing Constraints
###############################################################################
create_clock -name clock -period 10.0000 [get_ports {clock}]
set_propagated_clock [get_clocks {clock}]
set_input_delay 1.0000 -clock [get_clocks {clock}] -add_delay [get_ports {a[0]}]
set_input_delay 1.0000 -clock [get_clocks {clock}] -add_delay [get_ports {a[1]}]
set_input_delay 1.0000 -clock [get_clocks {clock}] -add_delay [get_ports {a[2]}]
set_input_delay 1.0000 -clock [get_clocks {clock}] -add_delay [get_ports {a[3]}]
set_input_delay 1.0000 -clock [get_clocks {clock}] -add_delay [get_ports {a[4]}]
set_input_delay 1.0000 -clock [get_clocks {clock}] -add_delay [get_ports {a[5]}]
set_input_delay 1.0000 -clock [get_clocks {clock}] -add_delay [get_ports {a[6]}]
set_input_delay 1.0000 -clock [get_clocks {clock}] -add_delay [get_ports {a[7]}]
set_input_delay 1.0000 -clock [get_clocks {clock}] -add_delay [get_ports {b[0]}]
set_input_delay 1.0000 -clock [get_clocks {clock}] -add_delay [get_ports {b[1]}]
set_input_delay 1.0000 -clock [get_clocks {clock}] -add_delay [get_ports {b[2]}]
set_input_delay 1.0000 -clock [get_clocks {clock}] -add_delay [get_ports {b[3]}]
set_input_delay 1.0000 -clock [get_clocks {clock}] -add_delay [get_ports {b[4]}]
set_input_delay 1.0000 -clock [get_clocks {clock}] -add_delay [get_ports {b[5]}]
set_input_delay 1.0000 -clock [get_clocks {clock}] -add_delay [get_ports {b[6]}]
set_input_delay 1.0000 -clock [get_clocks {clock}] -add_delay [get_ports {b[7]}]
set_input_delay 1.0000 -clock [get_clocks {clock}] -add_delay [get_ports {op[0]}]
set_input_delay 1.0000 -clock [get_clocks {clock}] -add_delay [get_ports {op[1]}]
set_input_delay 1.0000 -clock [get_clocks {clock}] -add_delay [get_ports {op[2]}]
set_input_delay 1.0000 -clock [get_clocks {clock}] -add_delay [get_ports {op[3]}]
set_input_delay 1.0000 -clock [get_clocks {clock}] -add_delay [get_ports {reset}]
set_input_delay 1.0000 -clock [get_clocks {clock}] -add_delay [get_ports {valid}]
set_output_delay 1.0000 -clock [get_clocks {clock}] -add_delay [get_ports {result[0]}]
set_output_delay 1.0000 -clock [get_clocks {clock}] -add_delay [get_ports {result[1]}]
set_output_delay 1.0000 -clock [get_clocks {clock}] -add_delay [get_ports {result[2]}]
set_output_delay 1.0000 -clock [get_clocks {clock}] -add_delay [get_ports {result[3]}]
set_output_delay 1.0000 -clock [get_clocks {clock}] -add_delay [get_ports {result[4]}]
set_output_delay 1.0000 -clock [get_clocks {clock}] -add_delay [get_ports {result[5]}]
set_output_delay 1.0000 -clock [get_clocks {clock}] -add_delay [get_ports {result[6]}]
set_output_delay 1.0000 -clock [get_clocks {clock}] -add_delay [get_ports {result[7]}]
set_output_delay 1.0000 -clock [get_clocks {clock}] -add_delay [get_ports {result_valid}]
set_false_path\
    -from [get_ports {reset}]
###############################################################################
# Environment
###############################################################################
###############################################################################
# Design Rules
###############################################################################
