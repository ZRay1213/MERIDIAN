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
strengthen g10802 NOR2_X1 NOR2_X2
strengthen g1253 BUF_X1 BUF_X2
strengthen g1264 BUF_X1 BUF_X2
strengthen g1266 BUF_X1 BUF_X2
strengthen g1275 BUF_X1 BUF_X2
strengthen g1468 BUF_X1 BUF_X2
strengthen g1478 BUF_X1 BUF_X2
strengthen g1487 BUF_X1 BUF_X2
strengthen g1497 BUF_X1 BUF_X2
strengthen g1555 BUF_X1 BUF_X2
strengthen g1573 BUF_X1 BUF_X2
strengthen g1574 BUF_X1 BUF_X2
strengthen g1618 BUF_X1 BUF_X2
strengthen g1631 BUF_X1 BUF_X2
strengthen g1637 BUF_X1 BUF_X2
strengthen g1642 BUF_X1 BUF_X2
strengthen g1646 BUF_X1 BUF_X2
strengthen g1651 BUF_X1 BUF_X2
strengthen g1668 BUF_X1 BUF_X2
strengthen g1683 BUF_X1 BUF_X2
strengthen g1726 BUF_X1 BUF_X2
strengthen g1735 CLKBUF_X1 CLKBUF_X2
strengthen g1746 CLKBUF_X1 CLKBUF_X2
strengthen g17545 AOI21_X1 AOI21_X2
strengthen g1755 BUF_X1 BUF_X2
strengthen g1759 BUF_X1 BUF_X2
strengthen g17730 BUF_X1 BUF_X2
strengthen g17734 BUF_X1 BUF_X2
strengthen g17735 BUF_X1 BUF_X2
strengthen g17764 BUF_X1 BUF_X2
strengthen g17873 NOR2_X1 NOR2_X2
strengthen g17890 NOR2_X1 NOR2_X2
strengthen g17912 NOR2_X1 NOR2_X2
strengthen g1797 CLKBUF_X1 CLKBUF_X2
strengthen g1798 BUF_X1 BUF_X2
strengthen g18113 NOR2_X1 NOR2_X2
strengthen g18118 NOR2_X1 NOR2_X2
strengthen g18156 NOR2_X1 NOR2_X2
strengthen g18170 NOR2_X1 NOR2_X2
strengthen g18187 NOR2_X1 NOR2_X2
strengthen g18254 NOR2_X1 NOR2_X2
strengthen g18265 NOR2_X1 NOR2_X2
strengthen g18281 NOR2_X1 NOR2_X2
strengthen g18288 NOR2_X1 NOR2_X2
strengthen g18294 NOR2_X1 NOR2_X2
strengthen g18296 NOR2_X1 NOR2_X2
strengthen g18304 NOR2_X1 NOR2_X2
strengthen g18317 NOR2_X1 NOR2_X2
strengthen g18324 NOR2_X1 NOR2_X2
strengthen g18326 NOR2_X1 NOR2_X2
strengthen g18410 NOR2_X1 NOR2_X2
strengthen g18415 NOR2_X1 NOR2_X2
strengthen g18418 NOR2_X1 NOR2_X2
strengthen g18421 NOR2_X1 NOR2_X2
strengthen g18426 NOR2_X1 NOR2_X2
strengthen g18429 NOR2_X1 NOR2_X2
strengthen g18432 NOR2_X1 NOR2_X2
strengthen g18436 NOR2_X1 NOR2_X2
strengthen g18443 NOR3_X2 NOR3_X4
strengthen g18524 NOR2_X1 NOR2_X2
strengthen g18531 NOR2_X1 NOR2_X2
strengthen g18547 NOR2_X1 NOR2_X2
strengthen g18570 NAND2_X1 NAND2_X2
strengthen g18585 NAND2_X1 NAND2_X2
strengthen g18675 NOR2_X1 NOR2_X2
strengthen g18679 NOR2_X1 NOR2_X2
strengthen g18694 NOR2_X1 NOR2_X2
strengthen g18707 NOR2_X1 NOR2_X2
strengthen g18713 NOR3_X2 NOR3_X4
strengthen g18716 NOR3_X2 NOR3_X4
strengthen g18745 NOR2_X1 NOR2_X2
strengthen g18771 NOR2_X1 NOR2_X2
strengthen g18780 NOR2_X1 NOR2_X2
strengthen g18782 NOR2_X1 NOR2_X2
strengthen g18795 CLKBUF_X1 CLKBUF_X2
strengthen g18797 BUF_X1 BUF_X2
strengthen g18798 BUF_X1 BUF_X2
strengthen g18801 BUF_X1 BUF_X2
strengthen g18803 BUF_X1 BUF_X2
strengthen g18806 CLKBUF_X1 CLKBUF_X2
strengthen g18807 BUF_X1 BUF_X2
strengthen g18812 BUF_X1 BUF_X2
strengthen g18813 BUF_X1 BUF_X2
strengthen g18815 BUF_X1 BUF_X2
strengthen g18817 BUF_X1 BUF_X2
strengthen g18822 BUF_X1 BUF_X2
strengthen g18824 BUF_X1 BUF_X2
strengthen g18827 BUF_X1 BUF_X2
strengthen g18829 BUF_X1 BUF_X2
strengthen g18830 BUF_X1 BUF_X2
strengthen g18839 BUF_X1 BUF_X2
strengthen g18840 BUF_X1 BUF_X2
strengthen g18841 BUF_X1 BUF_X2
strengthen g18853 BUF_X1 BUF_X2
strengthen g18857 BUF_X1 BUF_X2
strengthen g18860 BUF_X1 BUF_X2
strengthen g18862 BUF_X1 BUF_X2
strengthen g18882 BUF_X1 BUF_X2
strengthen g18886 BUF_X1 BUF_X2
strengthen g18891 BUF_X1 BUF_X2
strengthen g18898 BUF_X1 BUF_X2
strengthen g18902 BUF_X1 BUF_X2
strengthen g18905 BUF_X1 BUF_X2
strengthen g18912 BUF_X1 BUF_X2
strengthen g18942 BUF_X1 BUF_X2
strengthen g18947 BUF_X1 BUF_X2
strengthen g18950 BUF_X1 BUF_X2
strengthen g18951 BUF_X1 BUF_X2
strengthen g18986 BUF_X1 BUF_X2
strengthen g18991 BUF_X1 BUF_X2
strengthen g18997 BUF_X1 BUF_X2
strengthen g19001 BUF_X1 BUF_X2
strengthen g19009 BUF_X1 BUF_X2
strengthen g19027 BUF_X1 BUF_X2
strengthen g19034 BUF_X1 BUF_X2
strengthen g19048 CLKBUF_X1 CLKBUF_X2
strengthen g19051 BUF_X1 BUF_X2
strengthen g19060 BUF_X1 BUF_X2
strengthen g19064 BUF_X1 BUF_X2
strengthen g19073 BUF_X1 BUF_X2
strengthen g19085 BUF_X1 BUF_X2
strengthen g19097 BUF_X1 BUF_X2
strengthen g19104 BUF_X1 BUF_X2
strengthen g19130 BUF_X1 BUF_X2
strengthen g19174 BUF_X1 BUF_X2
strengthen g19179 CLKBUF_X1 CLKBUF_X2
strengthen g19182 BUF_X1 BUF_X2
strengthen g19203 CLKBUF_X1 CLKBUF_X2
strengthen g19206 BUF_X1 BUF_X2
strengthen g19210 BUF_X1 BUF_X2
strengthen g19220 BUF_X1 BUF_X2
strengthen g19253 BUF_X1 BUF_X2
strengthen g19261 BUF_X1 BUF_X2
strengthen g19287 BUF_X1 BUF_X2
strengthen g19296 BUF_X1 BUF_X2
strengthen g19303 BUF_X1 BUF_X2
strengthen g19315 BUF_X1 BUF_X2
strengthen g19335 BUF_X1 BUF_X2
strengthen g19367 BUF_X1 BUF_X2
strengthen g1937 CLKBUF_X1 CLKBUF_X2
strengthen g19372 BUF_X1 BUF_X2
strengthen g19387 BUF_X1 BUF_X2
strengthen g19390 BUF_X1 BUF_X2
strengthen g19395 BUF_X1 BUF_X2
strengthen g19414 BUF_X1 BUF_X2
strengthen g19435 BUF_X1 BUF_X2
strengthen g1944 BUF_X1 BUF_X2
strengthen g19481 BUF_X1 BUF_X2
strengthen g19490 NOR2_X1 NOR2_X2
strengthen g19562 NOR2_X1 NOR2_X2
strengthen g19595 NOR2_X1 NOR2_X2
strengthen g19607 NOR2_X1 NOR2_X2
strengthen g1985 BUF_X1 BUF_X2
strengthen g1986 BUF_X1 BUF_X2
strengthen g19913 NOR2_X1 NOR2_X2
strengthen g19930 NOR2_X1 NOR2_X2
strengthen g2000 BUF_X1 BUF_X2
strengthen g20023 NOR2_X1 NOR2_X2
strengthen g20025 NOR2_X1 NOR2_X2
strengthen g20029 NOR2_X1 NOR2_X2
strengthen g20031 NOR2_X1 NOR2_X2
strengthen g2034 BUF_X1 BUF_X2
strengthen g20368 OAI21_X1 OAI21_X2
strengthen g2039 BUF_X1 BUF_X2
strengthen g2061 BUF_X1 BUF_X2
strengthen g20758 OAI21_X1 OAI21_X2
strengthen g20791 OAI21_X1 OAI21_X2
strengthen g20824 OAI21_X1 OAI21_X2
strengthen g2107 BUF_X1 BUF_X2
strengthen g2108 BUF_X1 BUF_X2
strengthen g2118 BUF_X1 BUF_X2
strengthen g2170 CLKBUF_X1 CLKBUF_X2
strengthen g2177 BUF_X1 BUF_X2
strengthen g2287 BUF_X1 BUF_X2
strengthen g23650 NOR3_X1 NOR3_X2
strengthen g2377 BUF_X1 BUF_X2
strengthen g2382 BUF_X1 BUF_X2
strengthen g2415 BUF_X1 BUF_X2
strengthen g2568 CLKBUF_X1 CLKBUF_X2
strengthen g2627 BUF_X1 BUF_X2
strengthen g2722 BUF_X1 BUF_X2
strengthen g2918 BUF_X1 BUF_X2
strengthen g3317 BUF_X1 BUF_X2
strengthen g3330 BUF_X1 BUF_X2
strengthen g3801 BUF_X1 BUF_X2
strengthen g3822 NOR3_X1 NOR3_X2
strengthen g5103 AOI21_X1 AOI21_X2
strengthen g7420 NOR3_X1 NOR3_X2
strengthen g7592 AOI211_X1 AOI211_X2
strengthen g7718 OAI21_X1 OAI21_X2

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
