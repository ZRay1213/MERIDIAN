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


start SELECTIVE
define_corners tt
read_liberty -corner tt /work/cells.lib
read_db /work/grt.odb
read_sdc /work/clock.sdc
source /work/rc.tcl
set_wire_rc -signal -layer metal3
set_wire_rc -clock -layer metal5
set_propagated_clock [all_clocks]
set db [ord::get_db]
set block [ord::get_db_block]
proc strengthen {name old new} {
 global db block
 set i [$block findInst $name]
 if {[[$i getMaster] getName] ne $old} {error "unexpected cell $name"}
 set m [$db findMaster $new]
 if {![$i swapMaster $m]} {error "failed swap $name"}
 if {[[$i getMaster] getName] ne $new || [get_property [get_cells $name] ref_name] ne $new} {error "inconsistent STA $name"}
 puts "SWAP $name $old $new"
}
strengthen g12677 BUF_X1 BUF_X2
strengthen g17862 CLKBUF_X1 CLKBUF_X2

detailed_placement
check_placement
set_global_routing_layer_adjustment metal2-metal10 0.3
set_routing_layers -signal metal2-metal9 -clock metal3-metal7
global_route -guide_file ol.guide -congestion_iterations 30 -verbose
estimate_parasitics -global_routing
sta olgrt
write_db grt.odb
write_def grt.def
write_verilog grt.v
start FROZEN_RC_PROXY
read_spef /work/original.spef
report_parasitic_annotation -report_unannotated > proxy.annotation.rpt
sta proxy
start CHECKPOINT_READY
