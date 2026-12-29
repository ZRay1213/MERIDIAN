current_design chipyard_smallboom_alu_slice
create_clock -name clock -period 10 [get_ports clock]
set_input_delay 1.0 -clock clock [all_inputs]
set_output_delay 1.0 -clock clock [all_outputs]
set_false_path -from [get_ports reset]
