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
 report_check_types -max_slew -max_capacitance -max_fanout -violators -digits 6 -max_count 200000 > $prefix.limits.rpt
 report_design_area
}
start RESTORE
read_liberty /work/cells.lib
read_db /work/grt.odb
read_sdc /work/clock.sdc
source /work/rc.tcl
set_propagated_clock [all_clocks]
check_placement
set_routing_layers -signal metal2-metal10 -clock metal4-metal10
start STRENGTH
set db [ord::get_db]
set block [ord::get_db_block]
proc strengthen {name old new} {
 global db block
 set i [$block findInst $name]
 if {[[$i getMaster] getName] ne $old} {error "unexpected cell $name"}
 if {![$i swapMaster [$db findMaster $new]]} {error "failed swap $name"}
 if {[get_property [get_cells $name] ref_name] ne $new} {error "STA mismatch $name"}
 puts "SWAP $name $old $new"
}
strengthen g13691 OAI21_X1 OAI21_X2
strengthen g17814 CLKBUF_X1 CLKBUF_X2
strengthen g17819 NOR3_X1 NOR3_X2
strengthen g17821 NOR3_X1 NOR3_X2
strengthen g17823 NOR3_X1 NOR3_X2
strengthen g17824 NOR4_X1 NOR4_X2
strengthen g19060 NOR4_X1 NOR4_X2
strengthen g20819 NOR3_X1 NOR3_X2
strengthen g21117 NOR3_X1 NOR3_X2
strengthen g22053 NOR3_X1 NOR3_X2
detailed_placement
check_placement
set_global_routing_layer_adjustment metal2-metal3 0.3
set_global_routing_layer_adjustment metal4-metal10 0.15
start GRT
global_route -congestion_iterations 30 -allow_congestion -congestion_report_file congestion.rpt
estimate_parasitics -global_routing
sta grt
write_db guarded.odb
start DRT
detailed_route -verbose 1 -output_drc route.drc -droute_end_iter 64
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
