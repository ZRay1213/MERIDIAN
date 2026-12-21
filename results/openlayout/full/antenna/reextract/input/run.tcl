set util 42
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
read_def /work/final.def
read_sdc /work/clock.sdc
source /work/rc.tcl
set_propagated_clock [all_clocks]
check_placement
write_cdl -masters {/work/nangate.cdl} final.cdl
check_antennas -report_file antennas.rpt
check_power_grid -net VDD
check_power_grid -net VSS
start RCX
define_process_corner -ext_model_index 0 X
extract_parasitics -ext_model_file /work/rcx_patterns.rules
write_spef final.spef
start STA
read_spef final.spef
report_parasitic_annotation -report_unannotated > annotation.rpt
sta post
write_db final.odb
start DONE
