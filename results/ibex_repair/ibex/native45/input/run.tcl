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

proc anchor_inputs {} {
  set block [ord::get_db_block]
  set core [$block getCoreArea]
  set x0 [$core xMin]
  set y0 [$core yMin]
  set xmax [expr {([$core xMax]-$x0)/380-12}]
  set ymax [expr {([$core yMax]-$y0-2800)/5600}]
  set count 0
  foreach term [$block getBTerms] {
    if {[$term getIoType] ne "INPUT"} {continue}
    set terms [[$term getNet] getITerms]
    if {[llength $terms] != 1} {error "unisolated input [$term getName]"}
    set inst [[lindex $terms 0] getInst]
    if {![string match portbuf* [$inst getName]] || [[$inst getMaster] getWidth] > 3800} {
      error "invalid input driver [$inst getName]"
    }
    set box [lindex [[lindex [$term getBPins] 0] getBoxes] 0]
    set x [$box xMin]
    set y [$box yMin]
    set col [expr {min($xmax,max(2,round(($x-$x0)/380.0)-2))}]
    set row [expr {min($ymax,max(0,round(($y-$y0)/5600.0)))}]
    set dist 1e9
    for {set j [expr {max(0,$row-5)}]} {$j<=min($ymax,$row+5)} {incr j} {
      for {set k [expr {max(2,$col-70)}]} {$k<=min($xmax,$col+70)} {incr k} {
        if {[info exists used($j,$k)]} {continue}
        set d [expr {abs($row-$j)*5600+abs($col-$k)*380}]
        if {$d<$dist} {set dist $d; set a $k; set b $j}
      }
    }
    if {$dist>28000} {error "no site near [$term getName]"}
    for {set k [expr {$a-10}]} {$k <= $a+10} {incr k} {set used($b,$k) 1}
    set u [expr {$x0+380*$a}]
    set v [expr {$y0+5600*$b}]
    $inst setLocation $u $v
    $inst setPlacementStatus FIRM
    puts "ANCHOR [$term getName] [$inst getName] $x $y $u $v"
    incr count
  }
  if {$count != 42} {error "missing anchors $count"}
  set_dont_touch [get_cells portbuf*]
}
anchor_inputs

start GPL
global_placement -density 0.60 -initial_place_max_iter 1 -overflow 0.18
start REPAIR
set_dont_use {BUF_X1 CLKBUF_X1}
set_wire_rc -signal -resistance 0.00357147 -capacitance 0.19
estimate_parasitics -placement
repair_design -max_wire_length 65 -cap_margin 50 -slew_margin 32
source /work/rc.tcl
detailed_placement
check_placement
start CTS
clock_tree_synthesis -buf_list {CLKBUF_X3} -root_buf CLKBUF_X3 -sink_clustering_enable
set_propagated_clock [all_clocks]
detailed_placement
estimate_parasitics -placement
sta cts
repair_timing -setup -max_passes 3
repair_timing -hold -hold_margin 0.06 -max_buffer_percent 25
detailed_placement
check_placement
write_db cts.odb
start GRT
global_route -congestion_iterations 20 -allow_congestion -congestion_report_file congestion.rpt
estimate_parasitics -global_routing
sta grt
report_check_types -max_capacitance -digits 6 -max_count 200000 -no_line_splits > loads.rpt
report_check_types -max_slew -digits 6 -max_count 200000 -no_line_splits > transitions.rpt
write_verilog grt.v
write_db grt.odb
start HANDOFF
exit
start DRT
detailed_route -output_drc route.drc -droute_end_iter 64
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
