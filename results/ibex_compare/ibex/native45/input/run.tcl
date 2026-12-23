set util 42
set_thread_count 4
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
read_verilog /work/top.v
link_design meridian_soc
read_sdc /work/clock.sdc
source /work/rc.tcl
start FLOORPLAN
initialize_floorplan -utilization $util -aspect_ratio 1 -core_space 3 -site FreePDK45_38x28_10R_NP_162NW_34O
source /work/tracks.tcl
add_global_connection -net VDD -inst_pattern {.*} -pin_pattern {^VDD$} -power
add_global_connection -net VSS -inst_pattern {.*} -pin_pattern {^VSS$} -ground
global_connect
source /work/pdn.tcl
pdngen
set_routing_layers -signal metal2-metal10 -clock metal4-metal10
set_global_routing_layer_adjustment metal2-metal3 0.3
set_global_routing_layer_adjustment metal4-metal10 0.15
place_pins -hor_layers metal3 -ver_layers metal2
start GPL
global_placement -density 0.60 -initial_place_max_iter 1 -overflow 0.18
start REPAIR
estimate_parasitics -placement
repair_design
detailed_placement
check_placement
start CTS
clock_tree_synthesis -buf_list {CLKBUF_X1 CLKBUF_X2 CLKBUF_X3} -root_buf CLKBUF_X3 -sink_clustering_enable
set_propagated_clock [all_clocks]
detailed_placement
estimate_parasitics -placement
sta cts
repair_timing -setup -max_passes 3
repair_timing -hold -hold_margin 0.03 -max_buffer_percent 25
detailed_placement
check_placement
write_db cts.odb
start GRT
global_route -congestion_iterations 20 -allow_congestion -congestion_report_file congestion.rpt
estimate_parasitics -global_routing
sta grt
write_db grt.odb
set_routing_layers -signal metal2-metal9 -clock metal3-metal7
start DRT
detailed_route -output_drc route.drc -droute_end_iter 12
write_db drt.odb
optional {puts "ROUTED [design_is_routed]"}
start FILL
filler_placement {FILLCELL_X32 FILLCELL_X16 FILLCELL_X8 FILLCELL_X4 FILLCELL_X1}
global_connect
check_placement
write_def final.def
write_verilog final.v
optional {write_cdl -masters {/work/nangate.cdl} final.cdl}
optional {check_antennas -report_file antennas.rpt}
optional {check_power_grid -net VDD -error_file VDD.rpt}
optional {check_power_grid -net VSS -error_file VSS.rpt}
start RCX
define_process_corner -ext_model_index 0 X
extract_parasitics -ext_model_file /work/rcx_patterns.rules
write_spef final.spef
start STA
read_spef final.spef
optional {report_parasitic_annotation -report_unannotated > annotation.rpt}
sta post
report_power > power.rpt
write_db final.odb
start DONE


