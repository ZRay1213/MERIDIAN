set p $::env(PLATFORM)
read_lef $p/tech.lef
read_lef $p/macro.mod.lef
read_liberty $p/cells.lib
read_verilog mapped.v
link_design stencil
read_sdc clock.sdc
source $p/rc.tcl
initialize_floorplan -die_area {0 0 @SIDE@ @SIDE@} -core_area {3.04 2.8 @CX@ @CY@} -site FreePDK45_38x28_10R_NP_162NW_34O
source $p/tracks.tcl
add_global_connection -net VDD -inst_pattern {.*} -pin_pattern {^VDD$} -power
add_global_connection -net VSS -inst_pattern {.*} -pin_pattern {^VSS$} -ground
global_connect
source $p/pdn.tcl
pdngen
set_routing_layers -signal metal2-metal10 -clock metal4-metal10
set_global_routing_layer_adjustment metal2-metal3 0.30
set_global_routing_layer_adjustment metal4-metal10 0.15
set inputs {rst in_valid pixel[0] pixel[1] pixel[2] pixel[3] pixel[4] pixel[5] pixel[6] pixel[7]}
set j 0
foreach port $inputs {
  place_pin -pin_name $port -layer metal3 -location [list 0 [expr {@I0@+@IP@*$j}]] -force_to_die_boundary
  incr j
}
place_pin -pin_name clk -layer metal2 -location {@CLK@ 0} -force_to_die_boundary
for {set j 0} {$j<32} {incr j} {
  place_pin -pin_name [format {result[%d]} $j] -layer metal3 -location [list @SIDE@ [expr {@O0@+@OP@*$j}]] -force_to_die_boundary
}
place_pin -pin_name out_valid -layer metal3 -location {66.5 @OV@} -force_to_die_boundary
buffer_ports -inputs -outputs -buffer_cell BUF_X1
global_placement -density 0.60 -initial_place_max_iter 10 -overflow 0.10
estimate_parasitics -placement
repair_design
detailed_placement
check_placement
clock_tree_synthesis -buf_list {CLKBUF_X1 CLKBUF_X2 CLKBUF_X3} -root_buf CLKBUF_X3 -sink_clustering_enable
set_propagated_clock [all_clocks]
detailed_placement
estimate_parasitics -placement
repair_timing -setup -max_passes 3
repair_timing -hold -hold_margin 0.03 -max_buffer_percent 25
detailed_placement
check_placement
global_route -congestion_iterations 45 -congestion_report_file congestion.rpt -verbose
estimate_parasitics -global_routing
detailed_route -output_drc route.drc -droute_end_iter 48 -or_seed 42 -verbose 1
puts "ROUTED [design_is_routed]"
if {![design_is_routed]} {error "not fully routed"}
report_design_area
report_cell_usage -file usage.rpt
report_wire_length -detailed_route -summary
set area 0.0
set fp [open cells.tsv w]
foreach inst [[ord::get_db_block] getInsts] {
 set m [$inst getMaster]
 set a [expr {1.0*[$m getHeight]*[$m getWidth]/4000000}]
 set area [expr {$area+$a}]
 puts $fp "[$inst getName] [$m getName] $a"
}
close $fp
puts "LOGIC_AREA $area"
write_verilog final.v
filler_placement {FILLCELL_X32 FILLCELL_X16 FILLCELL_X8 FILLCELL_X4 FILLCELL_X2 FILLCELL_X1}
global_connect
check_placement
write_def final.def
write_cdl -masters [list $p/nangate.cdl] final.cdl
check_antennas -report_file antennas.rpt
check_power_grid -net VDD -error_file VDD.rpt
check_power_grid -net VSS -error_file VSS.rpt
define_process_corner -ext_model_index 0 X
extract_parasitics -ext_model_file $p/rcx_patterns.rules
write_spef final.spef
write_db final.odb
puts "FINISH_ROUTE"
