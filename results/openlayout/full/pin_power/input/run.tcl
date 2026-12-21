read_liberty /work/cells.lib
read_db /work/final.odb
read_sdc /work/clock.sdc
set_propagated_clock [all_clocks]
read_spef /work/final.spef
report_parasitic_annotation -report_unannotated > annotation.rpt
check_setup -verbose > check_setup.rpt
foreach kind {min max} {
  report_worst_slack -$kind -digits 6
  report_tns -$kind -digits 6
  report_checks -path_delay $kind -group_path_count 10 -digits 5 -fields {cap slew net fanout input_pin} > $kind.rpt
}
if {[file exists /work/post.saif]} {
  read_saif -scope dut /work/post.saif
  report_activity_annotation -report_unannotated > activity.rpt
  report_power -digits 6 > workload.rpt
}
report_check_types -max_slew -max_capacitance -max_fanout -violators -digits 6 > pinpoint.rpt
puts "REPLAY_OK"
