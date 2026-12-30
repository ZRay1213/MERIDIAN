# Standard-cell core grid used for the bounded replay.
# SRAM macro power is kept as explicit CDL/GDS input and is handled separately
# by the PSM signoff step. This conservative grid avoids creating unmatched
# hierarchical macro grids on a low-memory guest.
define_pdn_grid -name stdcell_grid -voltage_domains {CORE}
add_pdn_ring -grid stdcell_grid -layers {met5 met4} -widths {2.0 2.0} -spacings {1.27 1.27} -core_offsets {5.0 5.0}
add_pdn_stripe -grid stdcell_grid -layer met1 -width 0.48 -pitch 2.72 -offset 0 -extend_to_core_ring
add_pdn_stripe -grid stdcell_grid -layer met4 -width 1.6 -pitch 27.2 -offset 13.6 -extend_to_core_ring
add_pdn_connect -grid stdcell_grid -layers {met1 met4}
pdngen
