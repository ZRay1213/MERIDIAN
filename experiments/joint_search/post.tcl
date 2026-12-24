read_liberty $::env(PLATFORM)/cells.lib
read_db final.odb
read_sdc clock.sdc
set_propagated_clock [all_clocks]
read_spef final.spef
report_parasitic_annotation -report_unannotated > annotation.rpt
check_setup -verbose > check_setup.rpt
foreach t {max min} {
 report_worst_slack -$t -digits 6
 report_tns -$t -digits 6
 report_checks -path_delay $t -group_path_count 15 -digits 6 -fields {cap slew net fanout input_pin} > $t.rpt
}
report_clock_min_period
report_clock_min_period -include_port_paths
report_check_types -max_slew -max_capacitance -max_fanout -violators -digits 5 > limits.rpt
report_checks -from [all_registers -output_pins] -to [all_registers -data_pins] -path_delay max -digits 6 -fields {cap slew net fanout input_pin} > reg.rpt
report_checks -from [all_inputs -no_clock] -to [all_registers -data_pins] -path_delay max -digits 6 -fields {cap slew net fanout input_pin} > in.rpt
report_checks -to [all_outputs] -path_delay max -digits 6 -fields {cap slew net fanout input_pin} > out.rpt
read_vcd -scope tb/dut measured.vcd
report_activity_annotation -report_unannotated > activity.rpt
report_power -digits 8 > power.rpt
puts "POST_OK"
