proc start {step} {puts "MERIDIAN $step [clock seconds]"; flush stdout}
proc optional {cmd} {if {[catch {uplevel 1 $cmd} message]} {puts "OPTIONAL FAILED $cmd -> $message"}}
proc sta {prefix} {
 foreach {kind tag} {max setup min hold} {
   report_checks -path_delay $kind -group_path_count 10 -fields {slew cap input_pin net fanout} -digits 5 > $prefix.$tag.rpt
   report_worst_slack -$kind -digits 6
   report_tns -$kind -digits 6
 }
 report_check_types -max_slew -max_capacitance -max_fanout -violators > $prefix.limits.rpt
 report_design_area
}
start LOAD
read_lef /work/tech.lef
read_lef /work/macro.mod.lef
read_liberty /work/cells.lib
read_def /work/design.def
read_sdc /work/clock.sdc
source /work/rc.tcl
set_propagated_clock [all_clocks]
add_global_connection -net VDD -inst_pattern {.*} -pin_pattern {^VDD$} -power
add_global_connection -net VSS -inst_pattern {.*} -pin_pattern {^VSS$} -ground
start GLOBAL_CONNECT
global_connect
start CHECK_PLACEMENT}
optional {check_placement}
optional {puts "ROUTED [design_is_routed]"}
start FILL
start FILLER_PLACEMENT
optional {filler_placement {FILLCELL_X32 FILLCELL_X16 FILLCELL_X8 FILLCELL_X4 FILLCELL_X2 FILLCELL_X1}}
start GLOBAL_CONNECT
global_connect
start CHECK_PLACEMENT}
optional {check_placement}
start RCX
define_process_corner -ext_model_index 0 X
extract_parasitics -ext_model_file /work/rcx_patterns.rules
write_spef final.spef
start STA
read_spef final.spef
report_design_area
start CHECKS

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
start EXPORT
write_def final.def
start DONE
