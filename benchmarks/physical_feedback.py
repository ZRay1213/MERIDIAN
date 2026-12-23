"""Apply a shared, evidence-selected guardband to both Nangate45 layouts."""
from compare45 import require

# Use only R0 rows. Keep the antenna-exposed stub local even during GPL.
ANCHORS=r"""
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
"""

def recipe(base,p):
    t=base
    def replace(before,after):
        nonlocal t
        require(t.count(before)==1,'unexpected flow: '+before)
        t=t.replace(before,after)
    if p['isolate_inputs']: replace('start GPL',ANCHORS+'\nstart GPL')
    if p['wire_um']:
        fix=('repair_design -max_wire_length %d -cap_margin %d -slew_margin %d' %
             (p['wire_um'],p['cap_margin_pct'],p['slew_margin_pct']))
        replace('start REPAIR\nestimate_parasitics -placement\nrepair_design',
                'start REPAIR\nset_dont_use {BUF_X1 CLKBUF_X1}\n'
                'set_wire_rc -signal -resistance 0.00357147 -capacitance 0.19\n'
                'estimate_parasitics -placement\n'+fix+'\nsource /work/rc.tcl')
        replace('{CLKBUF_X1 CLKBUF_X2 CLKBUF_X3}','{CLKBUF_X3}')
        replace('-hold_margin 0.03','-hold_margin 0.06')
    replace('-max_fanout -violators','-max_fanout -violators -digits 6 -max_count 200000')
    replace('sta grt\nwrite_db grt.odb',"""sta grt
report_check_types -max_capacitance -digits 6 -max_count 200000 -no_line_splits > loads.rpt
report_check_types -max_slew -digits 6 -max_count 200000 -no_line_splits > transitions.rpt
write_verilog grt.v
write_db grt.odb
start HANDOFF
exit""")
    replace('-droute_end_iter 12','-droute_end_iter 64')
    return t
