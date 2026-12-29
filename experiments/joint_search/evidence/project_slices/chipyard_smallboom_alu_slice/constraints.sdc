create_clock -name clock -period 2.0 [get_ports clock]
set_input_delay -clock clock 0.2 [get_ports {reset valid op[*] a[*] b[*]}]
set_output_delay -clock clock 1.8 [get_ports {result_valid result[*]}]
