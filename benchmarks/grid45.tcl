# Load exactly the OpenROAD checkpoint, SPEF and pin SAIF of the 55-output measurement.
proc stage {name} { puts "AUDIT45 $name [clock seconds]"; flush stdout }
stage LOAD
read_liberty /work/cells.lib
read_db /work/final.odb
read_sdc /work/clock.sdc
set_propagated_clock [all_clocks]
read_spef /work/final.spef
report_worst_slack -max -digits 6
report_worst_slack -min -digits 6
stage DELAY
help write_sdf
help analyze_power_grid
if {[catch {write_sdf -digits 6 -include_typ routed.sdf} reason]} {
  puts "SDF_DIAGNOSTIC $reason"
  if {[catch {write_sdf routed.sdf} reason]} { puts "SDF_FAILED $reason" }
}
stage LOAD_ACTIVITY
read_saif -scope dut /work/post.saif
report_power -digits 6 > workload.rpt
report_power -digits 6
foreach rail {VDD VSS} {
  stage $rail
  if {[catch {
    analyze_power_grid -net $rail -source_type FULL -enable_em -em_outfile $rail.em -voltage_file $rail.volt -error_file $rail.err
  } reason]} {puts "GRID_FAILED $rail $reason"}
}
stage DONE
