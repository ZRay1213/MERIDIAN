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
strengthen g11755 BUF_X1 BUF_X2
strengthen g11759 BUF_X1 BUF_X2
strengthen g11765 BUF_X1 BUF_X2
strengthen g11774 BUF_X1 BUF_X2
strengthen g11794 BUF_X1 BUF_X2
strengthen g11799 CLKBUF_X1 CLKBUF_X2
strengthen g11981 NOR2_X1 NOR2_X2
strengthen g11996 NOR2_X1 NOR2_X2
strengthen g12202 AOI21_X1 AOI21_X2
strengthen g12234 NOR2_X1 NOR2_X2
strengthen g12241 NOR2_X1 NOR2_X2
strengthen g12249 NOR2_X1 NOR2_X2
strengthen g12252 NOR2_X1 NOR2_X2
strengthen g12255 NOR2_X1 NOR2_X2
strengthen g12307 NOR2_X1 NOR2_X2
strengthen g12320 NOR2_X1 NOR2_X2
strengthen g12357 NOR2_X1 NOR2_X2
strengthen g12362 NOR2_X1 NOR2_X2
strengthen g12365 NOR2_X1 NOR2_X2
strengthen g12368 NOR2_X1 NOR2_X2
strengthen g12373 NOR2_X1 NOR2_X2
strengthen g12376 NOR2_X1 NOR2_X2
strengthen g12379 NOR2_X1 NOR2_X2
strengthen g12399 NOR2_X1 NOR2_X2
strengthen g12563 NOR2_X1 NOR2_X2
strengthen g12575 BUF_X1 BUF_X2
strengthen g12577 BUF_X1 BUF_X2
strengthen g12580 BUF_X1 BUF_X2
strengthen g12581 BUF_X1 BUF_X2
strengthen g12584 BUF_X1 BUF_X2
strengthen g12596 CLKBUF_X1 CLKBUF_X2
strengthen g12599 BUF_X1 BUF_X2
strengthen g12607 BUF_X1 BUF_X2
strengthen g12612 BUF_X1 BUF_X2
strengthen g12614 BUF_X1 BUF_X2
strengthen g12668 BUF_X1 BUF_X2
strengthen g12669 BUF_X1 BUF_X2
strengthen g12670 CLKBUF_X1 CLKBUF_X2
strengthen g12683 BUF_X1 BUF_X2
strengthen g12687 BUF_X1 BUF_X2
strengthen g12692 BUF_X1 BUF_X2
strengthen g12694 BUF_X1 BUF_X2
strengthen g12697 BUF_X1 BUF_X2
strengthen g12698 BUF_X1 BUF_X2
strengthen g12701 BUF_X1 BUF_X2
strengthen g12713 BUF_X1 BUF_X2
strengthen g12721 BUF_X1 BUF_X2
strengthen g12729 BUF_X1 BUF_X2
strengthen g12732 BUF_X1 BUF_X2
strengthen g12743 BUF_X1 BUF_X2
strengthen g12756 BUF_X1 BUF_X2
strengthen g12778 BUF_X1 BUF_X2
strengthen g12794 BUF_X1 BUF_X2
strengthen g12798 BUF_X1 BUF_X2
strengthen g12808 BUF_X1 BUF_X2
strengthen g12816 BUF_X1 BUF_X2
strengthen g12823 BUF_X1 BUF_X2
strengthen g12828 BUF_X1 BUF_X2
strengthen g12845 CLKBUF_X1 CLKBUF_X2
strengthen g12851 BUF_X1 BUF_X2
strengthen g12853 CLKBUF_X1 CLKBUF_X2
strengthen g12861 BUF_X1 BUF_X2
strengthen g12868 BUF_X1 BUF_X2
strengthen g12870 BUF_X1 BUF_X2
strengthen g12876 BUF_X1 BUF_X2
strengthen g12879 BUF_X1 BUF_X2
strengthen g12896 BUF_X1 BUF_X2
strengthen g12898 BUF_X1 BUF_X2
strengthen g12908 BUF_X1 BUF_X2
strengthen g12941 BUF_X1 BUF_X2
strengthen g12943 BUF_X1 BUF_X2
strengthen g12996 CLKBUF_X1 CLKBUF_X2
strengthen g12998 BUF_X1 BUF_X2
strengthen g13011 BUF_X1 BUF_X2
strengthen g13016 BUF_X1 BUF_X2
strengthen g13023 BUF_X1 BUF_X2
strengthen g13029 BUF_X1 BUF_X2
strengthen g13033 CLKBUF_X1 CLKBUF_X2
strengthen g13047 BUF_X1 BUF_X2
strengthen g13086 BUF_X1 BUF_X2
strengthen g13092 CLKBUF_X1 CLKBUF_X2
strengthen g13103 BUF_X1 BUF_X2
strengthen g13114 BUF_X1 BUF_X2
strengthen g13151 BUF_X1 BUF_X2
strengthen g13152 BUF_X1 BUF_X2
strengthen g13164 BUF_X1 BUF_X2
strengthen g13165 BUF_X1 BUF_X2
strengthen g13174 BUF_X1 BUF_X2
strengthen g13175 BUF_X1 BUF_X2
strengthen g13247 BUF_X1 BUF_X2
strengthen g13286 NOR2_X1 NOR2_X2
strengthen g13390 NOR2_X1 NOR2_X2
strengthen g13441 BUF_X1 BUF_X2
strengthen g13536 NOR2_X1 NOR2_X2
strengthen g13596 NOR2_X1 NOR2_X2
strengthen g13602 NOR2_X1 NOR2_X2
strengthen g13697 NOR2_X1 NOR2_X2
strengthen g13941 NOR2_X1 NOR2_X2
strengthen g13952 NOR2_X1 NOR2_X2
strengthen g1612 AOI221_X1 AOI221_X2
strengthen g17520 BUF_X1 BUF_X2
strengthen g17521 BUF_X1 BUF_X2
strengthen g17598 BUF_X1 BUF_X2
strengthen g17612 BUF_X1 BUF_X2
strengthen g17619 BUF_X1 BUF_X2
strengthen g17620 BUF_X1 BUF_X2
strengthen g17622 CLKBUF_X1 CLKBUF_X2
strengthen g17664 BUF_X1 BUF_X2
strengthen g17675 CLKBUF_X1 CLKBUF_X2
strengthen g17709 BUF_X1 BUF_X2
strengthen g17750 BUF_X1 BUF_X2
strengthen g17754 BUF_X1 BUF_X2
strengthen g17757 BUF_X1 BUF_X2
strengthen g17761 BUF_X1 BUF_X2
strengthen g17769 BUF_X1 BUF_X2
strengthen g17774 CLKBUF_X1 CLKBUF_X2
strengthen g17780 BUF_X1 BUF_X2
strengthen g17783 CLKBUF_X1 CLKBUF_X2
strengthen g17819 BUF_X1 BUF_X2
strengthen g17835 BUF_X1 BUF_X2
strengthen g17863 CLKBUF_X1 CLKBUF_X2
strengthen g17880 BUF_X1 BUF_X2
strengthen g17928 BUF_X1 BUF_X2
strengthen g17967 AOI221_X1 AOI221_X2
strengthen g17978 AOI221_X1 AOI221_X2
strengthen g17979 BUF_X1 BUF_X2
strengthen g17985 BUF_X1 BUF_X2
strengthen g18022 BUF_X1 BUF_X2
strengthen g18036 BUF_X1 BUF_X2
strengthen g18089 CLKBUF_X1 CLKBUF_X2
strengthen g18092 BUF_X1 BUF_X2
strengthen g18162 BUF_X1 BUF_X2
strengthen g18189 BUF_X1 BUF_X2
strengthen g18265 BUF_X1 BUF_X2
strengthen g18266 CLKBUF_X1 CLKBUF_X2
strengthen g18272 BUF_X1 BUF_X2
strengthen g18288 BUF_X1 BUF_X2
strengthen g18290 CLKBUF_X1 CLKBUF_X2
strengthen g18296 BUF_X1 BUF_X2
strengthen g18320 CLKBUF_X1 CLKBUF_X2
strengthen g18349 BUF_X1 BUF_X2
strengthen g18367 BUF_X1 BUF_X2
strengthen g18390 BUF_X1 BUF_X2
strengthen g18398 BUF_X1 BUF_X2
strengthen g18410 CLKBUF_X1 CLKBUF_X2
strengthen g18446 BUF_X1 BUF_X2
strengthen g18567 BUF_X1 BUF_X2
strengthen g18683 CLKBUF_X1 CLKBUF_X2
strengthen g18699 BUF_X1 BUF_X2
strengthen g18758 BUF_X1 BUF_X2
strengthen g18774 BUF_X1 BUF_X2
strengthen g18793 CLKBUF_X1 CLKBUF_X2
strengthen g18799 BUF_X1 BUF_X2
strengthen g18824 BUF_X1 BUF_X2
strengthen g19101 BUF_X1 BUF_X2
strengthen g19185 BUF_X1 BUF_X2
strengthen g19338 CLKBUF_X1 CLKBUF_X2
strengthen g19343 CLKBUF_X1 CLKBUF_X2
strengthen g19434 BUF_X1 BUF_X2
strengthen g19880 BUF_X1 BUF_X2
strengthen g3431 OAI211_X1 OAI211_X2
strengthen g4103 NOR3_X1 NOR3_X2
strengthen g4349 AOI221_X1 AOI221_X2
strengthen g4434 OAI211_X1 OAI211_X2
strengthen g6086 BUF_X1 BUF_X2
strengthen g6089 BUF_X1 BUF_X2
strengthen g6093 BUF_X1 BUF_X2
strengthen g6099 BUF_X1 BUF_X2
strengthen g6103 BUF_X1 BUF_X2
strengthen g6106 BUF_X1 BUF_X2
strengthen g6134 CLKBUF_X1 CLKBUF_X2
strengthen g6144 CLKBUF_X1 CLKBUF_X2
strengthen g6157 BUF_X1 BUF_X2
strengthen g6373 CLKBUF_X1 CLKBUF_X2
strengthen g6383 CLKBUF_X1 CLKBUF_X2
strengthen g6386 CLKBUF_X1 CLKBUF_X2
strengthen g6419 CLKBUF_X1 CLKBUF_X2
strengthen g6442 CLKBUF_X1 CLKBUF_X2
strengthen g6453 CLKBUF_X1 CLKBUF_X2
strengthen g7480 AOI21_X1 AOI21_X2
strengthen g7502 NOR2_X1 NOR2_X2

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
